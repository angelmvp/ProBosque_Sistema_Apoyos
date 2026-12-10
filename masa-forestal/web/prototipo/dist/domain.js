export const MONTHS = ['Ene–Feb', 'Mar–Abr', 'May–Jun', 'Jul–Ago', 'Sep–Oct', 'Nov–Dic'];
export const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
export const isReference = record => record?.source === 'mapbiomas-mexico-collection1-v1';
export const STATE_ID = '15';
export const STATE = { id: STATE_ID, name: 'Estado de México' };

export const MAP_SCALES = {
  coverage: [
    { color: '#ffffcc', label: '0 a <20 %' }, { color: '#a1dab4', label: '20 a <40 %' },
    { color: '#41b6c4', label: '40 a <60 %' }, { color: '#225ea8', label: '60 a <80 %' },
    { color: '#081d58', label: '80 a 100 %' }
  ],
  change: [
    { color: '#b35806', label: 'Disminución de 1 % o más' },
    { color: '#fdb863', label: 'Disminución menor a 1 %' },
    { color: '#f5f5f5', label: 'Sin cambio (0 %)' },
    { color: '#92c5de', label: 'Aumento menor a 1 %' },
    { color: '#2166ac', label: 'Aumento de 1 % o más' }
  ]
};
export function mapColor(metric, value) {
  if (!Number.isFinite(value)) return '#cbd5e1';
  const index = metric === 'change' ? value <= -1 ? 0 : value < 0 ? 1 : value === 0 ? 2 : value < 1 ? 3 : 4
    : Math.max(0, Math.min(4, Math.floor(value / 20)));
  return MAP_SCALES[metric][index].color;
}

export function restrictReferences(snapshot, status) {
  const valid = new Set(status.referenceError ? [] : status.referenceMunicipalities || []);
  return { ...snapshot, cutoff: status.cutoff,
    municipalRecords: Object.fromEntries(Object.entries(snapshot.municipalRecords || {}).filter(([id]) => valid.has(id))),
    records: valid.has(snapshot.municipality) ? snapshot.records : snapshot.records.filter(r => !isReference(r)) };
}

