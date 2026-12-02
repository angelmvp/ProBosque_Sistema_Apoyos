import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildComparison, compareCategory } from '../dist/domain.js';
const snapshot = JSON.parse(readFileSync(new URL('../dist/data/piloto.json', import.meta.url)));
const geo = JSON.parse(readFileSync(new URL('../dist/data/municipios.json', import.meta.url)));
const municipalities = geo.features.map(f => f.properties);
const params = (from, to, municipality = '15110') => ({ municipality, frequency: 'anual', from, to });
const record = (id, period) => snapshot.municipalRecords[id].find(r => r.period === period);
const withRecords = (id, change) => {
  const municipalRecords = { ...snapshot.municipalRecords, [id]: change(snapshot.municipalRecords[id].map(r => ({ ...r }))) };
  return { ...snapshot, municipalRecords, records: id === snapshot.municipality ? change(snapshot.records.map(r => ({ ...r }))) : snapshot.records };
};

test('HU-MAF-02-CA-1: tabla por categoría con inicial, final, diferencia y variación', () => {
  const result = buildComparison(params('2017', '2025'), municipalities, snapshot);
  const a = record('15110', '2017'), b = record('15110', '2025');
  assert.equal(result.status, 'completa');
  assert.equal(result.rows.length, a.forestClasses.length + 1);
  const total = result.rows.at(-1);
  assert.equal(total.total, true);
  assert.equal(total.initialHa, a.forestHa); assert.equal(total.finalHa, b.forestHa);
  assert.ok(Math.abs(total.ha - (b.forestHa - a.forestHa)) < 1e-9);
  assert.ok(Math.abs(total.pct - 100 * (b.forestHa - a.forestHa) / a.forestHa) < 1e-9);
  for (const row of result.rows.slice(0, -1)) {
    const initial = a.forestClasses.find(c => c.code === row.code).ha, final = b.forestClasses.find(c => c.code === row.code).ha;
    assert.equal(row.initialHa, initial); assert.equal(row.finalHa, final);
    assert.equal(row.trend, row.ha > 0 ? 'aumento' : row.ha < 0 ? 'disminucion' : 'sin_cambio');
  }
  const sumClasses = result.rows.slice(0, -1).reduce((n, r) => n + r.finalHa, 0);
  assert.ok(Math.abs(sumClasses - total.finalHa) < 1e-6);
});

test('HU-MAF-02-CA-1: comparación directa, los años intermedios no intervienen', () => {
  const changed = withRecords('15110', rows => rows.map(r => r.period === '2020' ? { ...r, forestHa: null, status: 'sin_registros' } : r));
  assert.deepEqual(buildComparison(params('2017', '2025'), municipalities, changed).rows, buildComparison(params('2017', '2025'), municipalities, snapshot).rows);
});

test('HU-MAF-02-CA-2: si falta una fecha se indica cuál y no hay tabla', () => {
  const open = buildComparison(params('2024', '2026'), municipalities, snapshot);
  assert.equal(open.status, 'incompleta'); assert.deepEqual(open.missing, ['2026']); assert.deepEqual(open.rows, []);
  assert.match(open.reason, /2026/);
  const gap = withRecords('15110', rows => rows.filter(r => r.period !== '2019'));
  const result = buildComparison(params('2019', '2022'), municipalities, gap);
  assert.equal(result.status, 'incompleta'); assert.deepEqual(result.missing, ['2019']); assert.deepEqual(result.rows, []);
  const both = withRecords('15110', rows => rows.filter(r => !['2018', '2021'].includes(r.period)));
  assert.deepEqual(buildComparison(params('2018', '2021'), municipalities, both).missing, ['2018', '2021']);
});

test('HU-MAF-02-CA-2: mapas no comparables no producen tabla', () => {
  const changed = withRecords('15110', rows => rows.map(r => r.period === '2025' ? { ...r, geometryVersion: 'otro límite' } : r));
  const result = buildComparison(params('2017', '2025'), municipalities, changed);
  assert.equal(result.status, 'no_comparable'); assert.deepEqual(result.rows, []);
});

test('HU-MAF-02-CA-3: superficie igual en ambas fechas da 0 ha y 0 % sin error', () => {
  const same = withRecords('15110', rows => { const base = rows.find(r => r.period === '2017'); return rows.map(r => r.period === '2018' ? { ...base, period: '2018' } : r); });
  const result = buildComparison(params('2017', '2018'), municipalities, same);
  assert.equal(result.status, 'completa');
  for (const row of result.rows) { assert.equal(row.ha, 0); assert.equal(row.pct, 0); assert.equal(row.trend, 'sin_cambio'); }
});

test('casos de porcentaje: base cero y diferencias menores a la precisión mostrada', () => {
  assert.deepEqual(compareCategory('x', 0, 0), { name: 'x', initialHa: 0, finalHa: 0, ha: 0, pct: 0, trend: 'sin_cambio' });
  assert.equal(compareCategory('x', 0, 5).pct, null); assert.equal(compareCategory('x', 0, 5).trend, 'aumento');
  assert.equal(compareCategory('x', 100, 100.001).ha, 0);
  assert.equal(compareCategory('x', 100, 90).pct, -10); assert.equal(compareCategory('x', 100, 90).trend, 'disminucion');
});

test('rango inválido: mismo año, invertido, frecuencia distinta o municipio inexistente', () => {
  assert.throws(() => buildComparison(params('2020', '2020'), municipalities, snapshot), /dos años distintos/);
  assert.throws(() => buildComparison(params('2022', '2020'), municipalities, snapshot));
  assert.throws(() => buildComparison({ ...params('2020', '2022'), frequency: 'bimestral' }, municipalities, snapshot));
  assert.throws(() => buildComparison(params('2020', '2022', '99999'), municipalities, snapshot));
});

test('todo el estado: suma los 125 municipios y exige que todos sean comparables', () => {
  const result = buildComparison(params('2017', '2025', '15'), municipalities, snapshot);
  assert.equal(result.status, 'completa');
  const sum = period => Object.values(snapshot.municipalRecords).reduce((n, rows) => n + rows.find(r => r.period === period).forestHa, 0);
  assert.ok(Math.abs(result.rows.at(-1).initialHa - sum('2017')) < 1e-6);
  const partial = withRecords('15001', rows => rows.filter(r => r.period !== '2017'));
  const missing = buildComparison(params('2017', '2025', '15'), municipalities, partial);
  assert.equal(missing.status, 'incompleta'); assert.match(missing.reason, /cartografía incompleta/);
});
