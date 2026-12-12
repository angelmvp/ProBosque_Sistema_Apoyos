import { normalize, periodLabel, availablePeriods, validateFilters, buildHistory, buildComparison, buildComposition, buildOrigins, buildAnalysis, ANALYSIS_GROUP_COLORS, ANALYSIS_GROUP_ORDER, buildFireSummary, fireRadius, CHANGE_ORIGIN_GROUPS, changeOriginLayers, originLayerName, landUseCategories, speciesGenera, INCIDENT_LABELS, parsePathRings, landUseBands, tilesForBounds, isReference, restrictReferences, STATE, STATE_ID, MAP_SCALES, mapColor } from './domain.js';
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
  state.landUse = null; $('landuse-option').disabled = true; $('species-option').disabled = true;
  if (['landuse', 'species'].includes(state.mapMetric)) { state.mapMetric = 'change'; $('map-metric').value = 'change'; }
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
    state.lastOrigins = origins; renderOrigins(origins); onLoaded?.(origins);
    if (state.comparing) state.compareLegend?.();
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
  const layered = ['landuse', 'species'].includes(state.mapMetric);
  if (statewide() && !layered) { setView([0, 0, 760, 660]); return; }
  const b = state.bounds.get(state.municipality); if (!b) return;
  const whole = statewide(); // el estado ocupa casi todo el mapa: márgenes menores
  const stage = $('map-stage'), ratio = stage.clientHeight / stage.clientWidth;
  if (layered && stage.clientWidth < 600 && ratio > 1) {
    // Pantalla angosta: el municipio ocupa la mitad superior y la leyenda queda debajo.
    const w = Math.max(45, (b[2] - b[0]) * (whole ? 1.1 : 1.5), (b[3] - b[1]) * 1.15 / (.36 * ratio)), h = w * ratio;
    setView([(b[0] + b[2] - w) / 2, (b[1] + b[3]) / 2 - .37 * h, w, h]); return;
  }
  if (layered) {
    // Pantalla ancha: el municipio se desplaza a la derecha para dejar libre la leyenda.
    const w = Math.max(45, (b[2] - b[0]) * (whole ? 1.55 : 2.6), (b[3] - b[1]) * (whole ? 1.1 : 1.9) / Math.max(ratio, .1)), h = Math.max(45, (b[3] - b[1]) * (whole ? 1.1 : 1.9));
    setView([(b[0] + b[2]) / 2 - (whole ? .6 : .62) * w, (b[1] + b[3] - h) / 2, w, h]); return;
  }
  const w = Math.max(45, (b[2] - b[0]) * 1.9), h = Math.max(45, (b[3] - b[1]) * 1.9); setView([(b[0] + b[2] - w) / 2, (b[1] + b[3] - h) / 2, w, h]);
}
function showLandUseMap(result) {
  if (state.comparing) hideComparison();
  if (!result.landUse) { clearLandUseMap(); updateMap(); return; }
  const info = state.landUse = { municipality: result.municipality, name: result.municipality === STATE_ID ? 'el Estado de México' : result.name, year: result.year,
    parts: landUseCategories(result.landUse), categoryTiles: null, tileStatus: local ? 'cargando' : 'sin_servidor', tileMessage: '' };
  $('landuse-option').disabled = false; $('species-option').disabled = false;
  if (state.mapMetric !== 'species') { state.mapMetric = 'landuse'; $('map-metric').value = 'landuse'; }
  updateMap(); fitMunicipality();
  // El mapa de especies (CONAFOR) se pide solo si está elegido; si no, al elegirlo en «Colorear mapa por».
  if (state.mapMetric === 'species') loadSpecies(result.municipality).then(() => { if (state.landUse === info && state.mapMetric === 'species') updateMap(); });
  loadCategoryTiles(info).then(() => { if (state.landUse === info) updateMap(); }, () => {});
}
// Teselas MapBiomas de cada categoría de uso de suelo con superficie en el territorio (cada una se colorea aparte).
function loadCategoryTiles(info, signal) {
  if (!local) return Promise.resolve();
  const cats = info.parts.filter(p => p.ha > 0);
  // Cada categoría por separado y con un reintento: si una falla, las demás se dibujan igual.
  const one = (c, retry = true) => api.landUseTiles(info.municipality, info.year, signal, `cat-${c.key}`).then(d => ({ key: c.key, color: c.color, tiles: d.tiles }),
    error => { if (error.name === 'AbortError' || !retry) throw error; return new Promise(r => setTimeout(r, 2000)).then(() => one(c, false)); });
  return Promise.allSettled(cats.map(c => one(c))).then(results => {
    if (signal?.aborted) throw new DOMException('Solicitud cancelada', 'AbortError');
    const ok = results.filter(r => r.status === 'fulfilled').map(r => r.value);
    const failed = results.filter(r => r.status === 'rejected');
    info.missingCategories = cats.filter(c => !ok.some(o => o.key === c.key)).map(c => c.name);
    info.tileMessage = failed[0]?.reason?.message || '';
    if (!ok.length && cats.length) { info.tileStatus = 'error'; return; }
    info.categoryTiles = ok; info.tileStatus = 'listo';
  });
}
// Resumen del mapa de especies (porcentaje de cada tipo de bosque); se pide una vez por territorio.
function loadSpecies(municipality) {
  if (state.species?.municipality === municipality && state.species.status !== 'error') return state.species.promise;
  const entry = state.species = { municipality, status: local ? 'cargando' : 'sin_servidor', summary: null, message: '' };
  entry.promise = !local ? Promise.resolve(entry) : api.vegetation(municipality).then(summary => { entry.summary = summary; entry.status = 'listo'; return entry; },
    error => { entry.status = 'error'; entry.message = error.message; return entry; });
  return entry.promise;
}
function drawLandUseLayer() {
  const layer = $('land-use-layer'); layer.replaceChildren();
  const info = state.landUse;
  if (!info) return;
  if (state.mapMetric === 'species') { layer.append(...speciesNodes(info.municipality, 'species-clip')); return; }
  if (state.mapMetric !== 'landuse') return;
  layer.append(...landUseNodes(info, 'land-use-clip', () => { info.failedTiles = (info.failedTiles || 0) + 1; }));
}
// Capas ocultas desde la leyenda (categorías de uso de suelo y tipos de bosque «sp:…»).
const HIDDEN = new Set();
const SPECIES_KEYS = ['oyamel', 'pino', 'pino_encino', 'encino', 'tascate', 'mesofilo', 'selva_baja', 'cultivado', 'otra_vegetacion', 'no_forestal'];
// Contornos municipales compartidos: los mapas los reutilizan con <use> en vez de copiar cada trazo
// (en todo el estado eran varios MB de texto repetidos en cada mapa y recorte).
function buildGeoDefs() {
  document.getElementById('geo-defs')?.remove();
  const svg = svgNode('svg', { id: 'geo-defs', width: 0, height: 0, 'aria-hidden': 'true', focusable: 'false', style: 'position:absolute;width:0;height:0;overflow:hidden' });
  const defs = svgNode('defs', {});
  for (const [id, path] of state.paths) defs.append(svgNode('path', { id: `geo-${id}`, d: path.getAttribute('d'), 'vector-effect': 'non-scaling-stroke' }));
  svg.append(defs); document.body.append(svg);
}
const geoUse = (id, attrs = {}) => svgNode('use', { href: `#geo-${id}`, ...attrs });
const territoryIds = municipality => municipality === STATE_ID ? [...state.paths.keys()] : state.paths.has(municipality) ? [municipality] : [];
function territoryClip(id, municipality) { const clip = svgNode('clipPath', { id }); for (const m of territoryIds(municipality)) clip.append(geoUse(m, { 'clip-rule': 'evenodd' })); return clip; }
function territoryOutline(municipality) {
  const g = svgNode('g', { fill: 'none', 'fill-rule': 'evenodd', class: municipality === STATE_ID ? 'land-use-outline-thin' : 'land-use-outline' });
  for (const m of territoryIds(municipality)) g.append(geoUse(m));
  return g;
}
function territoryBox(municipality, pad = 2) {
  const b = state.bounds.get(municipality); if (!b) return null;
  return { x: b[0] - pad, y: b[1] - pad, width: b[2] - b[0] + 2 * pad, height: b[3] - b[1] + 2 * pad };
}
// Imagen de tesela con reintentos. Earth Engine a veces falla la primera vez que se pide una zona
// recién creada y la misma tesela carga segundos después; antes, una sola falla convertía todo el mapa
// en franjas. Ahora cada tesela se reintenta (1, 3 y 6 s) y, si aun así falla, solo esa queda vacía.
const TILE_RETRY_MS = [1000, 3000, 6000];
function tileImage(attrs, onGiveUp) {
  const make = attempt => {
    // El fragmento #rN obliga al navegador a pedirla otra vez sin cambiar la consulta (Earth Engine rechaza parámetros extra).
    const image = svgNode('image', { ...attrs, href: attempt ? `${attrs.href}#r${attempt}` : attrs.href });
    image.addEventListener('error', () => {
      if (attempt >= TILE_RETRY_MS.length) { onGiveUp?.(); return; }
      setTimeout(() => { if (image.isConnected) image.replaceWith(make(attempt + 1)); }, TILE_RETRY_MS[attempt]);
    }, { once: true });
    return image;
  };
  return make(0);
}
// Mientras llega el mapa de MapBiomas: fondo neutro y un aviso, en lugar de franjas que parecen un error.
function loadingNodes(municipality, group, text = 'Cargando mapa de MapBiomas…') {
  const box = territoryBox(municipality, 0); if (!box) return [];
  group.append(svgNode('rect', { ...territoryBox(municipality), fill: '#e8eee6', class: 'map-loading-fill' }));
  const size = Math.max(4, Math.min(28, box.width / 16));
  const label = svgNode('text', { x: box.x + box.width / 2, y: box.y + box.height / 2, 'font-size': size, 'text-anchor': 'middle', 'dominant-baseline': 'middle', class: 'map-loading-label', 'stroke-width': size / 5 });
  label.textContent = text;
  return [label];
}
function territoryPath(municipality) { return municipality === STATE_ID ? [...state.paths.values()].map(p => p.getAttribute('d')).join(' ') : state.paths.get(municipality)?.getAttribute('d'); }
function tintFilter(id, hex) {
  const f = svgNode('filter', { id, 'color-interpolation-filters': 'sRGB' });
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255);
  f.append(svgNode('feColorMatrix', { type: 'matrix', values: `0 0 0 0 ${r} 0 0 0 0 ${g} 0 0 0 0 ${b} 0 0 0 1 0` }));
  return f;
}
// Mapa de especies: tipos de bosque por especie dominante (CONAFOR), en teselas del servidor local recortadas al límite INEGI.
function speciesNodes(municipality, clipId, tileBounds = null) {
  if (!territoryIds(municipality).length) return [];
  const clip = territoryClip(clipId, municipality);
  const group = svgNode('g', { 'clip-path': `url(#${clipId})` });
  const outline = territoryOutline(municipality);
  if (!local) return [clip, group, outline];
  const visible = SPECIES_KEYS.filter(k => !HIDDEN.has(`sp:${k}`));
  if (!visible.length) return [clip, group, outline];
  const keys = visible.length === SPECIES_KEYS.length ? '' : visible.join(',');
  for (const t of tilesForBounds(tileBounds || state.geoBounds.get(municipality))) {
    const [x0, y0] = state.project([t.west, t.north]), [x1, y1] = state.project([t.east, t.south]);
    group.append(tileImage({ href: `/api/vegetacion/tesela?${new URLSearchParams({ z: t.z, x: t.x, y: t.y, ...(keys ? { keys } : {}) })}`, x: x0, y: y0, width: x1 - x0 + .04, height: y1 - y0 + .04, preserveAspectRatio: 'none', class: 'land-use-tile' }));
  }
  return [clip, group, outline];
}
// Fila de leyenda que oculta o muestra su capa en el mapa.
function legendToggle(row, key, onChange) {
  const sync = () => { const off = HIDDEN.has(key); row.classList.toggle('off', off); row.setAttribute('aria-pressed', String(!off)); row.title = off ? 'Mostrar en el mapa' : 'Ocultar del mapa'; };
  row.classList.add('legend-toggle'); row.tabIndex = 0; row.setAttribute('role', 'button'); sync();
  const act = () => { if (HIDDEN.has(key)) HIDDEN.delete(key); else HIDDEN.add(key); sync(); onChange(); };
  row.addEventListener('click', act);
  row.addEventListener('keydown', e => { if (['Enter', ' '].includes(e.key)) { e.preventDefault(); act(); } });
  return row;
}
// Capa de uso de suelo de un municipio (o del estado): teselas MapBiomas recortadas al límite INEGI o, sin ellas, franjas proporcionales.
function landUseNodes(info, clipId, onTileError, tileBounds = null) {
  // Para todo el estado, el recorte es la unión de los 125 municipios y se dibujan sus límites finos.
  if (!territoryIds(info.municipality).length) return [];
  const clip = territoryClip(clipId, info.municipality);
  const group = svgNode('g', { 'clip-path': `url(#${clipId})` });
  const outline = territoryOutline(info.municipality);
  if (info.categoryTiles && info.tileStatus === 'listo') {
    // Ubicación real: teselas MapBiomas de cada categoría, coloreadas con la paleta de categorías y recortadas al límite INEGI.
    const defs = svgNode('defs', {}), tiles = tilesForBounds(tileBounds || state.geoBounds.get(info.municipality));
    for (const cat of info.categoryTiles) {
      if (HIDDEN.has(cat.key)) continue;
      defs.append(tintFilter(`${clipId}-${cat.key}`, cat.color));
      const g = svgNode('g', { filter: `url(#${clipId}-${cat.key})` });
      for (const t of tiles) {
        const [x0, y0] = state.project([t.west, t.north]), [x1, y1] = state.project([t.east, t.south]);
        g.append(tileImage({ href: cat.tiles.replace('{z}', t.z).replace('{x}', t.x).replace('{y}', t.y), x: x0, y: y0, width: x1 - x0 + .04, height: y1 - y0 + .04, preserveAspectRatio: 'none', class: 'land-use-tile' }, onTileError)); // .04: evita costuras entre teselas
      }
      group.append(g);
    }
    return [defs, clip, group, outline];
  }
  if (info.tileStatus === 'cargando') return [clip, group, outline, ...loadingNodes(info.municipality, group)];
  // Sin teselas: franjas proporcionales al área de cada categoría (no indican su ubicación).
  const rings = parsePathRings(territoryPath(info.municipality));
  const xs = rings.flat().map(p => p[0]); const left = Math.min(...xs), width = Math.max(...xs) - left;
  for (const band of landUseBands(rings, info.parts.filter(p => !HIDDEN.has(p.key)))) group.append(svgNode('rect', { x: left, y: band.y0, width, height: Math.max(0, band.y1 - band.y0), fill: band.color }));
  return [clip, group, outline];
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
  for (const key of ['from', 'to', 'change', 'species']) {
    const map = state.compareMaps?.[key]; if (!map) continue;
    map.svg.setAttribute('viewBox', state.compareView.join(' '));
    for (const c of map.svg.querySelectorAll('.fire-marker')) { c.setAttribute('r', fireRadius(Number(c.dataset.area)) * unit); c.setAttribute('stroke-width', unit * 1.3); }
  }
  // Al terminar de mover, se piden teselas más detalladas para la zona visible.
  clearTimeout(state.compareTilesTimer);
  state.compareTilesTimer = setTimeout(() => { for (const map of visibleCompareMaps()) if (map.info?.tileStatus === 'listo') map.draw(); }, 350);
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
// Lienzo de un mapa de comparación: municipios de contexto (con <use>), capa del mapa e incendios.
// Un solo listener por mapa en lugar de dos por municipio.
function compareCanvas(label, selectedFill = null, selected = null) {
  const svg = svgNode('svg', { viewBox: state.compareView.join(' '), role: 'group', 'aria-label': label });
  const context = svgNode('g', {}), overlay = svgNode('g', {}), fires = svgNode('g', { class: 'fire-layer' });
  for (const m of state.municipalities) {
    if (!state.paths.has(m.id)) continue;
    const use = geoUse(m.id, { class: 'municipality-shape compare-context', 'fill-rule': 'evenodd', fill: m.id === selected && selectedFill ? selectedFill : '#e6ebe7', role: 'button', tabindex: '0', 'aria-label': `${m.name}. Comparar este municipio.`, 'data-id': m.id });
    const title = svgNode('title', {}); title.textContent = `${m.name} · pulsa para comparar este municipio`; use.append(title);
    context.append(use);
  }
  const choose = target => { const id = target?.closest?.('[data-id]')?.dataset.id; if (id) { chooseMunicipality(id); consult('comparacion'); } };
  context.addEventListener('click', e => choose(e.target));
  context.addEventListener('keydown', e => { if (['Enter', ' '].includes(e.key)) { e.preventDefault(); choose(e.target); } });
  svg.append(context, overlay, fires);
  enableComparePanZoom(svg);
  return { svg, overlay, fires };
}
// Qué mapas se ven en cada vista: solo esos piden teselas y se redibujan al mover el mapa.
const COMPARE_VIEW_MAPS = { fechas: ['from', 'to'], cambios: ['change'], especies: ['species'] };
const visibleCompareMaps = () => (COMPARE_VIEW_MAPS[state.compareKind] || []).map(key => state.compareMaps?.[key]).filter(Boolean);
function activateCompareMaps() {
  for (const map of visibleCompareMaps()) { if (!map.loaded) { map.loaded = true; map.load?.(); } map.draw(); }
}
// HU-MAF-02 · Dos mapas (Desde y Hasta) con el uso de suelo de cada año; en «Hasta», los incendios de CONAFOR del periodo.
function renderComparisonMaps(result) {
  const token = state.compareMapsRequest = (state.compareMapsRequest || 0) + 1;
  state.compareMapsController?.abort(); state.compareMapsController = new AbortController();
  const signal = state.compareMapsController.signal;
  const view = comparisonView();
  state.compareHome = view; state.compareView = view;
  const params = { municipality: result.municipality, from: result.from, to: result.to };
  const landUses = {}, maps = {};
  let noteTimer; // la nota se actualiza una vez aunque fallen varias teselas seguidas
  const noteLater = () => { clearTimeout(noteTimer); noteTimer = setTimeout(() => { if (token === state.compareMapsRequest) renderComparisonLegend(result, landUses, maps); }, 400); };
  const name = result.municipality === STATE_ID ? 'el Estado de México' : result.name;
  for (const [key, slot, period, total] of [['from', 'compare-map-from', result.from, result.initial], ['to', 'compare-map-to', result.to, result.final]]) {
    const landUse = buildComposition({ municipality: result.municipality, year: period }, state.municipalities, state.snapshot, state.catalog).landUse;
    landUses[key] = landUse;
    const info = landUse && { municipality: result.municipality, year: period, parts: landUseCategories(landUse), categoryTiles: null, tileStatus: local ? 'cargando' : 'sin_servidor' };
    const { svg, overlay, fires } = compareCanvas(`Uso de suelo de ${name} en ${period}`, landUse ? null : '#cbd5e1', result.municipality);
    const draw = () => { if (info && token === state.compareMapsRequest) overlay.replaceChildren(...landUseNodes(info, `compare-clip-${key}`, () => { info.failedTiles = (info.failedTiles || 0) + 1; noteLater(); }, compareTileBounds(result.municipality))); };
    // Las teselas se piden solo cuando esta vista se muestra (activateCompareMaps).
    const load = () => { if (info && local) loadCategoryTiles(info, signal).then(() => { if (token === state.compareMapsRequest) { draw(); renderComparisonLegend(result, landUses, maps); } }, () => {}); };
    maps[key] = { info, draw, load, fires, period, svg };
    const record = total || getTerritoryRecord(period);
    const caption = element('figcaption');
    caption.append(element('strong', '', period), element('span', 'secondary', `${result.name}: ${record && isReference(record) && record.forestHa != null ? `${fmt(record.forestHa)} ha forestales` : 'sin resultado disponible'}`));
    $(slot).replaceChildren(caption, svg, compareControls());
  }
  maps.change = renderChangeMap(result, token, signal, () => renderComparisonLegend(result, landUses, maps));
  maps.species = renderSpeciesCompareMap(result, token, () => renderComparisonLegend(result, landUses, maps));
  // Incendios: se consultan siempre; se destacan cuando hubo un cambio grande de la masa forestal.
  const sudden = buildAnalysis({ ...params, frequency: 'anual' }, state.municipalities, state.snapshot, state.catalog).markers.filter(m => m.kind === 'cambio_repentino').map(m => m.period);
  state.compareMaps = maps; state.compareLegend = () => renderComparisonLegend(result, landUses, maps);
  maps.summary = buildFireSummary(result, sudden, null); maps.fireStatus = local ? 'cargando' : 'sin_servidor';
  activateCompareMaps();
  renderComparisonLegend(result, landUses, maps);
  if (!local) return;
  api.fires(params, signal).then(payload => {
    if (token !== state.compareMapsRequest) return;
    maps.summary = buildFireSummary(result, sudden, payload); maps.fireStatus = 'listo';
    for (const key of ['to', 'change', 'species']) if (maps[key]) drawFires(maps[key].fires, maps.summary, state.compareView[2] / 420); renderComparisonLegend(result, landUses, maps);
  }).catch(error => {
    if (error.name === 'AbortError' || token !== state.compareMapsRequest) return;
    maps.fireStatus = 'error'; maps.fireMessage = error.message; renderComparisonLegend(result, landUses, maps);
  });
}
// Mapa de cambios de masa forestal entre las dos fechas. Se combinan los mapas de bosque MapBiomas de cada año
// (solo clases forestales): bosque en ambos años = sin cambio; solo en el inicial = pérdida; solo en el final = ganancia.
const CHANGE_COLORS = { loss: '#f0602b', gain: '#0b6e3c', stable: '#cfe0cf', none: '#f4f1ea' }; // validados (CVD)
function changeLayerNodes(info, id) {
  const box = territoryBox(info.municipality); if (!box || !territoryIds(info.municipality).length) return [];
  const clip = territoryClip(`${id}-clip`, info.municipality);
  const group = svgNode('g', { 'clip-path': `url(#${id}-clip)` });
  const outline = territoryOutline(info.municipality);
  group.append(svgNode('rect', { ...box, fill: CHANGE_COLORS.none }));
  if (info.tileStatus === 'cargando') return [clip, group, outline, ...loadingNodes(info.municipality, group, 'Cargando mapas de bosque…')];
  if (info.tileStatus !== 'listo') {
    // Sin el mapa de MapBiomas: el color indica solo el cambio neto del territorio.
    if (info.netHa) group.append(svgNode('rect', { ...box, fill: info.netHa < 0 ? CHANGE_COLORS.loss : CHANGE_COLORS.gain, 'fill-opacity': Math.min(.85, .25 + Math.abs(info.netPct || 0) / 10) }));
    return [clip, group, outline];
  }
  const tileList = tilesForBounds(compareTileBounds(info.municipality)), seam = state.compareView[2] / 420; // ≈ 1 px de traslape: sin costuras entre teselas
  info.tileList = tileList; // para saber qué hay bajo el cursor
  const images = template => tileList.map(t => {
    const [x0, y0] = state.project([t.west, t.north]), [x1, y1] = state.project([t.east, t.south]);
    return tileImage({ href: template.replace('{z}', t.z).replace('{x}', t.x).replace('{y}', t.y), x: x0, y: y0, width: x1 - x0 + seam, height: y1 - y0 + seam, preserveAspectRatio: 'none' }, () => info.onError?.());
  });
  const tint = (name, hex, grow = 0) => {
    const f = svgNode('filter', { id: `${id}-${name}`, 'color-interpolation-filters': 'sRGB', filterUnits: 'userSpaceOnUse', ...box });
    const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255);
    if (grow) f.append(svgNode('feMorphology', { operator: 'dilate', radius: grow })); // resalta parches pequeños (≈ 1 px en pantalla)
    f.append(svgNode('feColorMatrix', { type: 'matrix', values: `0 0 0 0 ${r} 0 0 0 0 ${g} 0 0 0 0 ${b} 0 0 0 1 0` }));
    return f;
  };
  const mask = (name, template, keep) => {
    const m = svgNode('mask', { id: `${id}-${name}`, maskUnits: 'userSpaceOnUse', ...box });
    if (!keep) m.append(svgNode('rect', { ...box, fill: '#fff' }));
    const g = svgNode('g', { filter: `url(#${id}-${keep ? 'white' : 'black'})` }); g.append(...images(template)); m.append(g);
    return m;
  };
  const grow = state.compareView[2] / 420 * .6;
  const defs = svgNode('defs', {});
  defs.append(tint('white', '#ffffff'), tint('black', '#000000'), tint('stable', CHANGE_COLORS.stable), mask('in-from', info.tilesFrom, true));
  const layer = (color, template, maskName) => { const outer = svgNode('g', { filter: `url(#${id}-${color})` }); const inner = svgNode('g', { mask: `url(#${id}-${maskName})` }); inner.append(...images(template)); outer.append(inner); return outer; };
  group.append(layer('stable', info.tilesTo, 'in-from'));
  const groups = (info.groups || []).filter(g => g.tiles);
  if (groups.length) {
    // Pérdida por origen: bosque del año inicial que en el año final es de la clase del grupo (cultivo, pastizal, urbano…).
    // Ganancia por origen: bosque del año final que en el año inicial era de la clase del grupo.
    groups.forEach((g, i) => {
      if (HIDDEN.has(`chg:${g.id}`)) return;
      defs.append(tint(`o${i}`, g.color, grow), mask(`m${i}`, g.tiles, true));
      group.append(layer(`o${i}`, g.kind === 'perdida' ? info.tilesFrom : info.tilesTo, `m${i}`));
    });
  } else {
    // Sin origen disponible: pérdida y ganancia en un solo color cada una.
    defs.append(tint('loss', CHANGE_COLORS.loss, grow), tint('gain', CHANGE_COLORS.gain, grow), mask('not-from', info.tilesFrom, false), mask('not-to', info.tilesTo, false));
    group.append(layer('loss', info.tilesFrom, 'not-to'), layer('gain', info.tilesTo, 'not-from'));
  }
  return [defs, clip, group, outline];
}
// Qué hay bajo el cursor en el mapa de cambios: se leen los píxeles de las mismas teselas (Earth Engine permite leerlos).
const tilePixels = new Map();
function tileAlpha(url) {
  if (!tilePixels.has(url)) tilePixels.set(url, new Promise(resolve => {
    const img = new Image(); img.crossOrigin = 'anonymous';
    img.onload = () => { try { const c = document.createElement('canvas'); c.width = c.height = 256; const ctx = c.getContext('2d', { willReadFrequently: true }); ctx.drawImage(img, 0, 0, 256, 256); resolve(ctx.getImageData(0, 0, 256, 256).data); } catch { resolve(null); } };
    img.onerror = () => { tilePixels.delete(url); resolve(null); };
    img.src = url;
  }));
  if (tilePixels.size > 600) tilePixels.delete(tilePixels.keys().next().value);
  return tilePixels.get(url);
}
async function changeAt(info, lon, lat) {
  const t = info.tileList?.find(t => lon >= t.west && lon < t.east && lat <= t.north && lat > t.south); if (!t) return null;
  // Misma colocación que en el mapa: la tesela se estira de forma lineal entre sus bordes.
  const i = Math.min(255, Math.floor((lon - t.west) / (t.east - t.west) * 256)), j = Math.min(255, Math.floor((t.north - lat) / (t.north - t.south) * 256));
  const url = template => template.replace('{z}', t.z).replace('{x}', t.x).replace('{y}', t.y);
  const [from, to] = await Promise.all([tileAlpha(url(info.tilesFrom)), tileAlpha(url(info.tilesTo))]);
  if (!from || !to) return null;
  const at = (data, di = 0, dj = 0) => { const x = i + di, y = j + dj; return x >= 0 && y >= 0 && x < 256 && y < 256 && data[(y * 256 + x) * 4 + 3] > 128; };
  // Los parches pequeños se dibujan algo más grandes: se busca el cambio más cercano (2 píxeles alrededor).
  const near = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1], [2, 0], [-2, 0], [0, 2], [0, -2]];
  for (const [di, dj] of near) {
    const f = at(from, di, dj), g = at(to, di, dj);
    if (f === g) continue;
    const kind = f ? 'perdida' : 'ganancia';
    for (const group of (info.groups || []).filter(gr => gr.kind === kind && gr.tiles && !HIDDEN.has(`chg:${gr.id}`))) {
      const data = await tileAlpha(url(group.tiles));
      if (data && at(data, di, dj)) return { kind, group };
    }
    return { kind, group: null };
  }
  return at(from) && at(to) ? { kind: 'estable' } : { kind: 'sin_bosque' };
}
function enableChangeTooltip(svg, info, result) {
  const figure = $('compare-map-change'); let tip = figure.querySelector('.change-tip');
  if (!tip) { tip = element('div', 'change-tip'); tip.hidden = true; tip.setAttribute('role', 'status'); }
  let request = 0, frame = 0;
  const show = async e => {
    if (info.tileStatus !== 'listo' || !state.unproject) return;
    const id = ++request, r = svg.getBoundingClientRect(), [x, y, w, h] = state.compareView;
    const [lon, lat] = state.unproject([x + (e.clientX - r.left) / r.width * w, y + (e.clientY - r.top) / r.height * h]);
    const found = await changeAt(info, lon, lat);
    if (id !== request) return;
    if (!found || found.kind === 'sin_bosque') { tip.hidden = true; return; }
    const g = found.group, period = `${result.from} → ${result.to}`;
    tip.replaceChildren(
      element('strong', '', found.kind === 'estable' ? 'Bosque sin cambio' : `${found.kind === 'perdida' ? 'Pérdida' : 'Ganancia'} de bosque${g ? ` · ${g.label}` : ''}`),
      element('span', '', found.kind === 'estable' ? `Bosque en ${result.from} y en ${result.to}.`
        : g ? `${found.kind === 'perdida' ? '−' : '+'}${fmt(g.ha)} ha por este origen en ${period}${g.pct != null ? ` (${fmt(g.pct)} % de la ${found.kind === 'perdida' ? 'pérdida' : 'ganancia'})` : ''}.`
        : `${found.kind === 'perdida' ? 'El bosque desapareció' : 'Apareció bosque'} entre ${period}; origen no determinado.`));
    if (g) { const sw = element('i', 'change-swatch'); sw.style.background = g.color; tip.firstChild.prepend(sw); }
    const fr = figure.getBoundingClientRect();
    tip.style.left = `${Math.min(e.clientX - fr.left + 14, fr.width - 260)}px`; tip.style.top = `${e.clientY - fr.top + 14}px`; tip.hidden = false;
  };
  svg.addEventListener('pointermove', e => { if (e.pointerType === 'touch' || e.buttons) return; cancelAnimationFrame(frame); frame = requestAnimationFrame(() => show(e)); });
  svg.addEventListener('click', e => { if (e.pointerType === 'touch' || e.detail) show(e); });
  svg.addEventListener('pointerleave', () => { request++; tip.hidden = true; });
  return tip;
}
function renderChangeMap(result, token, signal, onUpdate) {
  const total = result.rows?.find(r => r.total);
  const info = { municipality: result.municipality, tilesFrom: null, tilesTo: null, groups: [], tileStatus: local ? 'cargando' : 'sin_servidor', netHa: total?.ha ?? null, netPct: total?.pct ?? null };
  const name = result.municipality === STATE_ID ? 'el Estado de México' : result.name;
  const { svg, overlay, fires } = compareCanvas(`Cambios de masa forestal en ${name} entre ${result.from} y ${result.to}`);
  const draw = () => { if (token === state.compareMapsRequest) overlay.replaceChildren(...changeLayerNodes(info, 'change-map')); };
  info.onError = () => { info.failedTiles = (info.failedTiles || 0) + 1; onUpdate(); }; // solo esa tesela queda vacía
  const caption = element('figcaption');
  caption.append(element('strong', '', `${result.from} → ${result.to}`), element('span', 'secondary', `${result.name}: ${total ? `cambio neto ${signed(total.ha)} ha (${signed(total.pct)} %)` : 'sin resultado disponible'}`));
  const tip = enableChangeTooltip(svg, info, result);
  $('compare-map-change').replaceChildren(caption, svg, compareControls(), tip);
  const load = () => {
    if (!local) return;
    const range = { municipality: result.municipality, from: result.from, to: result.to };
    // Mapas de bosque de ambos años y, en paralelo, el origen probable (transiciones) para dividir la pérdida y la ganancia.
    const forest = Promise.all([result.from, result.to].map(year => api.landUseTiles(result.municipality, year, signal, 'bosque')));
    const origins = api.origins(range, signal).then(payload => changeOriginLayers(buildOrigins(range, state.municipalities, state.snapshot, payload))).catch(error => { if (error.name === 'AbortError') throw error; return []; });
    forest.then(async ([a, b]) => {
      if (token !== state.compareMapsRequest) return;
      info.tilesFrom = a.tiles; info.tilesTo = b.tiles; info.tileStatus = 'listo'; draw(); onUpdate();
      const groups = await origins;
      // Cada grupo usa la clase del otro año: pérdida → año final; ganancia → año inicial.
      const loaded = await Promise.all(groups.map(g => api.landUseTiles(result.municipality, g.kind === 'perdida' ? result.to : result.from, signal, originLayerName(g))
        .then(d => ({ ...g, tiles: d.tiles }), error => { if (error.name === 'AbortError') throw error; return { ...g, tiles: null }; })));
      if (token !== state.compareMapsRequest) return;
      info.groups = loaded; info.originsReady = true; draw(); onUpdate();
    }).catch(error => { if (error.name === 'AbortError' || token !== state.compareMapsRequest) return; info.tileStatus = 'error'; info.tileMessage = error.message; draw(); onUpdate(); });
  };
  return { info, draw, load, fires, svg, period: result.to };
}
// Mapa de especies en la comparación: no depende del año (inventario 2011–2014); se puede mover y acercar igual que los demás.
function renderSpeciesCompareMap(result, token, onUpdate) {
  const name = result.municipality === STATE_ID ? 'el Estado de México' : result.name;
  const { svg, overlay, fires } = compareCanvas(`Especies (tipos de bosque) en ${name}`);
  const info = { tileStatus: local ? 'listo' : 'sin_servidor' };
  const draw = () => { if (token === state.compareMapsRequest) overlay.replaceChildren(...speciesNodes(result.municipality, 'compare-species-clip', compareTileBounds(result.municipality))); };
  const caption = element('figcaption');
  caption.append(element('strong', '', 'Especies'), element('span', 'secondary', `${result.name}: tipo de bosque por especie dominante (2011–2014)`));
  $('compare-map-species').replaceChildren(caption, svg, compareControls());
  // El resumen de especies (y las teselas de CONAFOR) se pide solo al abrir esta vista.
  const load = () => loadSpecies(result.municipality).then(() => { if (token === state.compareMapsRequest) onUpdate(); });
  return { info, draw, load, fires, svg };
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
  // Vista «Uso de suelo por fecha»: categorías (forestal, agrícola, ganadero, urbano…) con su % en cada fecha.
  const only = (node, view) => { node.classList.add(`only-${view}`); return node; };
  const redraw = () => { for (const map of visibleCompareMaps()) map.draw(); renderComparisonLegend(result, landUses, maps); };
  const from = landUseCategories(landUses.from), to = landUseCategories(landUses.to);
  if (from.length || to.length) {
    legend.append(only(element('strong', '', `Uso de suelo · % del territorio ${result.from} → ${result.to}`), 'fechas'));
    for (const cat of (to.length ? to : from)) {
      const a = from.find(c => c.key === cat.key)?.territoryPct || 0, b = to.find(c => c.key === cat.key)?.territoryPct || 0;
      if (!(a > 0 || b > 0)) continue;
      const row = element('span'); const swatch = element('i', 'swatch'); swatch.style.background = cat.color;
      const text = element('p', 'legend-text', `${cat.name} · ${fmt(a)} → ${fmt(b)} % `);
      if (Math.abs(b - a) >= .01) text.append(element('b', 'diff', `(${signed(b - a)})`));
      row.append(swatch, text); row.title = cat.classes.join(', ');
      legend.append(only(legendToggle(row, cat.key, redraw), 'fechas'));
    }
  } else legend.append(only(element('strong', '', 'Uso de suelo no disponible para estos años.'), 'fechas'));
  // Vista «Especies»: tipos de bosque por especie dominante.
  const speciesBox = element('div', 'species-legend only-especies');
  renderSpeciesLegend(speciesBox, result.municipality, redraw); legend.append(speciesBox);
  // Vista «Cambios de masa forestal»: ganancia, pérdida y bosque sin cambio, con hectáreas de las transiciones MapBiomas.
  const origins = state.lastOrigins && state.lastOrigins.municipality === result.municipality && state.lastOrigins.from === String(result.from) && state.lastOrigins.to === String(result.to) ? state.lastOrigins : null;
  legend.append(only(element('strong', '', `Cambios de masa forestal · ${result.from} → ${result.to}`), 'cambios'));
  const total = result.rows?.find(r => r.total);
  const changeInfo = maps.change?.info;
  const groups = (changeInfo?.groups || []).filter(g => g.tiles);
  const swatchRow = (color, label, value, key) => {
    const row = element('span'); const swatch = element('i', 'change-swatch'); swatch.style.background = color;
    const text = element('p', 'legend-text', label); if (value) text.append(element('b', 'diff', ` · ${value}`));
    row.append(swatch, text);
    return only(key ? legendToggle(row, key, () => { maps.change?.draw(); renderComparisonLegend(result, landUses, maps); }) : row, 'cambios');
  };
  if (groups.length) {
    // Un color por origen probable; al pasar el cursor por el mapa se ve el origen de cada zona.
    for (const kind of ['perdida', 'ganancia']) {
      const list = groups.filter(g => g.kind === kind); if (!list.length) continue;
      const sum = list.reduce((n, g) => n + g.ha, 0);
      legend.append(only(element('p', 'legend-group', `${kind === 'perdida' ? 'Pérdida' : 'Ganancia'} de bosque · ${fmt(sum)} ha`), 'cambios'));
      for (const g of list) legend.append(swatchRow(g.color, g.label, `${kind === 'perdida' ? '−' : '+'}${fmt(g.ha)} ha${g.pct != null ? ` (${fmt(g.pct)} %)` : ''}`, `chg:${g.id}`));
    }
  } else {
    for (const [color, label, value] of [[CHANGE_COLORS.loss, 'Pérdida de bosque', origins ? `${fmt(origins.totals.loss)} ha` : ''], [CHANGE_COLORS.gain, 'Ganancia de bosque', origins ? `${fmt(origins.totals.gain)} ha` : '']]) legend.append(swatchRow(color, label, value));
  }
  legend.append(swatchRow(CHANGE_COLORS.stable, 'Bosque sin cambio', ''), swatchRow(CHANGE_COLORS.none, 'Sin bosque en ambas fechas', ''));
  if (total) legend.append(only(element('p', 'legend-text change-net', `Cambio neto: ${signed(total.ha)} ha (${signed(total.pct)} %)${groups.length || origins ? '' : ' · las hectáreas de pérdida y ganancia aparecen al cargar el origen de los cambios'}`), 'cambios'));
  if (note?.fires.length) {
    const row = element('span', 'fire-key'); const dot = element('i', `fire-swatch${note.large ? ' strong' : ''}`);
    // En el mapa de cambios el incendio es un anillo oscuro, para no confundirlo con la pérdida (naranja).
    row.append(dot, element('i', 'fire-swatch ring'), document.createTextNode(`Incendio forestal CONAFOR ${Number(result.from) + 1}–${result.to} (tamaño según hectáreas; en el mapa final)`)); legend.append(row);
  }
  const tiles = [maps.from?.info, maps.to?.info].filter(Boolean);
  const located = tiles.length && tiles.every(i => i.tileStatus === 'listo');
  const pending = tiles.some(i => i.tileStatus === 'cargando');
  const gaps = tiles.filter(i => i.tileStatus === 'listo' && i.missingCategories?.length).map(i => `${i.year}: ${i.missingCategories.join(', ')}`);
  const holes = tiles.some(i => i.failedTiles) ? ' Algunas zonas del mapa no cargaron; mueve o acerca el mapa para reintentarlas.' : '';
  const notes = [located ? `Ubicación de cada uso: mapa anual MapBiomas (30 m) recortado al límite INEGI; clases agrupadas en categorías. Pulsa una categoría para ocultarla o mostrarla.${gaps.length ? ` No se pudo cargar (${gaps.join('; ')}); vuelve a comparar para reintentar.` : ''}${holes}` : pending ? 'Cargando el mapa de MapBiomas…' : local ? `${tiles.find(i => i.tileMessage)?.tileMessage || 'No se pudo cargar el mapa de MapBiomas.'} Se muestran franjas proporcionales al área de cada uso (no indican su ubicación).` : 'Sin servidor local: franjas proporcionales al área de cada uso (no indican su ubicación).'];
  const change = maps.change?.info;
  const changeNote = !change ? '' : change.tileStatus === 'listo' ? `Mapa de cambios: bosque (clases forestales MapBiomas, 30 m) de ${result.from} contra ${result.to}; ${change.groups?.some(g => g.tiles) ? 'cada color es un origen probable (misma regla que «Origen de los cambios»: la clase que ocupa el bosque perdido o la que había donde apareció bosque). Pasa el cursor por el mapa para ver el tipo de cambio y sus hectáreas; pulsa un origen para ocultarlo. ' : change.originsReady ? 'no se pudo dividir por origen; pérdida y ganancia en un solo color. ' : 'cargando el origen de cada cambio… '}Los parches pequeños se resaltan para que se vean; acerca el mapa para ver el detalle.${change.failedTiles ? ' Algunas zonas no cargaron; mueve o acerca el mapa para reintentarlas.' : ''}`
    : change.tileStatus === 'cargando' ? 'Cargando los mapas de bosque de MapBiomas…' : `${local ? (change.tileMessage || 'No se pudieron cargar los mapas de bosque de MapBiomas').replace(/\.$/, '') : 'Sin servidor local'}: el color del municipio indica solo el cambio neto (${total ? `${signed(total.pct)} %` : 'sin dato'}), no dónde ocurrió.`;
  const fireNote = (maps.fireStatus === 'cargando' ? 'Consultando incendios de CONAFOR…' : maps.fireStatus === 'error' ? `Incendios no disponibles: ${maps.fireMessage}` : maps.fireStatus === 'sin_servidor' ? 'Los incendios requieren el servidor local.' : 'Incendios: CONAFOR, polígonos de incendios forestales (punto central de cada polígono).');
  const small = element('small', 'legend-note');
  small.append(element('span', 'only-fechas', notes.join(' ')), element('span', 'only-cambios', changeNote), element('span', 'fire-only', ` ${fireNote}`)); legend.append(small);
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
  $('municipal-shapes').replaceChildren(...paths); buildGeoDefs(); updateMap(); updateScale();
}
function mapValue(record) {
  return state.mapMetric === 'change' ? record?.change?.pct : isReference(record) && record.forestHa != null && record.referenceAreaHa > 0 ? record.forestHa / record.referenceAreaHa * 100 : null;
}
function renderSpeciesLegend(legend, municipality, onChange) {
  const entry = state.species?.municipality === municipality ? state.species : null;
  legend.append(element('strong', '', 'Especies · tipo de bosque por especie dominante'));
  const classes = entry?.summary?.classes || SPECIES_KEYS.map(key => ({ key, name: key, pct: null }));
  for (const c of classes) {
    if (entry?.summary && !(c.pct > 0)) continue;
    const row = element('span'); const swatch = element('i', 'swatch'); swatch.style.background = c.color || '#cbd5e1';
    const text = element('p', 'legend-text', `${c.name}${c.pct != null ? ` · ${c.pct < .01 ? '<0.01' : fmt(c.pct)} %` : ''}`);
    if (c.species) text.append(element('em', 'species-genus', ` ${c.species}`));
    row.append(swatch, text); legend.append(legendToggle(row, `sp:${c.key}`, onChange));
  }
  const genera = speciesGenera(state.catalog, municipality);
  const notes = { listo: `CONAFOR, Vectorial de Recursos Forestales 1:50 000 (RapidEye 2011–2012 e Inventario Estatal Forestal 2013–2014). Porcentaje del territorio dentro del límite INEGI.`,
    cargando: 'Cargando el mapa de especies de CONAFOR… La primera vez puede tardar hasta un minuto; después queda guardado.',
    error: `${entry?.message || 'No se pudo cargar el mapa de especies.'}`, sin_servidor: 'El mapa de especies requiere el servidor local (iniciar-web.ps1).' };
  const note = element('small', 'legend-note', notes[entry?.status] || notes.cargando);
  if (genera.length) note.append(document.createTextNode(` Árboles medidos por el INFyS 2015–2020: ${genera.map(g => `${g.name} ${fmt(g.pct)} %`).join(', ')}.`));
  note.append(document.createTextNode(' Pulsa un tipo para ocultarlo o mostrarlo.'));
  legend.append(note);
}
function updateMap() {
  const chosen = municipality();
  $('map-tooltip').hidden = true;
  $('map-title').textContent = chosen?.name || 'Estado de México';
  const landUse = state.mapMetric === 'landuse' && state.landUse, speciesMap = state.mapMetric === 'species' && state.landUse;
  $('map-kicker').textContent = speciesMap ? 'ESPECIES · TIPOS DE BOSQUE · CONAFOR' : landUse ? 'USO DE SUELO · MAPBIOMAS' : state.mapMetric === 'change' ? 'CAMBIO ANUAL · MAPBIOMAS' : 'SUPERFICIE FORESTAL · MAPBIOMAS';
  $('map-subtitle').textContent = speciesMap ? `Especie dominante del bosque en ${speciesMap.name} · inventario 2011–2014` : landUse ? (landUse.tileStatus === 'listo' ? `${landUse.year} · ubicación de cada uso en ${landUse.name}` : `${landUse.year} · proporción de cada uso en ${landUse.name}`) : state.selected ? state.mapMetric === 'change' ? `${state.selected} respecto a ${Number(state.selected) - 1} · por municipio` : `${state.selected} · porcentaje de la superficie municipal` : 'Selecciona el territorio y consulta un periodo';
  $('fit-municipality').textContent = statewide() ? 'Ver todo el estado' : 'Ver municipio';
  $('fit-municipality').title = statewide() ? 'Restablecer vista del estado' : 'Acercar al municipio seleccionado';
  state.mapRows.clear();
  for (const m of state.municipalities) {
    const path = state.paths.get(m.id); if (!path) continue;
    const selected = m.id === state.municipality;
    const record = state.selected ? buildHistory('real', { municipality: m.id, frequency: 'anual', from: state.selected, to: state.selected }, state.municipalities, state.snapshot)[0] : null;
    state.mapRows.set(m.id, record);
    path.classList.toggle('selected', selected); path.setAttribute('aria-pressed', String(selected));
    path.setAttribute('fill', landUse || speciesMap ? '#e6ebe7' : mapColor(state.mapMetric, mapValue(record)));
    path.setAttribute('aria-label', `Consultar ${m.name}${record ? ` · ${state.selected}: ${fmt(record.forestHa)} ha; cambio ${signed(record.change.ha)} ha, ${signed(record.change.pct)} %` : ''}`);
  }
  const selectedPath = state.paths.get(state.municipality); if (selectedPath) $('municipal-shapes').append(selectedPath);
  drawLandUseLayer();
  const legend = $('legend'); legend.replaceChildren(); legend.classList.toggle('landuse-legend', Boolean(landUse || speciesMap));
  if (speciesMap) renderSpeciesLegend(legend, speciesMap.municipality, () => updateMap());
  else if (landUse) {
    legend.append(element('strong', '', `Uso de suelo · ${landUse.year}`));
    for (const part of landUse.parts.filter(p => p.ha > 0)) { const row = element('span'); const swatch = element('i', 'swatch'); swatch.style.background = part.color; row.append(swatch, document.createTextNode(`${part.name} · ${part.territoryPct < .005 ? '<0.01' : fmt(part.territoryPct)} %`)); row.title = part.classes.join(', '); legend.append(legendToggle(row, part.key, () => updateMap())); }
    const notes = { listo: `Ubicación: mapa anual MapBiomas ${landUse.year} (30 m), recortado al límite INEGI; clases MapBiomas agrupadas en categorías. Porcentajes: estadística municipal MapBiomas. Pulsa una categoría para ocultarla o mostrarla.`,
      cargando: 'Cargando el mapa de ubicación de MapBiomas… Mientras tanto, franjas proporcionales al área de cada uso.',
      error: `${landUse.tileMessage} Se muestran franjas proporcionales al área de cada uso; no indican su ubicación.`,
      sin_servidor: 'Franjas proporcionales al área de cada uso; no indican su ubicación. El mapa de ubicación requiere el servidor local.' };
    const missing = (landUse.failedTiles ? ' Algunas zonas no cargaron; vuelve a consultar para reintentarlas.' : '') + (landUse.tileStatus === 'listo' && landUse.missingCategories?.length ? ` No se pudo cargar: ${landUse.missingCategories.join(', ')} (${landUse.tileMessage}). Vuelve a consultar para reintentar.` : '');
    legend.append(element('small', 'legend-note', (notes[landUse.tileStatus] || notes.sin_servidor) + missing));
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
  if (chosen && !landUse && !speciesMap) {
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
 $('map-metric').addEventListener('change', () => { state.mapMetric = $('map-metric').value; updateMap(); if (state.mapMetric === 'species' && state.landUse) loadSpecies(state.landUse.municipality).then(() => { if (state.mapMetric === 'species') updateMap(); }); });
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
// Tipo de mapa de comparación: uso de suelo de cada fecha o un solo mapa con los cambios de masa forestal.
function setCompareKind(kind) {
  for (const k of ['fechas', 'cambios', 'especies']) $('compare-maps').classList.toggle(`view-${k}`, k === kind);
  for (const b of document.querySelectorAll('.compare-views button')) b.setAttribute('aria-pressed', String(b.dataset.view === kind));
  state.compareKind = kind;
  try { localStorage.setItem('maf-vista-comparacion', kind); } catch {}
  activateCompareMaps();
}
for (const b of document.querySelectorAll('.compare-views button')) b.addEventListener('click', () => setCompareKind(b.dataset.view));
try { const saved = localStorage.getItem('maf-vista-comparacion'); setCompareKind(['cambios', 'especies'].includes(saved) ? saved : 'fechas'); } catch { setCompareKind('fechas'); }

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