export function parsePeriod(value) {
  const match = /^(\d{4})(?:-B([1-6]))?$/.exec(value);
  if (!match || Number(match[1]) < 1900) throw new Error('Periodo no válido.');
  return { year: Number(match[1]), bim: match[2] ? Number(match[2]) : null };
}
export function periodIndex(value) { const p = parsePeriod(value); return p.year * 6 + (p.bim || 1) - 1; }
export function periodLabel(value) { const p = parsePeriod(value); return p.bim ? `${MONTHS[p.bim - 1]} ${p.year}` : `${p.year}`; }
export function previousPeriod(value) {
  const p = parsePeriod(value);
  return p.bim ? (p.bim === 1 ? `${p.year - 1}-B6` : `${p.year}-B${p.bim - 1}`) : `${p.year - 1}`;
}
export function periodStart(value) { const p = parsePeriod(value); return `${p.year}-${String(p.bim ? p.bim * 2 - 1 : 1).padStart(2, '0')}-01`; }
export function isOpen(value, cutoff) {
  const p = parsePeriod(value);
  const next = !p.bim || p.bim === 6 ? `${p.year + 1}-01-01` : `${p.year}-${String(p.bim * 2 + 1).padStart(2, '0')}-01`;
  return periodStart(value) <= cutoff && cutoff < next;
}
export function availablePeriods(frequency, cutoff) {
  const values = [];
  for (let year = 2017; year <= Number(cutoff.slice(0, 4)); year++) {
    for (let b = 1; b <= (frequency === 'bimestral' ? 6 : 1); b++) {
      const value = frequency === 'bimestral' ? `${year}-B${b}` : `${year}`;
      if (periodStart(value) <= cutoff) values.push(value);
    }
  }
  return values;
}
export function validateFilters(filters, municipalities, cutoff) {
  if (!municipalities.some(m => m.id === filters.municipality) && !(filters.municipality === STATE_ID && filters.frequency === 'anual')) throw new Error('Selecciona un municipio del catálogo o todo el estado.');
  if (!['anual', 'bimestral'].includes(filters.frequency)) throw new Error('Selecciona la frecuencia.');
  const periods = availablePeriods(filters.frequency, cutoff);
  if (!periods.includes(filters.from) || !periods.includes(filters.to)) throw new Error('Selecciona periodos entre 2017 y la fecha de corte.');
  if (periodIndex(filters.from) > periodIndex(filters.to)) throw new Error('El periodo inicial debe ser anterior o igual al final.');
  return periods.slice(periods.indexOf(filters.from), periods.indexOf(filters.to) + 1);
}
export function demoRecord(municipality, period, cutoff) {
  const p = parsePeriod(period);
  if (period === '2023' || period === '2025-B3') return { period, forestHa: null, status: 'sin_registros', simulated: true, reason: 'Ausencia de datos simulada para probar los huecos del historial.' };
  const fraction = Math.max(0, Math.min(.96, .24 + (Number(municipality.id) % 47) / 47 * .47 - (p.year - 2021) * .0032 - ((p.bim || 1) - 1) * .00055));
  return { period, forestHa: Math.round(municipality.areaHa * fraction * 100) / 100,
    status: isOpen(period, cutoff) ? 'en_curso' : 'con_datos', simulated: true, coveragePct: 100,
    reason: 'Cifra ficticia para probar la interfaz. No es una medición satelital.' };
}
export function delta(current, previous, comparable = true) {
  if (!comparable || current == null || previous == null) return { ha: null, pct: null };
  return { ha: current - previous, pct: previous > 0 ? 100 * (current - previous) / previous : null };
}
export function getRecord(mode, municipality, period, snapshot) {
  if (municipality.id === STATE_ID) return stateRecord(period, snapshot);
  if (mode === 'demo') return demoRecord(municipality, period, snapshot.cutoff);
  const records = municipality.id === snapshot.municipality ? snapshot.records : snapshot.municipalRecords?.[municipality.id] || [];
  const found = records.find(r => r.period === period && (!r.municipality || r.municipality === municipality.id));
  return found ? { ...found, coveragePct: null } : { period, forestHa: null,
    status: isOpen(period, snapshot.cutoff) ? 'en_curso' : 'sin_registros',
    reason: 'No hay superficies disponibles para este periodo. La cartografía pública disponible es anual y comprende 2017–2025.' };
}
export function stateRecord(period, snapshot) {
  const entries = Object.entries(snapshot.municipalRecords || {}).filter(([id]) => /^15\d{3}$/.test(id)).sort(([a], [b]) => a.localeCompare(b));
  const rows = entries.map(([id, records]) => {
    const matches = records.filter(r => r.period === period);
    const row = matches.length === 1 ? matches[0] : null;
    return row?.municipality === id && isReference(row) && row.status === 'cartografia_publica' && Number.isFinite(row.forestHa) && row.forestHa >= 0 && row.sourceFingerprint ? row : null;
  }).filter(Boolean);
  const result = { municipality: STATE_ID, period, scope: 'estado', source: 'mapbiomas-mexico-collection1-v1',
    sourceLabel: 'MapBiomas México · Colección 1 · suma municipal', forestValidated: false, temporalGapfill: true,
    coveragePct: null, forestHa: null, referenceAreaHa: null, mappedCoveragePct: null, forestClasses: [],
    expectedMunicipalities: 125, includedMunicipalities: rows.length, status: 'cartografia_parcial',
    reason: `Total estatal no disponible: ${rows.length} de 125 municipios con cartografía completa y comparable. No se presenta una suma parcial como total.` };
  if (entries.length !== 125 || rows.length !== 125 || new Set(rows.map(r => r.geometryVersion)).size !== 1 || parsePeriod(period).bim) return result;
  const codes = rows[0].forestClasses.map(c => c.code).sort().join(',');
  if (rows.some(r => r.forestClasses.map(c => c.code).sort().join(',') !== codes)) return result;
  const sum = pick => rows.reduce((n, r) => n + pick(r), 0);
  const area = sum(r => r.referenceAreaHa);
  return { ...result, forestHa: sum(r => r.forestHa), referenceAreaHa: area,
    mappedCoveragePct: sum(r => r.referenceAreaHa * r.mappedCoveragePct / 100) / area * 100,
    sourceFingerprint: JSON.stringify(rows.map(r => [r.municipality, r.sourceFingerprint])),
    geometryVersion: `Suma de 125 municipios · ${rows[0].geometryVersion}`,
    sourceUpdatedAt: rows.map(r => r.sourceUpdatedAt).sort()[0], status: 'cartografia_publica',
    forestClasses: rows[0].forestClasses.map(c => ({ ...c, ha: sum(r => r.forestClasses.find(item => item.code === c.code).ha) })),
    landUseHa: rows.every(r => r.landUseHa && Object.keys(r.landUseHa).sort().join() === Object.keys(rows[0].landUseHa).sort().join())
      ? Object.fromEntries(Object.keys(rows[0].landUseHa).map(code => [code, sum(r => r.landUseHa[code])])) : null,
    reason: 'Suma de las superficies cartografiadas de los 125 municipios del Estado de México, para el mismo año y colección MapBiomas. Incluye relleno temporal de la fuente.' };
}
export function buildHistory(mode, filters, municipalities, snapshot) {
  const periods = validateFilters(filters, municipalities, snapshot.cutoff);
  const municipality = filters.municipality === STATE_ID ? STATE : municipalities.find(m => m.id === filters.municipality);
  return periods.map(period => {
    const record = getRecord(mode, municipality, period, snapshot);
    const reference = previousPeriod(period);
    const baseline = getRecord(mode, municipality, reference, snapshot);
    const open = isOpen(period, snapshot.cutoff) || isOpen(reference, snapshot.cutoff);
    if (mode !== 'demo' && isReference(record)) {
      const comparable = !open && !parsePeriod(period).bim && isReference(baseline) && record.municipality === baseline.municipality && record.sourceFingerprint === baseline.sourceFingerprint && record.geometryVersion === baseline.geometryVersion;
      const change = delta(record.forestHa, baseline.forestHa, comparable);
      return { ...record, reference, referenceHa: isReference(baseline) ? baseline.forestHa : null, change,
        changeReason: change.ha == null ? 'No hay dos mapas anuales completos, consecutivos y comparables.' : 'Diferencia entre mapas anuales de la misma colección y límite territorial.' };
    }
    return { ...record, reference, referenceHa: baseline.forestHa,
      change: delta(record.forestHa, baseline.forestHa, !open),
      changeReason: open ? 'Periodo en curso: no se compara con periodos completos.' : record.forestHa == null || baseline.forestHa == null ? 'Falta una estimación del periodo actual o del inmediatamente anterior.' : baseline.forestHa === 0 ? 'Porcentaje no calculable: base cero.' : 'Comparación con el periodo inmediatamente anterior.' };
  });
}

// HU-MAF-02 · Comparación directa entre dos años (sin usar los años intermedios).
export const COMPARISON_TOLERANCE_HA = 0.005; // menor que la precisión mostrada (0.01 ha)
const TOTAL_CATEGORY = 'Total forestal';
const usableForComparison = record => isReference(record) && record.status === 'cartografia_publica'
  && Number.isFinite(record.forestHa) && record.forestHa >= 0 && Array.isArray(record.forestClasses) && record.forestClasses.length > 0;
