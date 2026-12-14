export class ServiceError extends Error {
  constructor(message, code = 'conexion') { super(message); this.name = 'ServiceError'; this.code = code; }
}

export function delay(ms, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) { reject(new DOMException('Solicitud cancelada', 'AbortError')); return; }
    const abort = () => { clearTimeout(timer); reject(new DOMException('Solicitud cancelada', 'AbortError')); };
    const timer = setTimeout(() => { signal?.removeEventListener('abort', abort); resolve(); }, ms);
    signal?.addEventListener('abort', abort, { once: true });
  });
}

export function createApiClient({ fetcher = fetch, wait = delay, interval = 1000 } = {}) {
  async function request(path, { signal, body, timeoutMs = 20000 } = {}) {
    let response;
    const timeout = new AbortController();
    const onAbort = () => timeout.abort();
    if (signal?.aborted) throw new DOMException('Solicitud cancelada', 'AbortError');
    signal?.addEventListener('abort', onAbort, { once: true });
    const timer = setTimeout(() => timeout.abort(), timeoutMs);
    try {
      response = await fetcher(`/api/${path}`, { method: body ? 'POST' : 'GET', signal: timeout.signal,
        cache: 'no-store', headers: body ? { 'Content-Type': 'application/json', 'X-MAF-Request': '1' } : {},
        ...(body ? { body: JSON.stringify(body) } : {}) });
      const data = await response.json();
      if (!response.ok) throw new ServiceError(data.error?.message || 'El servidor no pudo completar la solicitud.', data.error?.code);
      return data;
    } catch (error) {
      if (signal?.aborted) throw new DOMException('Solicitud cancelada', 'AbortError');
      if (error instanceof ServiceError) throw error;
      throw new ServiceError('No se pudo contactar con el servidor local. Comprueba que está iniciado y reintenta.');
    } finally { clearTimeout(timer); signal?.removeEventListener('abort', onAbort); }
  }
  const history = async (params, signal) => {
    const result = await request(`historial?${new URLSearchParams(params)}`, { signal });
    if (!Array.isArray(result.rows) || !result.rows.length || result.municipality !== params.municipality) throw new ServiceError('El servidor devolvió un historial incompleto.', 'respuesta_invalida');
    return result;
  };
  // Caché pequeña (40 respuestas) de consultas que no cambian durante la sesión: origen de los cambios, incendios y especies.
  // La consulta compartida no se cancela si un llamador se va; cada llamador solo deja de esperarla.
  const memo = new Map();
  const remember = (key, load, signal) => {
    if (!memo.has(key)) {
      const promise = load(); memo.set(key, promise);
      promise.catch(() => memo.delete(key));
      if (memo.size > 40) memo.delete(memo.keys().next().value);
    } else { const hit = memo.get(key); memo.delete(key); memo.set(key, hit); }
    const shared = memo.get(key);
    if (!signal) return shared;
    if (signal.aborted) return Promise.reject(new DOMException('Solicitud cancelada', 'AbortError'));
    return new Promise((resolve, reject) => {
      const onAbort = () => reject(new DOMException('Solicitud cancelada', 'AbortError'));
      signal.addEventListener('abort', onAbort, { once: true });
      shared.then(resolve, reject).finally(() => signal.removeEventListener('abort', onAbort));
    });
  };
  return {
    status: () => request('estado'),
    origins: (params, signal) => remember(`origenes?${new URLSearchParams(params)}`, async () => {
      const result = await request(`origenes?${new URLSearchParams(params)}`, { timeoutMs: 120000 }); // todo el estado puede tardar
      if (!Array.isArray(result?.transitions?.items) || result.transitions.municipality !== params.municipality) throw new ServiceError('El servidor devolvió transiciones incompletas.', 'respuesta_invalida');
      return result;
    }, signal),
    landUseTiles: async (municipality, year, signal, layer) => {
      const result = await request(`uso-suelo?${new URLSearchParams(layer ? { municipality, year, layer } : { municipality, year })}`, { signal, timeoutMs: 150000 }); // el servidor reintenta si MapBiomas tarda
      if (!/^https:\/\/earthengine\.googleapis\.com\/v1\/projects\/mapbiomas\/maps\/[A-Za-z0-9_-]+\/tiles\/\{z\}\/\{x\}\/\{y\}$/.test(result.tiles || '')) throw new ServiceError('El servidor devolvió un mapa no reconocido.', 'respuesta_invalida');
      return result;
    },
    fires: (params, signal) => remember(`incendios?${new URLSearchParams(params)}`, async () => {
      const result = await request(`incendios?${new URLSearchParams(params)}`, { timeoutMs: 180000 }); // la primera consulta del estado puede tardar; luego queda guardada
      if (!Array.isArray(result?.fires) || result.municipality !== params.municipality) throw new ServiceError('El servidor devolvió incendios incompletos.', 'respuesta_invalida');
      return result;
    }, signal),
    vegetation: (municipality, signal) => remember(`vegetacion?${municipality}`, async () => {
      const result = await request(`vegetacion?${new URLSearchParams({ municipality })}`, { timeoutMs: 180000 }); // la primera vez descarga teselas de CONAFOR
      if (!Array.isArray(result?.classes) || result.municipality !== municipality) throw new ServiceError('El servidor devolvió un mapa de especies incompleto.', 'respuesta_invalida');
      return result;
    }, signal),
    history,
    async update(params, { signal, onProgress = () => {} } = {}) {
      let job = await request('consultas', { signal, body: params });
      for (let attempt = 0; attempt < 900; attempt++) {
        if (signal?.aborted) throw new DOMException('Solicitud cancelada', 'AbortError');
        if (!/^[a-f0-9]{32}$/.test(job.id) || !['pendiente', 'procesando', 'completado', 'fallido'].includes(job.status)) throw new ServiceError('El servidor devolvió un trabajo inválido.', 'respuesta_invalida');
        onProgress(job);
        if (job.status === 'fallido') throw new ServiceError(job.message, job.error_code);
        if (job.status === 'completado') return history(params, signal);
        await wait(interval, signal);
        job = await request(`trabajos/${job.id}`, { signal });
      }
      throw new ServiceError('El trabajo sigue en el servidor. Pulsa Actualizar CDSE para retomar su seguimiento.', 'tiempo_de_espera');
    }
  };
}
