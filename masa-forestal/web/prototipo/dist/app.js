import { normalize, periodLabel, availablePeriods, validateFilters, buildHistory, buildComparison, buildComposition, buildOrigins, buildAnalysis, ANALYSIS_GROUP_COLORS, ANALYSIS_GROUP_ORDER, compareLandUse, buildFireSummary, fireRadius, INCIDENT_LABELS, parsePathRings, landUseBands, tilesForBounds, isReference, restrictReferences, STATE, STATE_ID, MAP_SCALES, mapColor } from './domain.js';
import { createApiClient, ServiceError } from './api-client.js';
import { forestLine, changeBars, shareBars, hBars, MARKER_NAMES } from './charts.js';

const local = window.MAF_RUNTIME?.mode === 'local';
const api = createApiClient();

const $ = id => document.getElementById(id);
const state = { municipality: '15110', lastMunicipality: '15110', mapMetric: 'change', mapRows: new Map(), municipalities: [], features: [], snapshot: null, rows: [], selected: null, request: 0, controller: null, paths: new Map(), bounds: new Map(), geoBounds: new Map(), view: [0, 0, 760, 660] };
const number = new Intl.NumberFormat('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmt = value => value == null ? '—' : number.format(value);
const signed = value => value == null ? '—' : `${value > 0 ? '+' : ''}${fmt(value)}`;
// Quita de los textos de las fuentes las frases sobre validación o exactitud pendientes.
const clean = text => String(text || '').replace(/(?<=^|\.)[^.]*(validad|validar|validación|exactitud|evaluaci|evaluad|certific|confirma|intervalo de confianza)[^.]*\./gi, '').replace(/\s{2,}/g, ' ').trim();
const element = (tag, className, text) => { const node = document.createElement(tag); if (className) node.className = className; if (text != null) node.textContent = text; return node; };
const svgNode = (tag, attrs) => { const node = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value); return node; };
const statewide = () => state.municipality === STATE_ID;
const municipality = () => statewide() ? STATE : state.municipalities.find(m => m.id === state.municipality);
// En «Un solo año» el periodo es ese año (desde = hasta); en «Entre dos fechas», los dos selectores.
const filters = () => ({ municipality: state.municipality, frequency: 'anual', from: state.mode === 'anio' ? $('to-period').value : $('from-period').value, to: $('to-period').value });
const dateText = value => value ? new Date(value).toLocaleString('es-MX', { timeZone: 'America/Mexico_City', dateStyle: 'medium', timeStyle: 'short' }).replace(/\.$/, '') : 'Sin actualización';
function localControls(busy = false) {
  $('local-controls').hidden = !local || statewide();
  if (!local || !state.backend) return;
  let supported = false;
  try { supported = state.backend.processingMunicipalities?.includes(state.municipality) && validateFilters(filters(), state.municipalities, state.snapshot.cutoff).every(p => state.backend.supportedPeriods.includes(p)); } catch {}
  $('refresh-cdse').disabled = busy || !supported || !state.backend.credentialsConfigured;
  $('processing-scope').textContent = !state.backend.credentialsConfigured ? 'El historial anual público se puede consultar. Faltan las credenciales para actualizar CDSE.' : supported ? 'Revisa imágenes y calidad Sentinel de este municipio. Reutiliza diagnósticos recientes y reanuda trabajos interrumpidos. Las hectáreas anuales proceden de MapBiomas.' : 'CDSE permite revisar años completos desde 2017. El año en curso todavía no se procesa como resultado anual.';
}
function message(text, kind = '') { $('query-message').hidden = !text; $('query-message').className = `message ${kind}`; $('query-message').textContent = text; }
function loading(value) { $('query-button').disabled = value || !state.snapshot; $('compare-button').disabled = value || !state.snapshot; $('query-button').querySelector('span').textContent = value ? 'Consultando historial…' : 'Consultar historial'; $('history-table').setAttribute('aria-busy', String(value)); localControls(value); }
function badge(record) {
  const variants = { cartografia_publica: ['data', 'Cartografía'], cartografia_parcial: ['pending', 'Parcial'], pendiente_validacion: ['pending', 'Sin superficie'], con_datos: ['data', 'Con datos'], sin_registros: ['', 'Sin datos'], en_curso: ['open', 'En curso'], no_habilitado: ['', 'No habilitado'], sin_procesar: ['pending', 'Sin procesar'] };
  const [kind, label] = variants[record.status] || ['', 'No disponible'];
  return element('span', `badge ${kind}`, label);
}
function setComparisonMode(on) { state.comparing = on; $('compare-maps').hidden = !on; document.querySelector('.map-tools').hidden = on; document.querySelector('.map-panel').hidden = on; }
function hideComparison() { state.compareMapsController?.abort(); state.compareMapsRequest = (state.compareMapsRequest || 0) + 1; $('comparison-section').hidden = true; $('comparison-body').replaceChildren(); if (state.comparing) { setComparisonMode(false); updateScale(); } }
function clearLandUseMap() {
  state.landUse = null; $('landuse-option').disabled = true;
  if (state.mapMetric === 'landuse') { state.mapMetric = 'change'; $('map-metric').value = 'change'; }
}
function hideAnalysis() { state.analysisRequest = (state.analysisRequest || 0) + 1; state.analysisController?.abort(); state.markers = new Map(); $('analysis-panel').hidden = true; }
function hideOrigins() { state.originsRequest = (state.originsRequest || 0) + 1; state.originsController?.abort(); $('origins-section').hidden = true; }
function hideComposition() { $('composition-section').hidden = true; clearLandUseMap(); }
function clearResults(text = 'Filtros actualizados. Pulsa Consultar historial para ver los resultados.', { keepComparison = false, keepComposition = false, keepAnalysis = false } = {}) {
  if (!keepComparison) hideComparison();
  if (!keepAnalysis) hideAnalysis();
  if (!keepComposition) { hideComposition(); hideOrigins(); }
  state.controller?.abort(); state.request++; state.rows = []; state.selected = null;
  $('history-body').replaceChildren(); $('timeline').replaceChildren(element('p', 'secondary', 'Consulta el historial para seleccionar un periodo.'));
  $('result-count').textContent = '—'; $('result-context').textContent = 'Consulta pendiente';
  $('detail-title').textContent = 'Detalle de la consulta'; $('detail-status').replaceChildren();
  $('detail-content').replaceChildren(element('p', 'secondary', 'Selecciona los filtros y consulta el historial.'));
  $('form-error').hidden = true; $('municipality-input').removeAttribute('aria-invalid'); $('announcement').textContent = '';
  message(text); loading(false); updateMap();
}
function populatePeriods() {
  if (!state.snapshot) return;
  const periods = availablePeriods('anual', state.snapshot.cutoff);
  for (const id of ['from-period', 'to-period']) $(''+id).replaceChildren(...periods.map(p => new Option(periodLabel(p), p)));
  $('from-period').value = '2024';
  $('to-period').value = '2025';
}
async function query({ update = false } = {}) {
  if (!state.snapshot) return;
  const params = filters();
  try { validateFilters(params, state.municipalities, state.snapshot.cutoff); }
  catch (error) { $('form-error').textContent = error.message; $('form-error').hidden = false; if (!params.municipality) $('municipality-input').setAttribute('aria-invalid', 'true'); return false; }
  clearResults('');
  const request = ++state.request;
  state.controller = new AbortController();
  loading(true); message('Consultando historial…', 'loading');
  try {
    if (local) {
      const signal = state.controller.signal;
      const result = update ? await api.update(params, { signal, onProgress: job => {
        if (request === state.request) message(`${job.message} Periodos: ${job.completed} de ${job.total}.`, 'loading');
      } }) : await api.history(params, signal);
      if (request !== state.request) return;
      state.rows = result.rows;
      const otherYears = (state.snapshot.municipalRecords?.[params.municipality] || []).filter(r => !result.rows.some(row => row.period === r.period));
      state.snapshot = { ...state.snapshot, cutoff: result.cutoff, municipality: params.municipality, records: [...result.rows, ...otherYears] };
    } else {
      const response = await fetch('./data/piloto.json', { cache: 'no-store', signal: state.controller.signal });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      let snapshot = await response.json();
      if (request !== state.request) return;
      if (!Array.isArray(snapshot.records) || !/^\d{4}-\d{2}-\d{2}$/.test(snapshot.cutoff)) throw new Error('Respuesta incompleta');
      if (local) snapshot = restrictReferences(snapshot, state.backend);
      state.snapshot = snapshot;
      state.rows = buildHistory('real', params, state.municipalities, snapshot);
    }
    state.selected = state.rows.at(-1).period;
    $('result-context').textContent = `${municipality().name} · ${statewide() ? '125 municipios · ' : ''}Anual`;
    $('result-count').textContent = `${state.rows.length} periodo${state.rows.length === 1 ? '' : 's'}`;
    const pending = state.rows.some(r => r.status === 'pendiente_validacion');
    const numeric = state.rows.some(r => r.forestHa != null);
    if (local && state.backend.referenceError) message('La cartografía guardada no pasó las comprobaciones de integridad. No se muestran sus superficies. Revisa los archivos de referencia.', 'error');
    else if (pending) message('Hay periodos con observaciones CDSE sin superficie forestal publicada.', 'warning');
    else if (statewide() && state.rows.some(r => r.status === 'cartografia_parcial')) message('Hay años sin información completa para los 125 municipios. El total y su cambio se muestran solo cuando todos los municipios son comparables.', 'warning');
    else if (state.rows.some(r => r.status === 'referencia_invalida')) message('La referencia de este municipio no pasó las comprobaciones de integridad. No se muestran sus superficies.', 'error');
    else if (state.rows.some(r => r.status === 'no_habilitado')) message('No hay superficies disponibles para estos años. La cartografía pública disponible comprende 2017–2025.', 'warning');
    else if (state.rows.some(r => r.status === 'sin_procesar')) message('Hay periodos sin procesar. Actualiza CDSE para revisar su disponibilidad.', 'warning');
    else if (!numeric) message('No hay registros históricos disponibles para este municipio y los periodos seleccionados.', 'warning');
    else if (state.rows.some(isReference)) message(statewide() ? 'Suma anual de los 125 municipios · MapBiomas. Cada cambio compara el total con el año inmediatamente anterior.' : 'Superficie anual de la cartografía pública MapBiomas. Cada cambio compara con el año inmediatamente anterior.', '');
    else message('');
    renderHistory(); selectPeriod(state.selected);
    $('announcement').textContent = `Consulta completada: ${state.rows.length} periodos para ${municipality().name}.`;
    return true;
  } catch (error) {
    if (error.name === 'AbortError' || request !== state.request) return;
    message(error instanceof ServiceError ? `${error.message} Tus filtros se conservan. ${update ? 'Puedes reintentar con Actualizar CDSE o consultar el historial guardado.' : 'Pulsa Consultar historial para reintentar.'}` : 'No fue posible consultar el historial. Conservamos tus filtros; pulsa Consultar historial para reintentar.', 'error');
    $('announcement').textContent = 'Error de consulta. Puedes reintentar.';
    return false;
  } finally { if (request === state.request) loading(false); }
}
function compare() {
  if (!state.snapshot) return;
  closeOptions(); $('form-error').hidden = true; $('municipality-input').removeAttribute('aria-invalid');
  const params = filters();
  let result;
  try { result = buildComparison(params, state.municipalities, state.snapshot); }
  catch (error) { $('form-error').textContent = error.message; $('form-error').hidden = false; if (!params.municipality) $('municipality-input').setAttribute('aria-invalid', 'true'); return false; }
  clearResults('Comparación entre fechas activa: los mapas y la línea de tiempo muestran solo los dos años. Pulsa Consultar historial para ver todos los años.', { keepComparison: true });
  $('result-context').textContent = `${municipality().name} · comparación ${result.from} y ${result.to}`;
  renderComparison(result);
  state.rows = [result.from, result.to].map(period => buildHistory('real', { ...params, from: period, to: period }, state.municipalities, state.snapshot)[0]);
  setComparisonMode(true); renderComparisonMaps(result); renderTimeline(); selectPeriod(result.to);
  $('comparison-section').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); $('comparison-section').focus({ preventScroll: true });
  return true;
}
function renderComparison(result) {
  $('comparison-section').hidden = false;
  $('comparison-range').textContent = `${result.from} → ${result.to}`;
  $('comparison-context').textContent = `${result.name} · ${result.from} frente a ${result.to}${result.municipality === STATE_ID ? ' · 125 municipios' : ''}`;
  $('comparison-from-heading').replaceChildren(document.createTextNode(result.from), document.createElement('br'), document.createTextNode('(ha)'));
  $('comparison-to-heading').replaceChildren(document.createTextNode(result.to), document.createElement('br'), document.createTextNode('(ha)'));
  const box = $('comparison-message');
  if (result.status !== 'completa') {
    box.className = 'message warning'; box.textContent = result.reason; box.hidden = false;
    $('comparison-wrap').hidden = true; $('comparison-body').replaceChildren();
    $('announcement').textContent = `Comparación no disponible. ${result.reason}`;
    return;
  }
  box.className = 'message'; box.textContent = `Superficie MapBiomas por tipo de bosque. Diferencia = ${result.to} − ${result.from}.`; box.hidden = false;
  $('comparison-wrap').hidden = false;
  const labels = { aumento: ['gain', 'Aumentó'], disminucion: ['loss', 'Disminuyó'], sin_cambio: ['', 'Sin cambio'] };
  $('comparison-body').replaceChildren(...result.rows.map(row => {
    const tr = element('tr', row.total ? 'total-row' : '');
    const name = element(row.total ? 'th' : 'td', '', row.name); if (row.total) name.scope = 'row';
    const diff = element('td', `numeric ${row.ha < 0 ? 'loss' : row.ha > 0 ? 'gain' : ''}`, `${signed(row.ha)}`);
    diff.append(element('span', 'subvalue', row.pct == null ? 'Sin base' : `${signed(row.pct)} %`));
    if (row.pct == null) diff.title = 'Porcentaje no calculable: la superficie del año inicial es cero.';
    const [kind, label] = labels[row.trend];
    const status = element('td'); status.append(element('span', `badge ${kind}`, label));
    tr.append(name, element('td', 'numeric', fmt(row.initialHa)), element('td', 'numeric', fmt(row.finalHa)), diff, status);
    return tr;
  }));
  const total = result.rows.at(-1);
  $('announcement').textContent = `Comparación ${result.from}–${result.to} para ${result.name}: superficie forestal ${total.trend === 'sin_cambio' ? 'sin cambio' : `${labels[total.trend][1].toLowerCase()} ${fmt(Math.abs(total.ha))} hectáreas`}.`;
}
const ORIGIN_STATUS = { probable: ['data', 'Probable'], requiere_revision: ['review', 'Requiere revisión'], no_determinado: ['', 'No determinado'] };
const chartWidth = id => Math.round($(id).clientWidth || 600); // se dibuja al ancho real: el texto conserva su tamaño
let resizeTimer;
new ResizeObserver(() => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { if (!$('analysis-panel').hidden && state.lastAnalysis && state.lastWidth !== $('analysis-panel').clientWidth) showAnalysis(state.lastAnalysis, { keepSelection: true }); }, 200); }).observe($('analysis-panel'));
function showAnalysis(analysis, { keepSelection = false } = {}) {
  $('analysis-panel').hidden = false; state.lastAnalysis = analysis; state.lastWidth = $('analysis-panel').clientWidth;
  $('analysis-kicker').textContent = `ANÁLISIS · ${analysis.name.toUpperCase()}`;
  $('analysis-title').textContent = `${analysis.from === analysis.to ? analysis.from : `${analysis.from}–${analysis.to}`}: masa forestal, especies y origen de los cambios`;
  const box = $('analysis-message');
  if (analysis.status === 'sin_datos') {
    box.hidden = false; box.className = 'message warning'; box.textContent = `${analysis.reason} Elige años con cartografía (2017–2025) para ver las gráficas.`;
    $('analysis-body').hidden = true;
  } else {
    box.hidden = analysis.status !== 'parcial'; box.className = 'message warning';
    box.textContent = analysis.status === 'parcial' ? `Faltan resultados para ${analysis.missing.map(m => m.label).join(', ')}. Las gráficas muestran esos años sin datos; no se interpolan.` : '';
    $('analysis-body').hidden = false;
    $('analysis-text').replaceChildren(...analysis.summary.map(s => element('li', '', s)));
    const missing = new Set(analysis.missing.map(m => m.period));
    const points = analysis.rows.map(r => ({ label: r.period, value: !missing.has(r.period) && r.forestHa != null ? r.forestHa : null }));
    $('chart-forest').replaceChildren(forestLine(points, analysis.markers, `Superficie forestal de ${analysis.name} por año`, chartWidth('chart-forest')));
    const kinds = [...new Set(analysis.markers.map(m => m.kind))];
    $('chart-forest-legend').replaceChildren(...(kinds.length ? kinds.map(k => { const s = element('span'); s.append(markerIcon(k), document.createTextNode(MARKER_NAMES[k])); return s; }) : [element('span', '', 'Sin eventos marcados en el periodo.')]));
    const changes = analysis.rows.filter(r => analysis.from === analysis.to || Number(r.period) > Number(analysis.from)).map(r => ({ label: r.period, value: missing.has(r.period) ? null : r.change?.ha ?? null }));
    $('chart-change').replaceChildren(changes.length ? changeBars(changes, `Cambio anual de la superficie forestal de ${analysis.name}`, analysis.sudden, chartWidth('chart-change')) : element('p', 'chart-empty', 'Se necesita más de un año para mostrar el cambio anual.'));
    const shareRow = (lu, year) => ({ label: year, segments: ANALYSIS_GROUP_ORDER.map(code => { const g = lu.groups.find(x => x.code === code); return g ? { code, name: g.name, value: g.ha, pct: g.territoryPct, color: ANALYSIS_GROUP_COLORS[code] } : null; }).filter(Boolean) });
    const lu = analysis.landUse;
    const landRows = [lu.from && shareRow(lu.from, analysis.first.period), lu.to && analysis.last !== analysis.first && shareRow(lu.to, analysis.last.period)].filter(Boolean);
    $('chart-landuse-sub').textContent = `Proporción del territorio · ${landRows.map(r => r.label).join(' y ')}`;
    $('chart-landuse').replaceChildren(landRows.length ? shareBars(landRows, `Uso de suelo de ${analysis.name}`, chartWidth('chart-landuse')) : element('p', 'chart-empty', 'Sin datos de uso de suelo.'));
    const groups = (lu.to || lu.from)?.groups || [];
    $('chart-landuse-legend').replaceChildren(...ANALYSIS_GROUP_ORDER.map(code => groups.find(g => g.code === code)).filter(Boolean).map(g => { const s = element('span'); const sw = element('i', 'chart-swatch'); sw.style.background = ANALYSIS_GROUP_COLORS[g.code]; s.append(sw, document.createTextNode(`${g.name} ${fmt(g.territoryPct)} %`)); return s; }));
    if (analysis.origins) renderOriginsChart(analysis.origins);
    else if (analysis.first === analysis.last) renderOriginsChart(null, 'Se necesitan dos años con datos para ver el origen de los cambios.');
    else if (!local) renderOriginsChart(null, 'El origen probable requiere el servidor local (transiciones de MapBiomas).');
    else $('chart-origins').replaceChildren(element('p', 'chart-empty', 'Consultando el origen probable…'));
  }
  state.markers = new Map();
  for (const m of analysis.markers) state.markers.set(m.period, [...(state.markers.get(m.period) || []), m]);
  // Los eventos se marcan en la línea de tiempo vigente (historial completo o las dos fechas de la comparación).
  renderTimeline(); if (state.selected && state.rows.some(r => r.period === state.selected)) selectPeriod(state.selected);
}
function renderOriginsChart(origins, note) {
  const sub = $('chart-origins-sub');
  if (!origins) { sub.textContent = 'Transiciones MapBiomas'; $('chart-origins').replaceChildren(element('p', 'chart-empty', note)); return; }
  sub.textContent = `${origins.from}–${origins.to} · pérdida bruta ${fmt(origins.totals.loss)} ha`;
  if (!origins.losses.length) { $('chart-origins').replaceChildren(element('p', 'chart-empty', `Sin pérdidas de bosque entre ${origins.from} y ${origins.to}.`)); return; }
  const statusNote = { probable: 'probable', requiere_revision: 'requiere revisión', no_determinado: 'no determinado' };
  $('chart-origins').replaceChildren(hBars(origins.losses.map(l => ({ label: l.label, value: l.ha, note: statusNote[l.status] })), `Origen probable de la pérdida de bosque en ${origins.from}–${origins.to}`, undefined, chartWidth('chart-origins')));
}
// Tipo de consulta: primero el territorio, luego «Un solo año» o «Entre dos fechas»; según eso se muestran los controles.
function setMode(mode) {
  state.mode = mode;
  for (const b of document.querySelectorAll('.mode-options button')) b.setAttribute('aria-pressed', String(b.dataset.mode === mode));
  $('period-controls').hidden = false; $('mode-hint').hidden = true;
  const single = mode === 'anio';
  $('from-field').hidden = single; $('period-range').classList.toggle('single', single);
  $('to-label').textContent = single ? 'Año' : 'Hasta';
  $('period-hint').textContent = single ? 'Revisa un año y su cambio respecto al año anterior.' : 'Revisa el periodo completo o compara directamente las dos fechas.';
  $('compare-button').hidden = single;
  clearResults('Pulsa Consultar historial para ver los resultados.');
}
// Origen de los cambios: con un solo año se mide respecto al año anterior; entre dos fechas, de «Desde» a «Hasta».
function originRange(params) {
  if (params.from === params.to) return Number(params.to) - 1 >= 2016 ? { municipality: params.municipality, from: String(Number(params.to) - 1), to: params.to } : null;
  return Number(params.from) < Number(params.to) ? { municipality: params.municipality, from: params.from, to: params.to } : null;
}
function startOrigins(range, onLoaded) {
  hideOrigins();
  const request = state.originsRequest;
  const name = statewide() ? STATE.name : municipality().name;
  $('origins-section').hidden = false; $('origins-results').hidden = true; $('origins-warnings').replaceChildren();
  const box = $('origins-message'); box.hidden = false;
  if (!range) { $('origins-range').textContent = '—'; $('origins-context').textContent = name; box.className = 'message warning'; box.textContent = 'Elige dos años distintos para ver el origen de los cambios.'; renderOriginsChart(null, box.textContent); return; }
  $('origins-range').textContent = `${range.from} → ${range.to}`; $('origins-context').textContent = `${name} · cambios entre ${range.from} y ${range.to}`;
  if (!local) { box.className = 'message warning'; box.textContent = 'El origen de los cambios requiere el servidor local (consulta las transiciones de MapBiomas). Inicia la aplicación con iniciar-web.ps1.'; renderOriginsChart(null, box.textContent); return; }
  box.className = 'message loading'; box.textContent = 'Consultando las transiciones de cobertura de MapBiomas…';
  $('chart-origins-sub').textContent = 'Consultando transiciones de MapBiomas…';
  state.originsController = new AbortController();
  api.origins(range, state.originsController.signal).then(payload => {
    if (request !== state.originsRequest) return;
    const origins = buildOrigins(range, state.municipalities, state.snapshot, payload);
    renderOrigins(origins); onLoaded?.(origins);
  }).catch(error => {
    if (error.name === 'AbortError' || request !== state.originsRequest) return;
    box.className = 'message error'; box.textContent = `${error.message} Puedes reintentar con Consultar historial.`;
    renderOriginsChart(null, `Origen probable no disponible: ${error.message}`);
  });
}
// Un solo flujo para los dos botones: historial (todos los años) o comparación (solo las dos fechas).
// Ambos muestran además tipos de masa forestal, uso de suelo y especies, origen de los cambios y análisis.
async function consult(kind = 'historial') {
  if (!state.snapshot) return;
  closeOptions(); $('form-error').hidden = true; $('municipality-input').removeAttribute('aria-invalid');
  if (!state.mode) { $('form-error').textContent = 'Elige primero el tipo de consulta: un solo año o entre dos fechas.'; $('form-error').hidden = false; $('period-controls').hidden = false; return; }
  const params = filters();
  const token = state.consultRequest = (state.consultRequest || 0) + 1;
  const ok = kind === 'comparacion' ? compare() : await query();
  if (!ok || token !== state.consultRequest) return;
  const composition = buildComposition({ municipality: params.municipality, year: params.to }, state.municipalities, state.snapshot, state.catalog);
  renderComposition(composition);
  if (kind === 'historial') showLandUseMap(composition);
  const updateHistory = kind === 'historial';
  showAnalysis(buildAnalysis(params, state.municipalities, state.snapshot, state.catalog), { keepSelection: true, updateHistory });
  startOrigins(originRange(params), origins => {
    if (token !== state.consultRequest || $('analysis-panel').hidden) return;
    showAnalysis(buildAnalysis(params, state.municipalities, state.snapshot, state.catalog, origins), { keepSelection: true, updateHistory });
  });
}
function originRow(row) {
  const tr = element('tr'); const name = element('td', '', row.label);
  name.append(element('small', '', row.detail));
  if (row.transitions?.length) name.append(element('small', '', row.transitions.slice(0, 4).map(t => `${t.fromName} → ${t.toName}: ${fmt(t.ha)} ha`).join(' · ')));
  if (row.status === 'requiere_revision' && row.possibleLabels?.length) name.append(element('small', '', `Posibles orígenes: ${row.possibleLabels.join(', ')}.`));
  if (row.registered?.length) name.append(element('small', '', `Registros: ${row.registered.map(i => `${INCIDENT_LABELS[i.origin]} ${i.year}${i.areaHa != null ? ` (${fmt(i.areaHa)} ha)` : ''}`).join(' · ')}`));
  const [kind, label] = ORIGIN_STATUS[row.status]; const status = element('td'); status.append(element('span', `badge ${kind}`, label));
  tr.append(name, element('td', 'numeric', fmt(Math.abs(row.ha))), element('td', 'numeric', row.pct == null ? '—' : `${fmt(row.pct)} %`), status);
  return tr;
}
function renderOrigins(result) {
  const box = $('origins-message');
  if (result.status === 'sin_cambios') { box.className = 'message'; box.textContent = `No se detectaron cambios de bosque en ${result.name} entre ${result.from} y ${result.to}.`; return; }
  box.className = 'message'; box.textContent = `Origen probable según las transiciones de MapBiomas${result.cached ? ' (guardadas en el servidor)' : ''}.`;
  $('origins-warnings').replaceChildren(...result.warnings.map(w => element('div', 'message warning', w)));
  $('origins-results').hidden = false;
  const summary = [['Pérdida bruta', `${fmt(result.totals.loss)} ha`], ['Ganancia bruta', `${fmt(result.totals.gain)} ha`], ['Cambio neto', `${signed(result.totals.statsNet ?? result.totals.net)} ha`]];
  $('origins-summary').replaceChildren(...summary.map(([t, v]) => { const d = element('div'); d.append(element('dt', '', t), element('dd', '', v)); return d; }));
  const fill = (id, rows, empty) => $(id).replaceChildren(...(rows.length ? rows.map(originRow) : [(() => { const tr = element('tr'); const td = element('td', 'origins-empty', empty); td.colSpan = 4; tr.append(td); return tr; })()]));
  fill('origins-losses', result.losses, 'Sin pérdidas de bosque en el periodo.');
  fill('origins-gains', result.gains, 'Sin ganancias de bosque en el periodo.');
  $('origins-unexplained').replaceChildren();
  if (result.unexplained) { const p = element('div', 'message'); p.textContent = `No determinado: ${signed(result.unexplained.ha)} ha del cambio neto no se explican con las transiciones. ${result.unexplained.detail}`; $('origins-unexplained').append(p); }
  $('incidents-context').textContent = !result.incidentsAvailable ? 'No hay registros de incidentes (data/origenes/incendios-conafor.csv o registros.csv). El origen se basa solo en las transiciones.'
    : result.incidents.length ? `${result.incidents.length} registro${result.incidents.length === 1 ? '' : 's'} en el periodo${result.invalidIncidentRows ? `; ${result.invalidIncidentRows} filas inválidas no se usaron` : ''}.` : `Sin registros de incidentes en el periodo${result.invalidIncidentRows ? `; ${result.invalidIncidentRows} filas inválidas no se usaron` : ''}.`;
  $('incidents-list').replaceChildren(...result.incidents.map(i => { const li = element('li'); const text = element('span', '', `${i.label} · ${i.year}${i.areaHa != null ? ` · ${fmt(i.areaHa)} ha` : ''}`);
    text.append(element('small', '', `${i.agreement === 'coincide' ? `Coincide con: ${i.matches.join(', ')}` : i.agreement === 'contradice' ? 'No coincide con las transiciones del periodo: requiere revisión' : i.agreement === 'sin_perdida_asociada' ? 'Sin pérdida de bosque asociada en las transiciones (por ejemplo, incendio superficial)' : 'Sin comparar'}${i.source ? ` · Fuente: ${i.source}` : ''}`));
    li.append(text, element('b', '', i.agreement === 'contradice' ? 'Revisar' : i.agreement === 'coincide' ? 'Coincide' : i.agreement === 'sin_perdida_asociada' ? 'Sin pérdida' : '—')); return li; }));
  $('announcement').textContent = `Origen de los cambios en ${result.name}: pérdida ${fmt(result.totals.loss)} ha, ganancia ${fmt(result.totals.gain)} ha.`;
}
const pct = value => value == null ? '—' : `${fmt(value)} %`;
function fitMunicipality() {
  if (statewide() && state.mapMetric !== 'landuse') { setView([0, 0, 760, 660]); return; }
  const b = state.bounds.get(state.municipality); if (!b) return;
  const whole = statewide(); // el estado ocupa casi todo el mapa: márgenes menores
  const stage = $('map-stage'), ratio = stage.clientHeight / stage.clientWidth;
  if (state.mapMetric === 'landuse' && stage.clientWidth < 600 && ratio > 1) {
    // Pantalla angosta: el municipio ocupa la mitad superior y la leyenda queda debajo.
    const w = Math.max(45, (b[2] - b[0]) * (whole ? 1.1 : 1.5), (b[3] - b[1]) * 1.15 / (.36 * ratio)), h = w * ratio;
    setView([(b[0] + b[2] - w) / 2, (b[1] + b[3]) / 2 - .37 * h, w, h]); return;
  }
  if (state.mapMetric === 'landuse') {
    // Pantalla ancha: el municipio se desplaza a la derecha para dejar libre la leyenda.
    const w = Math.max(45, (b[2] - b[0]) * (whole ? 1.55 : 2.6), (b[3] - b[1]) * (whole ? 1.1 : 1.9) / Math.max(ratio, .1)), h = Math.max(45, (b[3] - b[1]) * (whole ? 1.1 : 1.9));
    setView([(b[0] + b[2]) / 2 - (whole ? .6 : .62) * w, (b[1] + b[3] - h) / 2, w, h]); return;
  }
  const w = Math.max(45, (b[2] - b[0]) * 1.9), h = Math.max(45, (b[3] - b[1]) * 1.9); setView([(b[0] + b[2] - w) / 2, (b[1] + b[3] - h) / 2, w, h]);
}
function showLandUseMap(result) {
  if (state.comparing) hideComparison();
  if (!result.landUse) { clearLandUseMap(); updateMap(); return; }
  const parts = result.landUse.groups.flatMap(g => g.classes.map(c => ({ ...c, group: g.name })));
  const info = state.landUse = { municipality: result.municipality, name: result.municipality === STATE_ID ? 'el Estado de México' : result.name, year: result.year, parts,
    tiles: null, tileStatus: local ? 'cargando' : 'sin_servidor', tileMessage: '' };
  $('landuse-option').disabled = false; state.mapMetric = 'landuse'; $('map-metric').value = 'landuse';
  updateMap(); fitMunicipality();
  if (!local) return;
  api.landUseTiles(result.municipality, result.year).then(data => {
    if (state.landUse !== info) return;
    info.tiles = data.tiles; info.tileStatus = 'listo'; info.attribution = data.attribution; updateMap();
  }).catch(error => {
    if (state.landUse !== info) return;
    info.tileStatus = 'error'; info.tileMessage = error.message; updateMap();
  });
}
function drawLandUseLayer() {
  const layer = $('land-use-layer'); layer.replaceChildren();
  const info = state.landUse;
  if (state.mapMetric !== 'landuse' || !info) return;
  layer.append(...landUseNodes(info, 'land-use-clip', () => { if (state.landUse === info && info.tileStatus === 'listo') { info.tileStatus = 'error'; info.tileMessage = 'No se pudieron cargar las imágenes del mapa de MapBiomas.'; updateMap(); } }));
}
// Capa de uso de suelo de un municipio (o del estado): teselas MapBiomas recortadas al límite INEGI o, sin ellas, franjas proporcionales.
function landUseNodes(info, clipId, onTileError, tileBounds = null) {
  // Para todo el estado, el contorno es la unión de los 125 municipios.
  const d = info.municipality === STATE_ID ? [...state.paths.values()].map(p => p.getAttribute('d')).join(' ') : state.paths.get(info.municipality)?.getAttribute('d');
  if (!d) return [];
  // Estado: unión de municipios contiguos (regla nonzero) y límites municipales finos; municipio: contorno grueso.
  const clipRule = info.municipality === STATE_ID ? 'nonzero' : 'evenodd', outlineClass = info.municipality === STATE_ID ? 'land-use-outline-thin' : 'land-use-outline';
  const clip = svgNode('clipPath', { id: clipId }); clip.append(svgNode('path', { d, 'clip-rule': clipRule }));
  const group = svgNode('g', { 'clip-path': `url(#${clipId})` });
  if (info.tiles && info.tileStatus === 'listo') {
    // Ubicación real: teselas del mapa MapBiomas del año, recortadas al límite INEGI.
    for (const t of tilesForBounds(tileBounds || state.geoBounds.get(info.municipality))) {
      const [x0, y0] = state.project([t.west, t.north]), [x1, y1] = state.project([t.east, t.south]);
      const image = svgNode('image', { href: info.tiles.replace('{z}', t.z).replace('{x}', t.x).replace('{y}', t.y), x: x0, y: y0, width: x1 - x0 + .04, height: y1 - y0 + .04, preserveAspectRatio: 'none', class: 'land-use-tile' }); // .04: evita costuras entre teselas
      image.addEventListener('error', onTileError, { once: true });
      group.append(image);
    }
  } else {
    const rings = parsePathRings(d);
    const xs = rings.flat().map(p => p[0]); const left = Math.min(...xs), width = Math.max(...xs) - left;
    for (const band of landUseBands(rings, info.parts)) group.append(svgNode('rect', { x: left, y: band.y0, width, height: Math.max(0, band.y1 - band.y0), fill: band.color }));
  }
  return [clip, group, svgNode('path', { d, fill: 'none', 'fill-rule': 'evenodd', class: outlineClass })];
}
function renderComposition(result) {
  $('composition-section').hidden = false;
  $('composition-year').textContent = result.year;
  $('composition-context').textContent = `${result.name} · año ${result.year} (selector «Hasta»)`;
  const box = $('composition-message'); box.hidden = false;
  if (result.status !== 'completa') {
    box.className = 'message warning'; box.textContent = result.reason;
    $('composition-wrap').hidden = true; $('composition-body').replaceChildren(); $('composition-absent').hidden = true;
  } else {
    box.className = 'message'; box.textContent = `Bosque cartografiado: ${fmt(result.totalHa)} ha (${pct(result.territoryPct)} del territorio). ${result.reason}`;
    $('composition-wrap').hidden = false;
    const rows = result.types.map(t => { const tr = element('tr'); tr.append(element('td', '', t.name), element('td', 'numeric', fmt(t.ha)), element('td', 'numeric', pct(t.forestPct)), element('td', 'numeric', pct(t.territoryPct))); return tr; });
    const total = element('tr', 'total-row'); const head = element('th', '', 'Total forestal'); head.scope = 'row';
    total.append(head, element('td', 'numeric', fmt(result.totalHa)), element('td', 'numeric', result.totalHa > 0 ? '100.00 %' : '—'), element('td', 'numeric', pct(result.territoryPct)));
    $('composition-body').replaceChildren(...rows, total);
    $('composition-absent').hidden = !result.absent.length;
    $('composition-absent').textContent = result.absent.length ? `Sin superficie cartografiada en ${result.year}: ${result.absent.join(', ')}.` : '';
  }
  const landUse = result.landUse;
  $('land-use-wrap').hidden = !landUse;
  $('land-use-context').textContent = landUse ? `Cobertura y uso de suelo de MapBiomas en ${result.year} para ${fmt(landUse.areaHa)} ha del territorio de la fuente. Las clases suman el 100 %.`
    : result.status === 'completa' ? 'No hay datos de uso de suelo para este periodo.' : `No hay uso de suelo cartografiado para ${result.year}.`;
  const landRows = [];
  for (const group of landUse?.groups || []) {
    const tr = element('tr', 'land-use-group'); const head = element('th'); head.scope = 'row';
    const swatch = element('i', 'land-use-swatch'); swatch.style.background = group.color; head.append(swatch, document.createTextNode(group.name));
    tr.append(head, element('td', 'numeric', fmt(group.ha)), element('td', 'numeric', pct(group.territoryPct))); landRows.push(tr);
    for (const item of group.classes) {
      if (group.classes.length === 1 && item.name === group.name) continue;
      const row = element('tr', 'land-use-class'); const name = element('td'); const dot = element('i', 'land-use-swatch'); dot.style.background = item.color;
      name.append(dot, document.createTextNode(item.name)); row.append(name, element('td', 'numeric', fmt(item.ha)), element('td', 'numeric', pct(item.territoryPct))); landRows.push(row);
    }
  }
  $('land-use-body').replaceChildren(...landRows);
  const hasSpecies = result.speciesLoaded && result.species.length > 0;
  $('species-message').hidden = hasSpecies; $('species-message').textContent = result.speciesReason;
  $('species-wrap').hidden = !hasSpecies;
  if (hasSpecies) {
    const counts = `${result.species.filter(sp => sp.rank === 'especie').length} especies y ${result.species.filter(sp => sp.rank === 'genero').length} géneros identificados en ${result.sites} sitios del INFyS (${result.years.join(', ')}).`;
    $('species-message').hidden = false; $('species-message').className = 'message';
    $('species-message').textContent = `${counts}${result.unidentifiedTrees ? ` ${result.unidentifiedTrees} árboles sin identificación taxonómica no se incluyen.` : ''} Los registros de género no se asignan a una especie.`;
  } else $('species-message').className = 'message warning';
  $('species-body').replaceChildren(...(hasSpecies ? result.species.map(sp => { const tr = element('tr'); const name = element('td', '', sp.name); if (sp.rank === 'genero') name.append(element('small', 'rank-note', 'solo género')); tr.append(name, element('td', '', sp.family || '—'), element('td', 'numeric', String(sp.trees)), element('td', 'numeric', String(sp.sites))); return tr; }) : []));
  $('communities-context').textContent = !result.catalogLoaded ? 'No se pudo cargar la información de inventario forestal.'
    : result.sites ? `${result.sites} sitios del INFyS (${result.years.join(', ')}). Comunidad vegetal de la Serie VII de INEGI en cada sitio; no es superficie.` : `No hay sitios de muestreo del INFyS en ${result.name}.`;
  $('communities-list').replaceChildren(...result.communities.map(c => { const li = element('li'); const text = element('span', '', c.name); text.append(element('small', '', c.formation)); li.append(text, element('b', '', `${c.sites} sitio${c.sites === 1 ? '' : 's'}`)); return li; }));
  $('announcement').textContent = `Composición forestal de ${result.name} en ${result.year}: ${result.status === 'completa' ? `${result.types.length} tipos de masa forestal` : 'sin clasificación'}; ${hasSpecies ? `${result.species.length} especies registradas` : 'especies no disponibles'}.`;
}
const coverageValue = record => isReference(record) && record.forestHa != null && record.referenceAreaHa > 0 ? record.forestHa / record.referenceAreaHa * 100 : null;
// Vista del mapa de comparación: el territorio elegido centrado, con la proporción del lienzo (760 × 660).
function comparisonView() {
  if (statewide()) return [0, 0, 760, 660];
  const b = state.bounds.get(state.municipality); if (!b) return [0, 0, 760, 660];
  const ratio = 660 / 760; let w = Math.max(40, (b[2] - b[0]) * 1.3), h = Math.max(40 * ratio, (b[3] - b[1]) * 1.3);
  if (h / w > ratio) w = h / ratio; else h = w * ratio;
  return [(b[0] + b[2] - w) / 2, (b[1] + b[3] - h) / 2, w, h];
}
// Mapas de comparación manipulables: arrastrar para mover, rueda o pellizco (dos dedos) para acercar y botones +, − y restablecer.
// Los dos mapas comparten la vista para comparar el mismo lugar en ambas fechas.
function setCompareView(view) {
  const home = state.compareHome; if (!home) return;
  let [x, y, w, h] = view;
  const minW = home[2] / 16, maxW = Math.max(home[2] * 1.6, 760);
  if (w < minW || w > maxW) { const k = Math.min(maxW, Math.max(minW, w)) / w; x += w * (1 - k) / 2; y += h * (1 - k) / 2; w *= k; h *= k; }
  // Sin perder de vista el territorio: el centro no sale de los límites del estado.
  x = Math.min(760 - w / 2, Math.max(-w / 2, x)); y = Math.min(660 - h / 2, Math.max(-h / 2, y));
  state.compareView = [x, y, w, h];
  const unit = w / 420;
  for (const key of ['from', 'to']) {
    const map = state.compareMaps?.[key]; if (!map) continue;
    map.svg.setAttribute('viewBox', state.compareView.join(' '));
    for (const c of map.svg.querySelectorAll('.fire-marker')) { c.setAttribute('r', fireRadius(Number(c.dataset.area)) * unit); c.setAttribute('stroke-width', unit * 1.3); }
  }
  // Al terminar de mover, se piden teselas más detalladas para la zona visible.
  clearTimeout(state.compareTilesTimer);
  state.compareTilesTimer = setTimeout(() => { for (const key of ['from', 'to']) { const map = state.compareMaps?.[key]; if (map?.info?.tileStatus === 'listo') map.draw(); } }, 350);
}
function compareTileBounds(municipality) {
  const full = state.geoBounds.get(municipality), view = state.compareView;
  if (!full || !view || !state.unproject) return full;
  const [west, north] = state.unproject([view[0], view[1]]), [east, south] = state.unproject([view[0] + view[2], view[1] + view[3]]);
  const b = [Math.max(full[0], west), Math.max(full[1], south), Math.min(full[2], east), Math.min(full[3], north)];
  return b[0] < b[2] && b[1] < b[3] ? b : full;
}
function zoomCompare(factor, [px, py] = [.5, .5]) {
  const [x, y, w, h] = state.compareView; const nw = w * factor, nh = h * factor;
  setCompareView([x + (w - nw) * px, y + (h - nh) * py, nw, nh]);
}
function compareControls() {
  const box = element('div', 'compare-controls'); box.setAttribute('aria-label', 'Controles de los mapas de comparación');
  for (const [label, text, action] of [['Acercar mapas', '+', () => zoomCompare(.7)], ['Alejar mapas', '−', () => zoomCompare(1 / .7)], ['Restablecer vista', '⟲', () => setCompareView(state.compareHome)]]) {
    const b = element('button', '', text); b.type = 'button'; b.title = label; b.setAttribute('aria-label', label); b.addEventListener('click', action); box.append(b);
  }
  return box;
}
function enableComparePanZoom(svg) {
  const pointers = new Map(); let last = null, moved = false;
  const rel = e => { const r = svg.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height, r.width]; };
  const gesture = () => { const ps = [...pointers.values()]; if (ps.length < 2) return null; const [a, b] = ps; return { mid: [(a.x + b.x) / 2, (a.y + b.y) / 2], dist: Math.hypot(a.x - b.x, a.y - b.y) }; };
  svg.addEventListener('wheel', e => { e.preventDefault(); const [px, py] = rel(e); zoomCompare(Math.exp(Math.max(-1, Math.min(1, e.deltaY / 300))), [px, py]); }, { passive: false });
  svg.addEventListener('pointerdown', e => {
    // En pantallas táctiles un dedo desplaza la página; dos dedos mueven y acercan el mapa.
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, type: e.pointerType });
    moved = false; last = pointers.size === 1 ? { x: e.clientX, y: e.clientY } : null;
  });
  svg.addEventListener('pointermove', e => {
    const p = pointers.get(e.pointerId); if (!p) return;
    const before = gesture(); p.x = e.clientX; p.y = e.clientY; const after = gesture();
    const r = svg.getBoundingClientRect(), [x, y, w, h] = state.compareView, k = w / r.width;
    if (before && after) {
      moved = true; e.preventDefault();
      const factor = before.dist / Math.max(after.dist, 1), nw = w * factor, nh = h * factor;
      const ax = x + (before.mid[0] - r.left) * k, ay = y + (before.mid[1] - r.top) * k; // punto bajo los dedos
      setCompareView([ax - (after.mid[0] - r.left) * nw / r.width, ay - (after.mid[1] - r.top) * nw / r.width, nw, nh]);
      return;
    }
    if (pointers.size !== 1 || p.type === 'touch' || !last) return;
    const dx = e.clientX - last.x, dy = e.clientY - last.y;
    if (!moved && Math.hypot(dx, dy) < 4) return;
    if (!moved) { moved = true; svg.setPointerCapture(e.pointerId); svg.classList.add('dragging'); }
    last = { x: e.clientX, y: e.clientY };
    setCompareView([x - dx * k, y - dy * k, w, h]);
  });
  const end = e => { pointers.delete(e.pointerId); svg.classList.remove('dragging'); last = null; };
  for (const type of ['pointerup', 'pointercancel', 'pointerleave']) svg.addEventListener(type, end);
  // Un arrastre no debe elegir el municipio que quedó bajo el cursor.
  svg.addEventListener('click', e => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = false; } }, true);
}
// HU-MAF-02 · Dos mapas (Desde y Hasta) con el uso de suelo de cada año; en «Hasta», los incendios de CONAFOR del periodo.
function renderComparisonMaps(result) {
  const token = state.compareMapsRequest = (state.compareMapsRequest || 0) + 1;
  state.compareMapsController?.abort(); state.compareMapsController = new AbortController();
  const signal = state.compareMapsController.signal;
  const view = comparisonView(), unit = view[2] / 420; // ≈ 1 px en pantalla
  state.compareHome = view; state.compareView = view;
  const params = { municipality: result.municipality, from: result.from, to: result.to };
  const landUses = {}, maps = {};
  const name = result.municipality === STATE_ID ? 'el Estado de México' : result.name;
  for (const [key, slot, period, total] of [['from', 'compare-map-from', result.from, result.initial], ['to', 'compare-map-to', result.to, result.final]]) {
    const landUse = buildComposition({ municipality: result.municipality, year: period }, state.municipalities, state.snapshot, state.catalog).landUse;
    landUses[key] = landUse;
    const info = landUse && { municipality: result.municipality, year: period, parts: landUse.groups.flatMap(g => g.classes.map(c => ({ ...c, group: g.name }))), tiles: null, tileStatus: local ? 'cargando' : 'sin_servidor' };
    const svg = svgNode('svg', { viewBox: view.join(' '), role: 'group', 'aria-label': `Uso de suelo de ${name} en ${period}` });
    const context = svgNode('g', {}), overlay = svgNode('g', {}), fires = svgNode('g', { class: 'fire-layer' });
    for (const m of state.municipalities) {
      const base = state.paths.get(m.id); if (!base) continue;
      const selected = m.id === result.municipality;
      const path = svgNode('path', { d: base.getAttribute('d'), class: 'municipality-shape compare-context', 'fill-rule': 'evenodd', fill: selected && !landUse ? '#cbd5e1' : '#e6ebe7', 'stroke-width': unit * .8, role: 'button', tabindex: '0', 'aria-label': `${m.name}. Comparar este municipio.` });
      const title = svgNode('title', {}); title.textContent = `${m.name} · pulsa para comparar este municipio`; path.append(title);
      const choose = () => { chooseMunicipality(m.id); consult('comparacion'); };
      path.addEventListener('click', choose);
      path.addEventListener('keydown', e => { if (['Enter', ' '].includes(e.key)) { e.preventDefault(); choose(); } });
      context.append(path);
    }
    svg.append(context, overlay, fires);
    const draw = () => { if (info && token === state.compareMapsRequest) overlay.replaceChildren(...landUseNodes(info, `compare-clip-${key}`, () => { if (info.tileStatus === 'listo') { info.tileStatus = 'error'; draw(); renderComparisonLegend(result, landUses, maps); } }, compareTileBounds(result.municipality))); };
    maps[key] = { info, draw, fires, period, svg };
    enableComparePanZoom(svg);
    draw();
    const record = total || getTerritoryRecord(period);
    const caption = element('figcaption');
    caption.append(element('strong', '', period), element('span', 'secondary', `${result.name}: ${record && isReference(record) && record.forestHa != null ? `${fmt(record.forestHa)} ha forestales` : 'sin resultado disponible'}`));
    $(slot).replaceChildren(caption, svg, compareControls());
    if (info && local) api.landUseTiles(result.municipality, period, signal).then(data => {
      if (token !== state.compareMapsRequest) return;
      info.tiles = data.tiles; info.tileStatus = 'listo'; draw(); renderComparisonLegend(result, landUses, maps);
    }).catch(error => { if (error.name === 'AbortError' || token !== state.compareMapsRequest) return; info.tileStatus = 'error'; draw(); renderComparisonLegend(result, landUses, maps); });
  }
  // Incendios: se consultan siempre; se destacan cuando hubo un cambio grande de la masa forestal.
  const sudden = buildAnalysis({ ...params, frequency: 'anual' }, state.municipalities, state.snapshot, state.catalog).markers.filter(m => m.kind === 'cambio_repentino').map(m => m.period);
  state.compareMaps = maps;
  maps.summary = buildFireSummary(result, sudden, null); maps.fireStatus = local ? 'cargando' : 'sin_servidor';
  renderComparisonLegend(result, landUses, maps);
  if (!local) return;
  api.fires(params, signal).then(payload => {
    if (token !== state.compareMapsRequest) return;
    maps.summary = buildFireSummary(result, sudden, payload); maps.fireStatus = 'listo';
    drawFires(maps.to.fires, maps.summary, state.compareView[2] / 420); renderComparisonLegend(result, landUses, maps);
  }).catch(error => {
    if (error.name === 'AbortError' || token !== state.compareMapsRequest) return;
    maps.fireStatus = 'error'; maps.fireMessage = error.message; renderComparisonLegend(result, landUses, maps);
  });
}
function drawFires(layer, summary, unit) {
  layer.replaceChildren();
  // Los más grandes primero para que los pequeños queden visibles encima.
  for (const fire of [...summary.fires].sort((a, b) => b.areaHa - a.areaHa)) {
    const [x, y] = state.project([fire.lon, fire.lat]);
    const circle = svgNode('circle', { cx: x, cy: y, r: fireRadius(fire.areaHa) * unit, 'data-area': fire.areaHa, class: `fire-marker${summary.large ? ' strong' : ''}`, 'stroke-width': unit * 1.3, tabindex: '0',
      'aria-label': `Incendio ${fire.year}: ${fmt(fire.areaHa)} ha, ${fire.vegetation}, causa ${fire.cause}` });
    const title = svgNode('title', {}); title.textContent = `Incendio forestal · ${fire.date || fire.year}\n${fmt(fire.areaHa)} ha · ${fire.vegetation}\nCausa: ${fire.cause} · CONAFOR ${fire.id || ''}`.trim(); circle.append(title);
    layer.append(circle);
  }
}
function renderComparisonLegend(result, landUses, maps) {
  const legend = $('compare-legend'); legend.replaceChildren();
  const note = maps.summary;
  if (note?.text) { const box = element('div', `message${note.large ? ' warning' : ''} compare-note${note.changeText ? '' : ' fire-only'}`); box.append(document.createTextNode(note.changeText), element('span', 'fire-only', note.fireText)); legend.append(box); }
  const classes = compareLandUse(landUses.from, landUses.to);
  if (classes.length) {
    legend.append(element('strong', '', `Uso de suelo · % del territorio ${result.from} → ${result.to}`));
    for (const c of classes) {
      const row = element('span'); const swatch = element('i', 'swatch'); swatch.style.background = c.color;
      const text = element('p', 'legend-text', `${c.name} · ${fmt(c.fromPct)} → ${fmt(c.toPct)} % `);
      if (Math.abs(c.diffPct) >= .01) text.append(element('b', 'diff', `(${signed(c.diffPct)})`));
      row.append(swatch, text);
      legend.append(row);
    }
  } else legend.append(element('strong', '', 'Uso de suelo no disponible para estos años.'));
  if (note?.fires.length) {
    const row = element('span', 'fire-key'); const dot = element('i', `fire-swatch${note.large ? ' strong' : ''}`);
    row.append(dot, document.createTextNode(`Incendio forestal CONAFOR ${Number(result.from) + 1}–${result.to} (tamaño según hectáreas; mapa ${result.to})`)); legend.append(row);
  }
  const tiles = [maps.from?.info, maps.to?.info].filter(Boolean);
  const located = tiles.length && tiles.every(i => i.tileStatus === 'listo');
  const pending = tiles.some(i => i.tileStatus === 'cargando');
  const notes = [located ? 'Ubicación de cada uso: mapa anual MapBiomas (30 m) recortado al límite INEGI.' : pending ? 'Cargando el mapa de MapBiomas…' : local ? 'No se pudo cargar el mapa de MapBiomas: se muestran franjas proporcionales al área de cada uso (no indican su ubicación).' : 'Sin servidor local: franjas proporcionales al área de cada uso (no indican su ubicación).'];
  const fireNote = (maps.fireStatus === 'cargando' ? 'Consultando incendios de CONAFOR…' : maps.fireStatus === 'error' ? `Incendios no disponibles: ${maps.fireMessage}` : maps.fireStatus === 'sin_servidor' ? 'Los incendios requieren el servidor local.' : 'Incendios: CONAFOR, polígonos de incendios forestales (punto central de cada polígono).');
  const small = element('small', 'legend-note', notes.join(' ')); small.append(element('span', 'fire-only', ` ${fireNote}`)); legend.append(small);
}
function getTerritoryRecord(period) { return buildHistory('real', { municipality: state.municipality, frequency: 'anual', from: period, to: period }, state.municipalities, state.snapshot)[0]; }
const MARKER_PATHS = { cambio_repentino: 'M6,0 L12,11 L0,11 Z', muestreo: 'M1,6 a5,5 0 1,0 10,0 a5,5 0 1,0 -10,0', incidente: 'M6,0 L12,6 L6,12 L0,6 Z' };
function markerIcon(kind) { const svg = svgNode('svg', { viewBox: '0 0 12 12', 'aria-hidden': 'true' }); svg.append(svgNode('path', { d: MARKER_PATHS[kind] })); return svg; }
function renderTimeline() {
  const buttons = state.rows.map(record => {
    const timeline = element('button', record.status === 'sin_registros' ? 'missing' : record.status === 'pendiente_validacion' ? 'pending' : '', periodLabel(record.period));
    timeline.dataset.period = record.period; timeline.setAttribute('aria-label', `${periodLabel(record.period)}: ${badge(record).textContent}`);
    timeline.append(element('small', '', badge(record).textContent)); timeline.addEventListener('click', () => selectPeriod(record.period));
    const marks = state.markers?.get(record.period) || [];
    if (marks.length) {
      const box = element('span', 'timeline-markers'); for (const m of marks) box.append(markerIcon(m.kind));
      timeline.append(box); timeline.title = marks.map(m => m.label).join('\n');
      timeline.setAttribute('aria-label', `${timeline.getAttribute('aria-label')}. ${marks.map(m => m.label).join('. ')}`);
    }
    return timeline;
  });
  $('timeline').replaceChildren(...buttons);
}
function renderHistory() {
  $('area-heading').replaceChildren(document.createTextNode('Superficie'), document.createElement('br'), document.createTextNode('(ha)'));
  const rows = [];
  for (const record of state.rows) {
    const tr = element('tr', 'history-row'); tr.dataset.period = record.period;
    const periodCell = element('td');
    const button = element('button', 'period-button', periodLabel(record.period)); button.type = 'button'; button.addEventListener('click', () => selectPeriod(record.period)); periodCell.append(button);
    const area = element('td', 'numeric', fmt(record.forestHa)); if (record.forestHa == null) area.setAttribute('aria-label', 'Superficie no disponible');
    const change = element('td', `numeric ${record.change.ha < 0 ? 'loss' : record.change.ha > 0 ? 'gain' : ''}`, signed(record.change.ha));
    change.title = `${periodLabel(record.reference)}: ${record.changeReason}`;
    change.append(element('span', 'subvalue', record.change.pct == null ? '—' : `${signed(record.change.pct)} %`));
    const status = element('td'); status.append(badge(record));
    tr.append(periodCell, area, change, status); rows.push(tr);
  }
  $('history-body').replaceChildren(...rows); renderTimeline();
}
function selectPeriod(period) {
  const record = state.rows.find(r => r.period === period); if (!record) return;
  state.selected = period;
  for (const tr of $('history-body').children) { const active = tr.dataset.period === period; tr.classList.toggle('active', active); tr.querySelector('button').setAttribute('aria-pressed', String(active)); }
  for (const button of $('timeline').children) button.setAttribute('aria-current', String(button.dataset.period === period));
  $('detail-title').textContent = `${periodLabel(period)} · ${municipality().name}`;
  $('detail-status').replaceChildren(badge(record));
  const grid = element('div', 'detail-grid');
  const item = (title, value, note) => { const dl = element('dl', 'detail-item'); const dd = element('dd', '', value); if (note) dd.append(element('small', '', note)); dl.append(element('dt', '', title), dd); return dl; };
  grid.append(item(statewide() ? 'Total forestal estatal' : isReference(record) ? 'Bosque cartografiado' : 'Superficie forestal', record.forestHa == null ? 'No disponible' : `${fmt(record.forestHa)} ha`, record.status === 'en_curso' || record.provisional ? `Periodo en curso · corte ${state.snapshot.cutoff}` : isReference(record) ? record.sourceLabel : 'Observaciones CDSE'));
  grid.append(item(isReference(record) ? 'Cambio cartográfico neto' : 'Cambio neto', record.change.ha == null ? 'No disponible' : `${signed(record.change.ha)} ha`, record.change.pct == null ? record.referenceHa === 0 ? 'Porcentaje: base cero' : 'Porcentaje no disponible' : `${signed(record.change.pct)} %`));
  grid.append(item('Periodo de referencia', periodLabel(record.reference), record.referenceHa == null ? 'Superficie no disponible' : `${fmt(record.referenceHa)} ha`));
  const note = element('p', 'detail-note', clean(`${record.reason} ${record.changeReason}`));
  const quality = element('p', 'detail-observation', record.coveragePct != null ? `Cobertura válida por área: ${fmt(record.coveragePct)} %.` : 'Cobertura válida por área: no disponible.');
  if (record.observationPct != null) quality.append(document.createTextNode(` Diagnóstico SCL: ${fmt(record.observationPct)} % de los píxeles observados al menos un día cumple el mínimo temporal. No es porcentaje de bosque, no está ponderado por área y no aplica el margen de nubes de 40 m.`));
  $('detail-content').replaceChildren(grid, note, quality);
  if (isReference(record)) {
    quality.textContent = `${statewide() ? `Municipios incluidos: ${record.includedMunicipalities} de 125. Área de los municipios de la fuente` : 'Área municipal de la fuente'}: ${fmt(record.referenceAreaHa)} ha. Cobertura cartográfica: ${fmt(record.mappedCoveragePct)} %. Incluye relleno temporal; no mide disponibilidad de observaciones sin nubes.`;
    const source = element('p', 'detail-observation');
    const link = element('a', '', 'MapBiomas México · Colección 1'); link.href = 'https://mexico.mapbiomas.org/'; link.target = '_blank'; link.rel = 'noopener';
    source.append(link, document.createTextNode(` · Consulta: ${dateText(record.sourceUpdatedAt)}. Límite: ${record.geometryVersion || 'No disponible'}. El mapa INEGI de esta página sirve para localizar los municipios; tiene límites diferentes.`));
    $('detail-content').append(source);
    const classes = element('p', 'detail-observation', record.forestClasses.map(c => `${c.name}: ${fmt(c.ha)} ha`).join(' · '));
    $('detail-content').append(classes);
  }
  if (local && record.catalogProducts != null) {
    const catalog = element('p', 'detail-catalog');
    catalog.textContent = `Catálogo CDSE: ${record.catalogProducts} productos y ${record.observationDays} días con observaciones. Consultado: ${dateText(record.catalogUpdatedAt)}.`;
    if (record.qualityUpdatedAt) catalog.append(document.createTextNode(` Auditoría SCL: ${dateText(record.qualityUpdatedAt)}${record.qualitySource === 'cache_scl' || record.qualitySource === 'piloto_importado' ? ' (resultado guardado)' : ''}.`));
    $('detail-content').append(catalog);
    if (isReference(record) && record.observationPct != null) $('detail-content').append(element('p', 'detail-observation', `Calidad Sentinel: ${fmt(record.observationPct)} % de los píxeles observados cumple el mínimo temporal SCL. Es un diagnóstico de observaciones, no porcentaje de bosque ni cobertura ponderada por área; no aplica margen espacial de nubes.`));
  }
  updateMap(); $('announcement').textContent = `Mostrando ${periodLabel(period)}.`;
}