export function compareCategory(name, initialHa, finalHa, extra = {}) {
  let ha = finalHa - initialHa;
  if (Math.abs(ha) < COMPARISON_TOLERANCE_HA) ha = 0;
  const pct = ha === 0 ? 0 : initialHa > 0 ? 100 * ha / initialHa : null;
  return { name, initialHa, finalHa, ha, pct, trend: ha > 0 ? 'aumento' : ha < 0 ? 'disminucion' : 'sin_cambio', ...extra };
}
function missingReason(period, record, cutoff) {
  if (isOpen(period, cutoff)) return `${period} (año en curso)`;
  if (record?.status === 'cartografia_parcial') return `${period} (cartografía incompleta)`;
  return `${period} (sin cartografía disponible)`;
}
export function buildComparison(filters, municipalities, snapshot) {
  if (filters.frequency !== 'anual') throw new Error('La comparación entre fechas es anual.');
  validateFilters(filters, municipalities, snapshot.cutoff);
  if (periodIndex(filters.from) >= periodIndex(filters.to)) throw new Error('Para comparar, selecciona dos años distintos: el año inicial debe ser anterior al final.');
  const municipality = filters.municipality === STATE_ID ? STATE : municipalities.find(m => m.id === filters.municipality);
  const initial = getRecord('real', municipality, filters.from, snapshot);
  const final = getRecord('real', municipality, filters.to, snapshot);
  const base = { municipality: municipality.id, name: municipality.name, from: filters.from, to: filters.to, rows: [], missing: [] };
  const missing = [[filters.from, initial], [filters.to, final]]
    .filter(([period, record]) => isOpen(period, snapshot.cutoff) || !usableForComparison(record));
  if (missing.length) {
    const detail = missing.map(([period, record]) => missingReason(period, record, snapshot.cutoff)).join(' y ');
    return { ...base, status: 'incompleta', missing: missing.map(([period]) => period),
      reason: `Falta información utilizable para ${detail}. No se presenta una comparación incompleta.` };
  }
  const codes = record => record.forestClasses.map(c => c.code).sort((a, b) => a - b).join(',');
  if (initial.municipality !== final.municipality || initial.sourceFingerprint !== final.sourceFingerprint
      || initial.geometryVersion !== final.geometryVersion || codes(initial) !== codes(final)) {
    return { ...base, status: 'no_comparable',
      reason: 'Los mapas de ambos años no usan la misma fuente, límite territorial o clases; no se comparan.' };
  }
  const rows = [...initial.forestClasses]
    .sort((a, b) => b.ha - a.ha || a.name.localeCompare(b.name, 'es'))
    .map(c => compareCategory(c.name, c.ha, final.forestClasses.find(item => item.code === c.code).ha, { code: c.code }));
  rows.push(compareCategory(TOTAL_CATEGORY, initial.forestHa, final.forestHa, { total: true }));
  return { ...base, status: 'completa', rows, initial, final,
    reason: 'Diferencia directa entre los mapas anuales de los dos años seleccionados, con la misma colección MapBiomas y el mismo límite. Los años intermedios no intervienen.' };
}

// HU-MAF-04 · Tipos de masa forestal (MapBiomas) y especies/comunidades (INFyS) de una región.
const UNKNOWN_TAXON = /^zz\b|desconocid|no identificad|indetermin/i;
export function taxonRank(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  if (!parts.length || UNKNOWN_TAXON.test(name)) return 'desconocido';
  return parts.length < 2 || /^(sp|spp)\.?$/i.test(parts[1]) ? 'genero' : 'especie';
}
function compositionSources(id, catalog) {
  const all = catalog?.municipalities || {};
  const entries = id === STATE_ID ? Object.values(all) : all[id] ? [all[id]] : [];
  const communities = new Map(), species = new Map(), years = new Set();
  let sites = 0, unidentifiedTrees = 0;
  for (const entry of entries) {
    sites += entry.sites || 0; for (const y of entry.years || []) years.add(y);
    for (const c of entry.communities || []) { const item = communities.get(c.code) || { ...c, sites: 0 }; item.sites += c.sites; communities.set(c.code, item); }
    for (const s of entry.species || []) {
      const rank = taxonRank(s.name);
      if (rank === 'desconocido') { unidentifiedTrees += s.trees; continue; }
      const item = species.get(s.name) || { ...s, rank, trees: 0, sites: 0 }; item.trees += s.trees; item.sites += s.sites; species.set(s.name, item);
    }
  }
  const order = (a, b) => (b.trees ?? b.sites) - (a.trees ?? a.sites) || a.name.localeCompare(b.name, 'es');
  const ranked = (a, b) => (a.rank === b.rank ? 0 : a.rank === 'especie' ? -1 : 1) || order(a, b);
  return { sites, years: [...years].sort(), communities: [...communities.values()].sort(order), species: [...species.values()].sort(ranked), unidentifiedTrees };
}
export function buildLandUse(record, legend) {
  if (!record?.landUseHa || !Array.isArray(legend) || !legend.length || !(record.referenceAreaHa > 0)) return null;
  if (legend.some(item => !Number.isFinite(record.landUseHa[String(item.code)]))) return null;
  const area = record.referenceAreaHa, groups = new Map();
  for (const item of legend) {
    const ha = record.landUseHa[String(item.code)];
    const group = groups.get(item.group) || { code: item.group, name: item.groupName, color: item.groupColor, ha: 0, classes: [] };
    group.ha += ha;
    if (ha > 0) group.classes.push({ code: item.code, name: item.name, color: item.color, ha, territoryPct: 100 * ha / area });
    groups.set(item.group, group);
  }
  const rows = [...groups.values()].filter(g => g.ha > 0).map(g => ({ ...g, territoryPct: 100 * g.ha / area, classes: g.classes.sort((a, b) => b.ha - a.ha) }))
    .sort((a, b) => b.ha - a.ha);
  return { areaHa: area, groups: rows, totalHa: rows.reduce((n, g) => n + g.ha, 0) };
}
export function buildComposition({ municipality: id, year }, municipalities, snapshot, catalog) {
  if (!availablePeriods('anual', snapshot.cutoff).includes(year)) throw new Error('Selecciona un año entre 2017 y la fecha de corte.');
  const municipality = id === STATE_ID ? STATE : municipalities.find(m => m.id === id);
  if (!municipality) throw new Error('Selecciona un municipio del catálogo o todo el estado.');
  const record = getRecord('real', municipality, year, snapshot);
  const sources = compositionSources(municipality.id, catalog);
  const base = { municipality: municipality.id, name: municipality.name, year, record, ...sources, types: [], absent: [], totalHa: null, landUse: null,
    catalogLoaded: Boolean(catalog?.municipalities), speciesLoaded: Boolean(catalog?.speciesSource?.loaded) };
  const speciesReason = !base.catalogLoaded ? 'No se pudo cargar la información de inventario forestal.'
    : !base.speciesLoaded ? 'Las imágenes satelitales de 30 m no permiten identificar especies y todavía no se ha cargado la tabla de arbolado del INFyS. Se muestran solo los datos que sí pueden identificarse.'
    : sources.species.length ? '' : `No hay registros de arbolado del INFyS en ${municipality.name}. Se muestran solo los datos que sí pueden identificarse.`;
  if (isOpen(year, snapshot.cutoff) || !usableForComparison(record)) {
    return { ...base, status: 'sin_clasificacion', speciesReason,
      reason: `No hay clasificación forestal disponible para ${municipality.name} en ${year}${isOpen(year, snapshot.cutoff) ? ' (año en curso)' : ''}.` };
  }
  const total = record.forestHa, area = record.referenceAreaHa;
  const types = record.forestClasses.filter(c => c.ha > 0).sort((a, b) => b.ha - a.ha || a.name.localeCompare(b.name, 'es'))
    .map(c => ({ code: c.code, name: c.name, ha: c.ha, forestPct: total > 0 ? 100 * c.ha / total : null, territoryPct: area > 0 ? 100 * c.ha / area : null }));
  return { ...base, status: 'completa', types, totalHa: total, territoryPct: area > 0 ? 100 * total / area : null, landUse: buildLandUse(record, snapshot.landUseLegend),
    absent: record.forestClasses.filter(c => !(c.ha > 0)).map(c => c.name).sort((a, b) => a.localeCompare(b, 'es')), speciesReason,
    reason: 'Superficie por tipo de bosque de MapBiomas México (Colección 1).' };
}

