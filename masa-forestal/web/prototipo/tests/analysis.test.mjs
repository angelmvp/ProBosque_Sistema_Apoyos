import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildAnalysis, buildOrigins, SUDDEN_CHANGE_PCT } from '../dist/domain.js';
import { niceTicks } from '../dist/charts.js';
const read = name => JSON.parse(readFileSync(new URL(`../dist/data/${name}`, import.meta.url)));
const snapshot = read('piloto.json'), catalog = read('especies.json');
const municipalities = read('municipios.json').features.map(f => f.properties);
const p = (from, to, municipality = '15110') => ({ municipality, frequency: 'anual', from, to });
const rec = (id, y) => snapshot.municipalRecords[id].find(r => r.period === y);

test('HU-MAF-05-CA-1: serie, resumen con cifras principales y uso de suelo inicial y final', () => {
  const a = buildAnalysis(p('2017', '2025'), municipalities, snapshot, catalog);
  assert.equal(a.status, 'completa'); assert.equal(a.rows.length, 9);
  assert.ok(Math.abs(a.net - (rec('15110', '2025').forestHa - rec('15110', '2017').forestHa)) < 1e-9);
  assert.match(a.summary[0], /Entre 2017 y 2025, la superficie forestal de Valle de Bravo aumentó: pasó de 31,308\.01 ha a 32,280\.55 ha \(\+972\.54 ha, \+3\.11 %\)/);
  const inPeriod = a.rows.filter(r => r.period > '2017' && r.change.ha != null);
  const worst = inPeriod.reduce((m, r) => r.change.ha < m.change.ha ? r : m);
  assert.equal(a.worstLoss, worst.period); assert.ok(a.summary.some(s => s.includes(`mayor disminución anual fue en ${worst.period}`)));
  assert.ok(a.landUse.from && a.landUse.to);
  assert.ok(a.summary.some(s => /Especies con más árboles/.test(s)));
});

test('HU-MAF-05-CA-2: sin resultados se indica qué falta y no hay series', () => {
  const a = buildAnalysis(p('2026', '2026'), municipalities, snapshot, catalog);
  assert.equal(a.status, 'sin_datos'); assert.match(a.reason, /2026 \(año en curso\)/); assert.deepEqual(a.summary, []);
  const partial = buildAnalysis(p('2024', '2026'), municipalities, snapshot, catalog);
  assert.equal(partial.status, 'parcial'); assert.deepEqual(partial.missing.map(m => m.period), ['2026']);
  assert.ok(partial.summary.some(s => /Esos años no se interpolan/.test(s)));
});

test('HU-MAF-05-CA-3: cambios repentinos, muestreos e incidentes se marcan en la línea de tiempo', () => {
  const a = buildAnalysis(p('2017', '2025'), municipalities, snapshot, catalog);
  for (const r of a.rows.filter(r => r.period > '2017' && r.change.pct != null))
    assert.equal(a.sudden.includes(r.period), Math.abs(r.change.pct) >= SUDDEN_CHANGE_PCT, r.period);
  assert.ok(a.markers.some(m => m.kind === 'cambio_repentino' && m.period === '2025'));
  assert.deepEqual(a.markers.filter(m => m.kind === 'muestreo').map(m => m.period), catalog.municipalities['15110'].years.filter(y => y >= 2017).map(String));
  const payload = { transitions: { municipality: '15110', items: [{ from: 88, to: 19, ha: 40 }, { from: 88, to: 66, ha: 10 }] }, incidents: { available: true, rows: [{ municipality: '15110', year: 2021, origin: 'incendio', areaHa: 8 }], invalidRows: 0 } };
  const origins = buildOrigins({ municipality: '15110', from: '2017', to: '2025' }, municipalities, snapshot, payload);
  const b = buildAnalysis(p('2017', '2025'), municipalities, snapshot, catalog, origins);
  assert.ok(b.markers.some(m => m.kind === 'incidente' && m.period === '2021'));
  assert.ok(b.summary.some(s => /Origen probable principal de la pérdida de bosque entre 2017 y 2025: expansión agrícola \(80,00 %|80\.00 %/.test(s)));
});

test('todo el estado y un solo año', () => {
  const state = buildAnalysis(p('2017', '2025', '15'), municipalities, snapshot, catalog);
  assert.match(state.summary[0], /del Estado de México/);
  const one = buildAnalysis(p('2020', '2020'), municipalities, snapshot, catalog);
  assert.equal(one.first, one.last); assert.match(one.summary[0], /^En 2020, la superficie forestal de Valle de Bravo fue de .* respecto a 2019\.$/);
  assert.ok(!one.summary.some(x => /mayor disminución|mayor aumento/.test(x)));
});

test('ejes con valores redondos', () => {
  assert.deepEqual(niceTicks(31000, 32300), [31000, 31500, 32000, 32500]);
  const t = niceTicks(-263, 347); assert.ok(t[0] <= -263 && t.at(-1) >= 347 && t.includes(0));
});

test('una marca de incidentes por año aunque haya varios registros', () => {
  const payload = { transitions: { municipality: '15110', items: [{ from: 88, to: 66, ha: 10 }] }, incidents: { available: true, invalidRows: 0,
    rows: [{ municipality: '15110', year: 2021, origin: 'incendio', areaHa: 8 }, { municipality: '15110', year: 2021, origin: 'tala', areaHa: 2 }] } };
  const origins = buildOrigins({ municipality: '15110', from: '2017', to: '2025' }, municipalities, snapshot, payload);
  const a = buildAnalysis(p('2017', '2025'), municipalities, snapshot, catalog, origins);
  const marks = a.markers.filter(m => m.kind === 'incidente');
  assert.equal(marks.length, 1); assert.match(marks[0].label, /Incendio .*Tala/);
});