// A compact map of the official municipal geometries, in a local equirectangular display.
// Area is never computed from these simplified display paths.
function createMap() {
  const points = [];
  const rings = geometry => geometry.type === 'Polygon' ? geometry.coordinates : geometry.coordinates.flat();
  for (const f of state.features) for (const ring of rings(f.geometry)) points.push(...ring);
  const lons = points.map(p => p[0]), lats = points.map(p => p[1]);
  const minLon = Math.min(...lons), maxLon = Math.max(...lons), minLat = Math.min(...lats), maxLat = Math.max(...lats);
  const cosine = Math.cos((minLat + maxLat) / 2 * Math.PI / 180);
  const width = (maxLon - minLon) * cosine, height = maxLat - minLat;
  const scale = Math.min(660 / width, 570 / height); state.kmPerUnit = 111.32 / scale;
  const project = state.project = p => [(p[0] - minLon) * cosine * scale + (760 - width * scale) / 2, (maxLat - p[1]) * scale + (660 - height * scale) / 2];
  state.unproject = ([x, y]) => [(x - (760 - width * scale) / 2) / (cosine * scale) + minLon, maxLat - (y - (660 - height * scale) / 2) / scale];
  const paths = [];
  for (const f of state.features) {
    const m = f.properties; const all = [];
    const d = rings(f.geometry).map(ring => { const projected = ring.map(project); all.push(...projected); return projected.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(2)},${p[1].toFixed(2)}`).join(' ') + 'Z'; }).join(' ');
    const xs = all.map(p => p[0]), ys = all.map(p => p[1]);
    state.bounds.set(m.id, [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]);
    const lonlat = rings(f.geometry).flat(); state.geoBounds.set(m.id, [Math.min(...lonlat.map(p => p[0])), Math.min(...lonlat.map(p => p[1])), Math.max(...lonlat.map(p => p[0])), Math.max(...lonlat.map(p => p[1]))]);
    const path = svgNode('path', { d, class: 'municipality-shape', 'fill-rule': 'evenodd', fill: '#cedacb', role: 'button', tabindex: '0', 'aria-label': `Consultar ${m.name}`, 'data-id': m.id });
    const pick = () => { chooseMunicipality(m.id); if (state.mode) consult(); };
    path.addEventListener('click', pick);
    path.addEventListener('keydown', e => { if (['Enter', ' '].includes(e.key)) { e.preventDefault(); pick(); } });
    const showTip = () => {
      const rec = state.mapRows.get(m.id);
      $('map-tooltip').textContent = `${m.name} · ${isReference(rec) && rec.forestHa != null ? `${fmt(rec.forestHa)} ha · Cambio ${signed(rec.change.ha)} ha (${signed(rec.change.pct)} %) respecto a ${rec.reference}` : 'Sin resultado disponible'}`;
      $('map-tooltip').hidden = false;
    };
    path.addEventListener('pointerenter', showTip); path.addEventListener('focus', showTip);
    path.addEventListener('pointerleave', () => $('map-tooltip').hidden = true); path.addEventListener('blur', () => $('map-tooltip').hidden = true);
    state.paths.set(m.id, path); paths.push(path);
  }
  // Límites del estado completo (unión de los 125 municipios) para enfocar y recortar el mapa estatal.
  const all = [...state.bounds.values()], geo = [...state.geoBounds.values()];
  state.bounds.set(STATE_ID, [Math.min(...all.map(b => b[0])), Math.min(...all.map(b => b[1])), Math.max(...all.map(b => b[2])), Math.max(...all.map(b => b[3]))]);
  state.geoBounds.set(STATE_ID, [Math.min(...geo.map(b => b[0])), Math.min(...geo.map(b => b[1])), Math.max(...geo.map(b => b[2])), Math.max(...geo.map(b => b[3]))]);
  $('municipal-shapes').replaceChildren(...paths); updateMap(); updateScale();
}
function mapValue(record) {
  return state.mapMetric === 'change' ? record?.change?.pct : isReference(record) && record.forestHa != null && record.referenceAreaHa > 0 ? record.forestHa / record.referenceAreaHa * 100 : null;
}
function updateMap() {
  const chosen = municipality();
  $('map-tooltip').hidden = true;
  $('map-title').textContent = chosen?.name || 'Estado de México';
  const landUse = state.mapMetric === 'landuse' && state.landUse;
  $('map-kicker').textContent = landUse ? 'USO DE SUELO · MAPBIOMAS' : state.mapMetric === 'change' ? 'CAMBIO ANUAL · MAPBIOMAS' : 'SUPERFICIE FORESTAL · MAPBIOMAS';
  $('map-subtitle').textContent = landUse ? (landUse.tileStatus === 'listo' ? `${landUse.year} · ubicación de cada uso en ${landUse.name}` : `${landUse.year} · proporción de cada uso en ${landUse.name}`) : state.selected ? state.mapMetric === 'change' ? `${state.selected} respecto a ${Number(state.selected) - 1} · por municipio` : `${state.selected} · porcentaje de la superficie municipal` : 'Selecciona el territorio y consulta un periodo';
  $('fit-municipality').textContent = statewide() ? 'Ver todo el estado' : 'Ver municipio';
  $('fit-municipality').title = statewide() ? 'Restablecer vista del estado' : 'Acercar al municipio seleccionado';
  state.mapRows.clear();
  for (const m of state.municipalities) {
    const path = state.paths.get(m.id); if (!path) continue;
    const selected = m.id === state.municipality;
    const record = state.selected ? buildHistory('real', { municipality: m.id, frequency: 'anual', from: state.selected, to: state.selected }, state.municipalities, state.snapshot)[0] : null;
    state.mapRows.set(m.id, record);
    path.classList.toggle('selected', selected); path.setAttribute('aria-pressed', String(selected));
    path.setAttribute('fill', landUse ? '#e6ebe7' : mapColor(state.mapMetric, mapValue(record)));
    path.setAttribute('aria-label', `Consultar ${m.name}${record ? ` · ${state.selected}: ${fmt(record.forestHa)} ha; cambio ${signed(record.change.ha)} ha, ${signed(record.change.pct)} %` : ''}`);
  }
  const selectedPath = state.paths.get(state.municipality); if (selectedPath) $('municipal-shapes').append(selectedPath);
  drawLandUseLayer();
  const legend = $('legend'); legend.replaceChildren(); legend.classList.toggle('landuse-legend', Boolean(landUse));
  if (landUse) {
    legend.append(element('strong', '', `Uso de suelo · ${landUse.year}`));
    for (const part of landUse.parts) { const row = element('span'); const swatch = element('i', 'swatch'); swatch.style.background = part.color; row.append(swatch, document.createTextNode(`${part.name} · ${part.territoryPct < .005 ? '<0.01' : fmt(part.territoryPct)} %`)); legend.append(row); }
    const notes = { listo: `Ubicación: mapa anual MapBiomas ${landUse.year} (30 m), recortado al límite INEGI. Porcentajes: estadística municipal MapBiomas.`,
      cargando: 'Cargando el mapa de ubicación de MapBiomas… Mientras tanto, franjas proporcionales al área de cada uso.',
      error: `${landUse.tileMessage} Se muestran franjas proporcionales al área de cada uso; no indican su ubicación.`,
      sin_servidor: 'Franjas proporcionales al área de cada uso; no indican su ubicación. El mapa de ubicación requiere el servidor local.' };
    legend.append(element('small', 'legend-note', notes[landUse.tileStatus] || notes.sin_servidor));
  } else {
  legend.append(element('strong', '', state.mapMetric === 'change' ? 'Cambio frente al año anterior' : 'Superficie forestal municipal'));
  for (const band of MAP_SCALES[state.mapMetric]) {
    const row = element('span'); const swatch = element('i', 'swatch'); swatch.style.background = band.color;
    row.append(swatch, document.createTextNode(band.label)); legend.append(row);
  }
  const neutral = element('span'); neutral.append(element('i', 'swatch neutral'), document.createTextNode(state.mapMetric === 'change' ? 'Sin datos o sin base porcentual' : 'Sin resultado disponible'));
  const selected = element('span'); const selectedSwatch = element('i', 'swatch selected');
  selectedSwatch.style.background = 'transparent';
  selected.append(selectedSwatch, document.createTextNode('Municipio seleccionado')); legend.append(neutral);
  if (!statewide()) legend.append(selected);
  }
  $('selection-label').replaceChildren();
  if (chosen && !landUse) {
    const bounds = state.bounds.get(chosen.id);
    if (bounds) {
      const x = (bounds[0] + bounds[2]) / 2, y = (bounds[1] + bounds[3]) / 2;
      const circle = svgNode('circle', { cx:x, cy:y, r:4, fill:'#fff', stroke:'#294f37', 'stroke-width':2, 'vector-effect':'non-scaling-stroke' });
      $('selection-label').append(circle);
    }
  }
}
function setView(view) { state.view = view; $('municipal-map').setAttribute('viewBox', view.join(' ')); updateScale(); }
function zoom(factor) {
  const [x,y,w,h] = state.view; const newWidth = Math.max(30, Math.min(900, w * factor)); const newHeight = newWidth * h / w;
  const bounds = state.bounds.get(state.municipality);
  const cx = bounds ? (bounds[0]+bounds[2])/2 : x+w/2, cy = bounds ? (bounds[1]+bounds[3])/2 : y+h/2;
  setView([cx-newWidth/2, cy-newHeight/2, newWidth, newHeight]);
}
function updateScale() {
  if (!state.kmPerUnit) return;
  const rect = $('municipal-map').getBoundingClientRect(); const pixelsPerUnit = Math.min(rect.width / state.view[2], rect.height / state.view[3]);
  const targetKm = 70 / pixelsPerUnit * state.kmPerUnit;
  const magnitude = 10 ** Math.floor(Math.log10(targetKm)); const rounded = [1,2,5,10].map(n => n * magnitude).filter(n => n <= targetKm).at(-1) || magnitude;
  $('scale-label').textContent = `≈ ${rounded < 1 ? `${Math.round(rounded*1000)} m` : `${rounded} km`}`;
  $('scale-bar').style.width = `${rounded / state.kmPerUnit * pixelsPerUnit}px`;
}

let matches = [], activeOption = -1;
function closeOptions() { $('municipality-options').hidden = true; $('municipality-input').setAttribute('aria-expanded','false'); $('municipality-input').removeAttribute('aria-activedescendant'); }
function showOptions(all = false) {
  matches = state.municipalities.filter(m => all || normalize(m.name).includes(normalize($('municipality-input').value)));
  activeOption = -1; $('municipality-input').removeAttribute('aria-activedescendant');
  $('municipality-options').replaceChildren(...matches.map((m, i) => { const option = element('button','',m.name); option.type='button'; option.id=`municipality-${m.id}`; option.setAttribute('role','option'); option.setAttribute('aria-selected',String(m.id===state.municipality)); option.tabIndex=-1; option.addEventListener('pointerdown',e=>e.preventDefault()); option.addEventListener('click',()=>chooseMunicipality(m.id)); return option; }));
  if (!matches.length) $('municipality-options').append(element('p','','No se encontraron municipios.'));
  $('municipality-options').hidden = false; $('municipality-input').setAttribute('aria-expanded','true');
}
function chooseMunicipality(id) {
  state.municipality=id; state.lastMunicipality=id; $('consultation-scope').value='municipio'; $('municipality-field').hidden=false;
  $('municipality-input').value=municipality().name; closeOptions(); clearResults();
}
 $('consultation-scope').addEventListener('change', () => {
  closeOptions();
  if ($('consultation-scope').value === 'estado') {
    if (state.municipality && !statewide()) state.lastMunicipality = state.municipality;
    state.municipality = STATE_ID; setView([0, 0, 760, 660]);
  } else { state.municipality = state.lastMunicipality; $('municipality-input').value = municipality().name; }
  $('municipality-field').hidden = statewide(); clearResults(); if (state.mode) consult();
 });
 $('map-metric').addEventListener('change', () => { state.mapMetric = $('map-metric').value; updateMap(); });
$('municipality-input').addEventListener('focus',()=>showOptions(true));
$('municipality-input').addEventListener('input',()=>{ state.municipality=state.municipalities.find(m=>normalize(m.name)===normalize($('municipality-input').value))?.id || ''; clearResults(); showOptions(); });
$('municipality-input').addEventListener('blur',closeOptions);
$('municipality-input').addEventListener('keydown',e=>{
  if(e.key==='Escape'){closeOptions();return;}
  if(['ArrowDown','ArrowUp'].includes(e.key)){
    e.preventDefault(); if($('municipality-options').hidden) showOptions(true);
    activeOption=Math.max(0,Math.min(matches.length-1,activeOption+(e.key==='ArrowDown'?1:-1)));
    [...$('municipality-options').children].forEach((n,i)=>n.classList.toggle('active',i===activeOption));
    const option=$('municipality-options').children[activeOption]; if(option){$('municipality-input').setAttribute('aria-activedescendant',option.id);option.scrollIntoView({block:'nearest'});}
  }else if(e.key==='Enter'&&!$('municipality-options').hidden){e.preventDefault();if(matches[activeOption])chooseMunicipality(matches[activeOption].id);else if(matches.length===1)chooseMunicipality(matches[0].id);else closeOptions();}
});
for(const id of ['from-period','to-period']) $(id).addEventListener('change',()=>clearResults());
$('query-form').addEventListener('submit',e=>{e.preventDefault();closeOptions();consult('historial');});
for(const b of document.querySelectorAll('.mode-options button')) b.addEventListener('click',()=>setMode(b.dataset.mode));
$('refresh-cdse').addEventListener('click',()=>query({update:true}));
$('compare-button').addEventListener('click',()=>consult('comparacion'));
$('exit-compare').addEventListener('click',()=>consult('historial'));
// Capas de la comparación: con incendios o solo el uso de suelo. La elección se recuerda en este navegador.
function setFireLayer(on) {
  $('compare-maps').classList.toggle('hide-fires', !on);
  for (const b of document.querySelectorAll('.compare-layers button')) b.setAttribute('aria-pressed', String((b.dataset.fires === 'on') === on));
  try { localStorage.setItem('maf-incendios', on ? 'on' : 'off'); } catch {}
}
for (const b of document.querySelectorAll('.compare-layers button')) b.addEventListener('click', () => setFireLayer(b.dataset.fires === 'on'));
try { setFireLayer(localStorage.getItem('maf-incendios') !== 'off'); } catch { setFireLayer(true); }
$('zoom-in').addEventListener('click',()=>zoom(.7));$('zoom-out').addEventListener('click',()=>zoom(1/.7));$('reset-map').addEventListener('click',()=>setView([0,0,760,660]));
$('fit-municipality').addEventListener('click',fitMunicipality);
new ResizeObserver(updateScale).observe($('map-stage'));
$('help-button').addEventListener('click',()=>$('help-dialog').showModal());
for(const id of ['close-help','accept-help'])$(id).addEventListener('click',()=>$('help-dialog').close());
// Secciones plegables: un botón en el encabezado muestra u oculta su contenido; la elección se recuerda en este navegador.
function setupCollapsibles() {
  for (const section of document.querySelectorAll('[data-collapsible]')) {
    const header = section.firstElementChild, key = `maf-plegado-${section.id}`;
    const button = element('button', 'collapse-toggle'); button.type = 'button';
    const icon = svgNode('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }); icon.append(svgNode('path', { d: 'm6 9 6 6 6-6' })); button.append(icon);
    const title = () => header.querySelector('h2')?.textContent.trim() || 'sección';
    const apply = collapsed => {
      section.classList.toggle('collapsed', collapsed);
      button.setAttribute('aria-expanded', String(!collapsed));
      button.setAttribute('aria-label', `${collapsed ? 'Mostrar' : 'Ocultar'}: ${title()}`); button.title = collapsed ? 'Mostrar' : 'Ocultar';
    };
    let saved = false; try { saved = localStorage.getItem(key) === '1'; } catch {}
    apply(saved);
    button.addEventListener('click', () => {
      const collapsed = !section.classList.contains('collapsed'); apply(collapsed);
      try { localStorage.setItem(key, collapsed ? '1' : '0'); } catch {}
      // Las gráficas se dibujan al ancho visible: al desplegar el análisis se vuelven a dibujar.
      if (!collapsed && section.id === 'analysis-panel' && state.lastAnalysis) showAnalysis(state.lastAnalysis, { keepSelection: true });
    });
    header.append(button);
  }
}
setupCollapsibles();
async function initialize(){
  $('fatal-error').hidden=true;
  try{
    const [geo,snapshot]=await Promise.all(['./data/municipios.json','./data/piloto.json'].map(async url=>{const response=await fetch(url,{cache:'no-store'});if(!response.ok)throw new Error(`HTTP ${response.status}`);return response.json();}));
    if(geo.features?.length!==125||!Array.isArray(snapshot.records))throw new Error('Datos incompletos');
    state.features=geo.features;state.municipalities=geo.features.map(f=>f.properties).sort((a,b)=>a.name.localeCompare(b.name,'es'));state.snapshot=snapshot;
    if(local){
      state.backend=await api.status();state.snapshot=restrictReferences(state.snapshot,state.backend);
      $('source-cutoff').textContent=`Corte de consulta: ${state.backend.cutoff}. El servidor local consulta CDSE y conserva el historial. La fecha de cada auditoría se muestra en el detalle del periodo.`;
    }
    state.catalog=await fetch('./data/especies.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null);
    createMap();populatePeriods();$('consultation-scope').disabled=false;loading(false);message('Elige el tipo de consulta: un solo año o entre dos fechas.');
  }catch(error){$('fatal-error').querySelector('span').textContent='No fue posible cargar el catálogo y los datos municipales. Revisa la conexión e intenta de nuevo.';$('fatal-error').hidden=false;$('result-context').textContent='Carga pendiente';}
}
$('reload').addEventListener('click',initialize);initialize();