// Teselas XYZ (Web Mercator) que cubren una caja lon/lat; z elegido para ~4 teselas de ancho.
export function tilesForBounds([west, south, east, north], { across = 4, minZoom = 9, maxZoom = 13, maxTiles = 64 } = {}) {
  const lonToX = (lon, n) => Math.floor((lon + 180) / 360 * n);
  const latToY = (lat, n) => { const r = lat * Math.PI / 180; return Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n); };
  const tileLat = (y, n) => Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI;
  let z = Math.max(minZoom, Math.min(maxZoom, Math.round(Math.log2(360 * across / Math.max(east - west, 1e-6)))));
  for (; z >= minZoom; z--) {
    const n = 2 ** z, x0 = lonToX(west, n), x1 = lonToX(east, n), y0 = latToY(north, n), y1 = latToY(south, n);
    if ((x1 - x0 + 1) * (y1 - y0 + 1) > maxTiles && z > minZoom) continue;
    const tiles = [];
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++)
      tiles.push({ z, x, y, west: x / n * 360 - 180, east: (x + 1) / n * 360 - 180, north: tileLat(y, n), south: tileLat(y + 1, n) });
    return tiles;
  }
  return [];
}

// Franjas horizontales cuya área dentro del polígono es proporcional a cada uso de suelo.
// Representan proporciones, no la ubicación real de cada uso.
export function parsePathRings(d) {
  return String(d).split(/Z/i).map(part => [...part.matchAll(/[ML]\s*(-?[\d.]+)[ ,](-?[\d.]+)/gi)].map(m => [Number(m[1]), Number(m[2])])).filter(r => r.length >= 3);
}
function widthAt(rings, y) {
  const xs = [];
  for (const ring of rings) for (let i = 0; i < ring.length; i++) {
    const [x1, y1] = ring[i], [x2, y2] = ring[(i + 1) % ring.length];
    if ((y1 <= y) !== (y2 <= y)) xs.push(x1 + (y - y1) * (x2 - x1) / (y2 - y1));
  }
  xs.sort((a, b) => a - b);
  let width = 0; for (let i = 0; i + 1 < xs.length; i += 2) width += xs[i + 1] - xs[i];
  return width;
}
export function landUseBands(rings, parts, steps = 600) {
  const ys = rings.flat().map(p => p[1]); const top = Math.min(...ys), bottom = Math.max(...ys);
  const total = parts.reduce((n, p) => n + p.ha, 0);
  if (!(bottom > top) || !(total > 0)) return [];
  const dy = (bottom - top) / steps, cumulative = [0];
  for (let i = 0; i < steps; i++) cumulative.push(cumulative[i] + widthAt(rings, top + (i + .5) * dy) * dy);
  const area = cumulative[steps]; if (!(area > 0)) return [];
  const yAt = fraction => {
    const target = fraction * area;
    let i = cumulative.findIndex(v => v >= target); if (i <= 0) return top;
    const prev = cumulative[i - 1], span = cumulative[i] - prev;
    return top + (i - 1 + (span > 0 ? (target - prev) / span : 0)) * dy;
  };
  let share = 0;
  return parts.filter(p => p.ha > 0).map(p => { const y0 = yAt(share / total); share += p.ha; return { ...p, share: p.ha / total, y0, y1: share >= total ? bottom : yAt(share / total) }; });
}

// HU-MAF-03 · Origen probable de los cambios a partir de transiciones de cobertura (MapBiomas)
// y, si existen, registros de incidentes. Las reglas son explícitas; nada se presenta como confirmado.
export const FOREST_CODES = [88, 89, 3, 5];
const ORIGIN_RULES = {
  perdida: [
    { key: 'agricola', codes: [19, 36, 21], label: 'Expansión agrícola', status: 'probable', detail: 'El bosque pasó a cultivos o a mosaico agropecuario.' },
    { key: 'pastizal', codes: [15], label: 'Conversión a pastizal (ganadería)', status: 'probable', detail: 'El bosque pasó a pastizal cultivado o inducido.' },
    { key: 'plantacion', codes: [9], label: 'Sustitución por plantación forestal', status: 'probable', detail: 'El bosque pasó a plantación forestal.' },
    { key: 'urbano', codes: [24], label: 'Urbanización e infraestructura', status: 'probable', detail: 'El bosque pasó a área urbana o construida.' },
    { key: 'agua', codes: [33, 34], label: 'Inundación o cuerpo de agua', status: 'probable', detail: 'El bosque pasó a río, lago o cuerpo de agua.' },
    { key: 'sin_vegetacion', codes: [25], label: 'Pérdida de vegetación sin uso definido', status: 'requiere_revision', detail: 'El bosque pasó a área sin vegetación; el uso posterior no indica la causa.',
      possible: ['incendio', 'tala', 'fenomeno_natural', 'infraestructura'] },
    { key: 'degradacion', codes: [66, 45, 11], label: 'Degradación a vegetación no forestal', status: 'requiere_revision', detail: 'El bosque pasó a matorral, pastizal natural o vegetación inundable.',
      possible: ['incendio', 'tala', 'plaga', 'fenomeno_natural'] },
    { key: 'no_observado', codes: [27], label: 'Sin observación en el año final', status: 'no_determinado', detail: 'MapBiomas no tiene observación de esas áreas.' },
  ],
  ganancia: [
    { key: 'recuperacion_agropecuaria', codes: [19, 36, 21, 15], label: 'Recuperación en terrenos agropecuarios', status: 'probable', detail: 'Cultivos o pastizales que pasaron a bosque (abandono de parcelas o reforestación).' },
    { key: 'regeneracion', codes: [66, 45, 11], label: 'Sucesión o regeneración natural', status: 'probable', detail: 'Matorral, pastizal natural o vegetación inundable que pasó a bosque.' },
    { key: 'plantacion_a_bosque', codes: [9], label: 'Plantación que pasó a bosque', status: 'requiere_revision', detail: 'Puede ser maduración de la plantación o una diferencia de clasificación.', possible: ['reforestacion', 'otro'] },
    { key: 'revegetacion', codes: [24, 25, 33, 34], label: 'Revegetación de áreas sin vegetación, construidas o con agua', status: 'requiere_revision', detail: 'Cambio poco común; puede ser revegetación real o una diferencia de clasificación.', possible: ['reforestacion', 'regeneracion_natural', 'otro'] },
    { key: 'no_observado', codes: [27], label: 'Sin observación en el año inicial', status: 'no_determinado', detail: 'MapBiomas no tenía observación de esas áreas.' },
  ],
};
export const INCIDENT_LABELS = { incendio: 'Incendio', tala: 'Tala', plaga: 'Plaga o enfermedad', cambio_uso_agropecuario: 'Cambio de uso agropecuario', urbanizacion: 'Urbanización',
  infraestructura: 'Infraestructura', reforestacion: 'Reforestación', regeneracion_natural: 'Regeneración natural', fenomeno_natural: 'Fenómeno natural', otro: 'Otro' };
const INCIDENT_MATCH = { incendio: ['sin_vegetacion', 'degradacion'], tala: ['degradacion', 'sin_vegetacion', 'agricola', 'pastizal'], plaga: ['degradacion'],
  cambio_uso_agropecuario: ['agricola', 'pastizal'], urbanizacion: ['urbano'], infraestructura: ['urbano', 'sin_vegetacion'],
  reforestacion: ['recuperacion_agropecuaria', 'plantacion_a_bosque', 'revegetacion'], regeneracion_natural: ['regeneracion', 'recuperacion_agropecuaria', 'revegetacion'],
  fenomeno_natural: ['degradacion', 'sin_vegetacion', 'agua'], otro: [] };
export const UNEXPLAINED_TOLERANCE_HA = 0.5;
const NO_COVER_CHANGE = new Set(['incendio', 'plaga', 'fenomeno_natural']);

export function buildOrigins({ municipality: id, from, to }, municipalities, snapshot, payload) {
  const municipality = id === STATE_ID ? STATE : municipalities.find(m => m.id === id);
  if (!municipality) throw new Error('Selecciona un municipio del catálogo o todo el estado.');
  if (!(Number(from) < Number(to))) throw new Error('Para consultar el origen, el año inicial debe ser anterior al final.');
  const names = Object.fromEntries((snapshot.landUseLegend || []).map(c => [c.code, c.name]));
  const forest = new Set(FOREST_CODES);
  const items = payload?.transitions?.items || [];
  const rows = { perdida: [], ganancia: [] };
  for (const kind of ['perdida', 'ganancia']) for (const rule of ORIGIN_RULES[kind]) {
    const matched = items.filter(t => kind === 'perdida' ? forest.has(t.from) && rule.codes.includes(t.to) : rule.codes.includes(t.from) && forest.has(t.to));
    const ha = matched.reduce((n, t) => n + t.ha, 0);
    if (ha > 0) rows[kind].push({ kind, key: rule.key, label: rule.label, detail: rule.detail, status: rule.status, ha, possible: rule.possible || [], registered: [],
      transitions: matched.map(t => ({ ...t, fromName: names[t.from] || String(t.from), toName: names[t.to] || String(t.to) })).sort((a, b) => b.ha - a.ha) });
  }
  const loss = rows.perdida.reduce((n, r) => n + r.ha, 0), gain = rows.ganancia.reduce((n, r) => n + r.ha, 0);
  for (const kind of ['perdida', 'ganancia']) { const total = kind === 'perdida' ? loss : gain; for (const r of rows[kind]) r.pct = total > 0 ? 100 * r.ha / total : null; rows[kind].sort((a, b) => b.ha - a.ha); }
  // Registros de incidentes: confirman una causa posible o advierten una contradicción.
  // Todo el estado: los registros se agrupan por año y origen (suma de superficie, número de municipios).
  let incidentRows = payload?.incidents?.rows || [];
  if (municipality.id === STATE_ID) {
    const groups = new Map();
    for (const r of incidentRows) {
      const key = `${r.year}|${r.origin}`, g = groups.get(key) || { year: r.year, origin: r.origin, areaHa: null, municipalities: new Set() };
      if (r.areaHa != null) g.areaHa = (g.areaHa || 0) + r.areaHa; g.municipalities.add(r.municipality); groups.set(key, g);
    }
    incidentRows = [...groups.values()].sort((a, b) => a.year - b.year || a.origin.localeCompare(b.origin))
      .map(g => ({ year: g.year, origin: g.origin, areaHa: g.areaHa, municipality: STATE_ID, source: `${g.municipalities.size} municipio${g.municipalities.size === 1 ? '' : 's'}`, notes: '' }));
  }
  const incidents = incidentRows.map(incident => {
    const candidates = INCIDENT_MATCH[incident.origin] || [];
    const matches = [...rows.perdida, ...rows.ganancia].filter(r => candidates.includes(r.key));
    for (const r of matches) r.registered.push(incident);
    return { ...incident, label: INCIDENT_LABELS[incident.origin] || incident.origin, matches: matches.map(r => r.label),
      // Un incendio, plaga o fenómeno natural sin pérdida de bosque asociada no contradice: puede no haber cambiado la cobertura (p. ej., incendio superficial).
      agreement: incident.origin === 'otro' ? 'sin_comparar' : matches.length ? 'coincide' : NO_COVER_CHANGE.has(incident.origin) ? 'sin_perdida_asociada' : 'contradice' };
  });
  for (const r of [...rows.perdida, ...rows.ganancia]) {
    const origins = [...new Set(r.registered.map(i => i.origin))];
    if (r.status === 'requiere_revision' && origins.length === 1 && r.possible.includes(origins[0])) {
      r.status = 'probable'; r.label = `${r.label}: ${INCIDENT_LABELS[origins[0]].toLowerCase()} registrado`;
    } else if (origins.length > 1) r.status = 'requiere_revision';
    r.possibleLabels = r.possible.map(p => INCIDENT_LABELS[p]);
  }
  const initial = getRecord('real', municipality, String(from), snapshot), final = getRecord('real', municipality, String(to), snapshot);
  const statsNet = isReference(initial) && isReference(final) && initial.forestHa != null && final.forestHa != null ? final.forestHa - initial.forestHa : null;
  const transitionNet = gain - loss;
  const difference = statsNet == null ? null : statsNet - transitionNet;
  const unexplained = difference != null && Math.abs(difference) >= UNEXPLAINED_TOLERANCE_HA
    ? { ha: difference, status: 'no_determinado', label: 'Cambio neto no explicado por las transiciones', detail: 'Diferencia entre el cambio de la estadística anual y el de las transiciones; puede deberse a redondeo o a cambios entre tipos de bosque.' } : null;
  const contradictions = incidents.filter(i => i.agreement === 'contradice');
  const warnings = [];
  if (contradictions.length) warnings.push(`Hay ${contradictions.length} registro${contradictions.length === 1 ? '' : 's'} cuyo origen no coincide con las transiciones del periodo: el origen requiere revisión.`);
  if (rows.perdida.some(r => r.status === 'requiere_revision') || rows.ganancia.some(r => r.status === 'requiere_revision')) warnings.push('Algunos cambios tienen más de un origen posible: se muestran las posibilidades y requieren revisión.');
  const hasChange = loss > 0 || gain > 0 || (statsNet != null && Math.abs(statsNet) >= UNEXPLAINED_TOLERANCE_HA);
  return { municipality: municipality.id, name: municipality.name, from: String(from), to: String(to),
    status: !payload?.transitions ? 'sin_datos' : hasChange ? 'completa' : 'sin_cambios',
    losses: rows.perdida, gains: rows.ganancia, unexplained, incidents, warnings,
    totals: { loss, gain, net: transitionNet, statsNet, difference },
    incidentsAvailable: Boolean(payload?.incidents?.available), invalidIncidentRows: payload?.incidents?.invalidRows || 0,
    source: payload?.transitions?.source || '', cached: Boolean(payload?.transitions?.cached) };
}

// HU-MAF-05 · Análisis por región y periodo: series, eventos para la línea de tiempo y resumen textual.
export const SUDDEN_CHANGE_PCT = 1; // |cambio anual| ≥ 1 % del año anterior se marca como cambio repentino
export const ANALYSIS_GROUP_COLORS = { 1: '#1f8d49', 14: '#e0a526', 22: '#c8261c', 26: '#2f4fd8', 10: '#9c7f2e', 27: '#94a3b8' }; // validados (CVD) en orden fijo
export const ANALYSIS_GROUP_ORDER = [1, 14, 22, 26, 10, 27];
const ha = value => `${new Intl.NumberFormat('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Math.abs(value))} ha`;
const pctText = value => `${new Intl.NumberFormat('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Math.abs(value))} %`;
function missingLabel(row, cutoff) {
  if (isOpen(row.period, cutoff)) return `${row.period} (año en curso)`;
  if (row.status === 'cartografia_parcial') return `${row.period} (cartografía incompleta)`;
  return `${row.period} (sin cartografía MapBiomas)`;
}
export function buildAnalysis(filters, municipalities, snapshot, catalog = null, origins = null) {
  const rows = buildHistory('real', { ...filters, frequency: 'anual' }, municipalities, snapshot);
  const municipality = filters.municipality === STATE_ID ? STATE : municipalities.find(m => m.id === filters.municipality);
  const available = rows.filter(r => isReference(r) && r.forestHa != null && !isOpen(r.period, snapshot.cutoff));
  const missing = rows.filter(r => !available.includes(r)).map(r => ({ period: r.period, label: missingLabel(r, snapshot.cutoff) }));
  const base = { municipality: municipality.id, name: municipality.name, from: filters.from, to: filters.to, rows, missing, markers: [], summary: [] };
  if (!available.length) {
    return { ...base, status: 'sin_datos',
      reason: `No hay resultados de superficie forestal ${municipality.id === STATE_ID ? 'del Estado de México' : `para ${municipality.name}`} entre ${filters.from} y ${filters.to}. Falta: ${missing.map(m => m.label).join(', ')}.` };
  }
  const first = available[0], last = available.at(-1);
  const single = filters.from === filters.to;
  // Cambios dentro del periodo; con un solo año, su cambio respecto al año anterior.
  const changes = available.filter(r => r.change?.ha != null && (single || Number(r.period) > Number(filters.from)));
  const sudden = changes.filter(r => r.change.pct != null && Math.abs(r.change.pct) >= SUDDEN_CHANGE_PCT);
  const markers = sudden.map(r => ({ period: r.period, kind: 'cambio_repentino', label: `Cambio repentino: ${r.change.ha < 0 ? '−' : '+'}${ha(r.change.ha)} (${r.change.ha < 0 ? '−' : '+'}${pctText(r.change.pct)}) respecto a ${r.reference}` }));
  const source = municipality.id === STATE_ID ? Object.values(catalog?.municipalities || {}) : [catalog?.municipalities?.[municipality.id]].filter(Boolean);
  const sampleYears = [...new Set(source.flatMap(m => m.years || []))].filter(y => y >= Number(filters.from) && y <= Number(filters.to));
  for (const year of sampleYears) markers.push({ period: String(year), kind: 'muestreo', label: `Muestreo INFyS en ${year} (especies y comunidades vegetales)` });
  // Una marca por año con los incidentes registrados de ese año.
  const byYear = new Map();
  for (const incident of origins?.incidents || []) byYear.set(incident.year, [...(byYear.get(incident.year) || []), incident]);
  for (const [year, list] of byYear) markers.push({ period: String(year), kind: 'incidente',
    label: `Incidentes registrados en ${year}: ${list.map(i => `${i.label}${i.areaHa != null ? ` (${ha(i.areaHa)})` : ''}`).join(', ')}` });
  markers.sort((a, b) => a.period.localeCompare(b.period));
  const net = last.forestHa - first.forestHa, netPct = first.forestHa > 0 ? 100 * net / first.forestHa : null;
  const comparable = first.sourceFingerprint === last.sourceFingerprint && first.geometryVersion === last.geometryVersion;
  const worstLoss = changes.filter(r => r.change.ha < 0).sort((a, b) => a.change.ha - b.change.ha)[0];
  const bestGain = changes.filter(r => r.change.ha > 0).sort((a, b) => b.change.ha - a.change.ha)[0];
  const landUse = { from: buildLandUse(first, snapshot.landUseLegend), to: buildLandUse(last, snapshot.landUseLegend) };
  const composition = buildComposition({ municipality: municipality.id, year: last.period }, municipalities, snapshot, catalog);
  const summary = [], of = municipality.id === STATE_ID ? 'del Estado de México' : `de ${municipality.name}`;
  if (first === last) {
    const c = first.change;
    summary.push(`En ${first.period}, la superficie forestal ${of} fue de ${ha(first.forestHa)}${c?.ha != null ? (Math.abs(c.ha) < COMPARISON_TOLERANCE_HA ? `, sin cambio respecto a ${first.reference}` : `: ${c.ha < 0 ? 'disminuyó' : 'aumentó'} ${ha(c.ha)}${c.pct == null ? '' : ` (${c.ha < 0 ? '−' : '+'}${pctText(c.pct)})`} respecto a ${first.reference}`) : ''}.`);
  }
  else if (comparable) summary.push(`Entre ${first.period} y ${last.period}, la superficie forestal ${of} ${Math.abs(net) < COMPARISON_TOLERANCE_HA ? 'se mantuvo sin cambio' : net < 0 ? 'disminuyó' : 'aumentó'}: pasó de ${ha(first.forestHa)} a ${ha(last.forestHa)}${Math.abs(net) < COMPARISON_TOLERANCE_HA ? '' : ` (${net < 0 ? '−' : '+'}${ha(net)}${netPct == null ? '' : `, ${net < 0 ? '−' : '+'}${pctText(netPct)}`})`}.`);
  else summary.push(`Los mapas de ${first.period} y ${last.period} no son comparables entre sí; no se calcula el cambio total.`);
  if (worstLoss && !single) summary.push(`La mayor disminución anual fue en ${worstLoss.period} (−${ha(worstLoss.change.ha)}).`);
  if (bestGain && !single) summary.push(`El mayor aumento anual fue en ${bestGain.period} (+${ha(bestGain.change.ha)}).`);
  summary.push(sudden.length ? `${sudden.length === 1 ? 'Un año tuvo' : `${sudden.length} años tuvieron`} un cambio repentino (≥ ${SUDDEN_CHANGE_PCT} % respecto al año anterior): ${sudden.map(r => r.period).join(', ')}.` : `Ningún año tuvo un cambio repentino (≥ ${SUDDEN_CHANGE_PCT} % respecto al año anterior).`);
  if (landUse.to) {
    const share = code => landUse.to.groups.find(g => g.code === code)?.territoryPct ?? 0;
    summary.push(`En ${last.period}, el bosque cubría ${pctText(share(1))} del territorio; el uso agropecuario, ${pctText(share(14))}, y el área no vegetada (urbana y sin vegetación), ${pctText(share(22))}.`);
  }
  if (composition.status === 'completa' && composition.types.length) summary.push(`Tipo de bosque predominante: ${composition.types[0].name.toLowerCase()} (${pctText(composition.types[0].forestPct)} del bosque).`);
  const identified = composition.species.filter(s => s.rank === 'especie');
  if (identified.length) summary.push(`Especies con más árboles registrados en el INFyS: ${identified.slice(0, 3).map(s => s.name).join(', ')} (${composition.sites} sitios de muestreo).`);
  else summary.push('No hay especies identificadas en el inventario para esta región.');
  if (origins?.status === 'completa' && origins.losses.length) {
    const top = origins.losses[0];
    summary.push(`Origen probable principal de la pérdida de bosque entre ${origins.from} y ${origins.to}: ${top.label.toLowerCase()} (${pctText(top.pct)} de la pérdida bruta)${top.status === 'requiere_revision' ? ', que requiere revisión' : ''}.`);
  }
  if (missing.length) summary.push(`Sin datos: ${missing.map(m => m.label).join(', ')}. Esos años no se interpolan.`);
  return { ...base, status: missing.length ? 'parcial' : 'completa', first, last, net: comparable ? net : null, netPct: comparable ? netPct : null,
    sudden: sudden.map(r => r.period), worstLoss: worstLoss?.period || null, bestGain: bestGain?.period || null,
    markers, landUse, composition, origins, summary };
}

// HU-MAF-02 · Mapas de comparación: uso de suelo en ambas fechas e incendios oficiales cuando hubo un cambio grande.
export function compareLandUse(fromLandUse, toLandUse) {
  const classes = new Map();
  for (const [key, landUse] of [['fromPct', fromLandUse], ['toPct', toLandUse]]) {
    for (const group of landUse?.groups || []) for (const c of group.classes) {
      const row = classes.get(c.code) || { code: c.code, name: c.name, color: c.color, group: group.name, fromPct: 0, toPct: 0 };
      row[key] = c.territoryPct; classes.set(c.code, row);
    }
  }
  return [...classes.values()].filter(c => c.fromPct >= .005 || c.toPct >= .005).map(c => ({ ...c, diffPct: c.toPct - c.fromPct })).sort((a, b) => Math.max(b.fromPct, b.toPct) - Math.max(a.fromPct, a.toPct));
}
export function fireRadius(areaHa) { return Math.min(11, Math.max(3, 2.5 + .8 * Math.sqrt(Math.max(0, areaHa || 0)))); }
export function buildFireSummary(comparison, suddenYears, payload) {
  const total = comparison?.rows?.find(r => r.total);
  const pct = total?.pct ?? null, haChange = total?.ha ?? null;
  const sudden = (suddenYears || []).filter(y => Number(y) > Number(comparison.from) && Number(y) <= Number(comparison.to));
  const large = (pct != null && Math.abs(pct) >= SUDDEN_CHANGE_PCT) || sudden.length > 0;
  const fires = Array.isArray(payload?.fires) ? payload.fires.filter(f => Number.isFinite(f.lat) && Number.isFinite(f.lon) && Number(f.year) > Number(comparison.from) && Number(f.year) <= Number(comparison.to)) : [];
  const areaHa = fires.reduce((n, f) => n + (f.areaHa || 0), 0);
  const byYear = Object.entries(fires.reduce((acc, f) => ({ ...acc, [f.year]: (acc[f.year] || 0) + 1 }), {})).map(([year, count]) => ({ year: Number(year), count })).sort((a, b) => a.year - b.year);
  const missing = payload?.missingYears || [];
  const fmt2 = v => new Intl.NumberFormat('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Math.abs(v));
  const change = pct == null ? '' : `${haChange < 0 ? '−' : '+'}${fmt2(haChange)} ha (${haChange < 0 ? '−' : '+'}${fmt2(pct)} %)`;
  const parts = [];
  if (large) parts.push(`Cambio grande de la masa forestal entre ${comparison.from} y ${comparison.to}${change ? `: ${change}` : ''}${sudden.length ? `; cambio repentino en ${sudden.join(', ')}` : ''}.`);
  else if (change) parts.push(`Cambio de la masa forestal entre ${comparison.from} y ${comparison.to}: ${change}; no supera el ${SUDDEN_CHANGE_PCT} %.`);
  if (payload) parts.push(fires.length
    ? `${fires.length} incendio${fires.length === 1 ? '' : 's'} forestal${fires.length === 1 ? '' : 'es'} registrado${fires.length === 1 ? '' : 's'} por CONAFOR (${fmt2(areaHa)} ha afectadas) entre ${Number(comparison.from) + 1} y ${comparison.to}${large && haChange < 0 ? '; pueden explicar parte de la pérdida.' : large ? '; aun así, la superficie forestal neta aumentó.' : '.'}`
    : `Sin incendios forestales registrados por CONAFOR entre ${Number(comparison.from) + 1} y ${comparison.to}.`);
  if (missing.length) parts.push(`CONAFOR aún no publica polígonos de incendios para ${missing.join(', ')}.`);
  const changeText = large || change ? parts[0] : '';
  const fireText = parts.slice(changeText ? 1 : 0).map(t => ` ${t}`).join('');
  return { large, pct, ha: haChange, sudden, fires, areaHa, byYear, missingYears: missing, text: parts.join(' '), changeText, fireText };
}

// Mapa de uso de suelo por categorías (forestal, agrícola, ganadero, urbano…) a partir de las clases MapBiomas.
// El color sigue a la categoría, en orden fijo; la leyenda permite ocultar categorías.
export const LAND_USE_CATEGORIES = [
  { key: 'forestal', name: 'Forestal', detail: 'bosques, manglar y plantaciones forestales', codes: [88, 89, 3, 5, 9], color: '#008a17' },
  { key: 'natural', name: 'Vegetación natural no forestal', detail: 'matorral, pastizal natural y humedal', codes: [66, 45, 11], color: '#00b894' },
  { key: 'agricola', name: 'Agrícola', detail: 'cultivos anuales y perennes, mosaico de usos', codes: [19, 36, 21], color: '#f2a600' },
  { key: 'ganadero', name: 'Ganadero', detail: 'pastizal cultivado e inducido', codes: [15], color: '#ee7fac' },
  { key: 'urbano', name: 'Urbano y construido', detail: 'zonas urbanas e infraestructura', codes: [24], color: '#ec4647' },
  { key: 'agua', name: 'Agua', detail: 'ríos, lagos y presas', codes: [33, 34], color: '#257de0' },
  { key: 'otros', name: 'Sin vegetación o no observado', detail: 'suelo desnudo, nubes', codes: [25, 27], color: '#a3a8b0' }];
export function landUseCategories(landUse) {
  if (!landUse) return [];
  const byCode = new Map(landUse.groups.flatMap(g => g.classes).map(c => [c.code, c]));
  return LAND_USE_CATEGORIES.map(cat => {
    const classes = cat.codes.map(code => byCode.get(code)).filter(Boolean);
    const ha = classes.reduce((n, c) => n + c.ha, 0);
    return { ...cat, ha, territoryPct: 100 * ha / landUse.areaHa, classes: classes.map(c => c.name) };
  });
}
// Géneros registrados por el INFyS (árboles medidos) en el municipio o en todo el estado.
export function speciesGenera(catalog, municipality, limit = 6) {
  const source = municipality === STATE_ID ? Object.values(catalog?.municipalities || {}) : [catalog?.municipalities?.[municipality]].filter(Boolean);
  const trees = new Map();
  for (const m of source) for (const s of m.species || []) {
    const genus = String(s.name || '').split(/\s+/)[0];
    if (!genus || /^zz/i.test(genus)) continue;
    trees.set(genus, (trees.get(genus) || 0) + (s.trees || 0));
  }
  const total = [...trees.values()].reduce((a, b) => a + b, 0);
  return [...trees].sort((a, b) => b[1] - a[1]).slice(0, limit).map(([name, n]) => ({ name, trees: n, pct: total ? 100 * n / total : 0 }));
}

// Mapa de cambios por origen probable: cada grupo de transiciones (mismas reglas que «Origen de los cambios»)
// con su color. Pérdida en tonos cálidos y ganancia en tonos fríos; el color sigue al grupo, no a su tamaño.
const CHANGE_ORIGIN_COLORS = {
  'perdida:agricola': '#f2a600', 'perdida:pastizal': '#ee7fac', 'perdida:plantacion': '#8c564b', 'perdida:urbano': '#d62728',
  'perdida:agua': '#6a4ce2', 'perdida:sin_vegetacion': '#f47230', 'perdida:degradacion': '#b5651d', 'perdida:no_observado': '#9ca3af',
  'ganancia:recuperacion_agropecuaria': '#0b6e3c', 'ganancia:regeneracion': '#00b894', 'ganancia:plantacion_a_bosque': '#257de0',
  'ganancia:revegetacion': '#1f3f8f', 'ganancia:no_observado': '#cbd5e1' };
export const CHANGE_ORIGIN_GROUPS = ['perdida', 'ganancia'].flatMap(kind => ORIGIN_RULES[kind].map(rule => ({
  kind, key: rule.key, id: `${kind}:${rule.key}`, label: rule.label, detail: rule.detail, codes: [...rule.codes].sort((a, b) => a - b),
  color: CHANGE_ORIGIN_COLORS[`${kind}:${rule.key}`] || (kind === 'perdida' ? '#f0602b' : '#0b6e3c') })));
// Grupos con superficie en el periodo, con sus hectáreas y su parte de la pérdida o ganancia total.
export function changeOriginLayers(origins) {
  if (!origins || origins.status === 'sin_cambios' && !origins.losses?.length && !origins.gains?.length) return [];
  const rows = [...(origins.losses || []), ...(origins.gains || [])];
  return CHANGE_ORIGIN_GROUPS.map(g => {
    const row = rows.find(r => r.kind === g.kind && r.key === g.key);
    return row ? { ...g, label: row.label || g.label, ha: Math.abs(row.ha), pct: row.pct } : null;
  }).filter(g => g && g.ha > 0);
}
// Capa de MapBiomas de un grupo: la clase del otro año (pérdida: año final; ganancia: año inicial).
export const originLayerName = group => `clases-${group.codes.join('.')}`;
