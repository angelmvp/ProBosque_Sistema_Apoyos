import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildComparison, buildComposition, compareLandUse, buildFireSummary, fireRadius } from '../dist/domain.js';
const snapshot = JSON.parse(readFileSync(new URL('../dist/data/piloto.json', import.meta.url)));
const geo = JSON.parse(readFileSync(new URL('../dist/data/municipios.json', import.meta.url)));
const municipalities = geo.features.map(f => f.properties);
const landUse = (year, municipality = '15110') => buildComposition({ municipality, year }, municipalities, snapshot, null).landUse;
const comparison = (from = '2017', to = '2024', municipality = '15110') => buildComparison({ municipality, frequency: 'anual', from, to }, municipalities, snapshot);
const fire = (year, areaHa = 10) => ({ year, lat: 19.2, lon: -100.1, areaHa, cause: 'Intencional', vegetation: 'Bosque de Pino', date: `${year}-04-01` });

test('HU-MAF-02: uso de suelo de ambas fechas por clase, con su diferencia', () => {
  const a = landUse('2017'), b = landUse('2024');
  const rows = compareLandUse(a, b);
  assert.ok(rows.length > 0);
  const sum = key => rows.reduce((n, r) => n + r[key], 0);
  assert.ok(Math.abs(sum('fromPct') - 100) < .5 && Math.abs(sum('toPct') - 100) < .5);
  for (const r of rows) assert.ok(Math.abs(r.diffPct - (r.toPct - r.fromPct)) < 1e-9);
  assert.deepEqual(compareLandUse(null, null), []);
});

test('HU-MAF-02: incendios del periodo (después del año inicial) y aviso de cambio grande', () => {
  const result = comparison();
  const total = result.rows.at(-1);
  const summary = buildFireSummary(result, [], { fires: [fire(2017), fire(2020, 30), fire(2024, 5), fire(2025)], missingYears: [] });
  assert.deepEqual(summary.fires.map(f => f.year), [2020, 2024]);
  assert.equal(summary.areaHa, 35);
  assert.deepEqual(summary.byYear, [{ year: 2020, count: 1 }, { year: 2024, count: 1 }]);
  assert.equal(summary.large, Math.abs(total.pct) >= 1);
  assert.match(summary.text, /2 incendios forestales registrados por CONAFOR/);
});

test('HU-MAF-02: un cambio repentino intermedio también cuenta como cambio grande', () => {
  const result = { ...comparison(), rows: [{ total: true, ha: -1, pct: -.1 }] };
  assert.equal(buildFireSummary(result, [], null).large, false);
  const s = buildFireSummary(result, ['2016', '2020'], { fires: [], missingYears: ['2025'] });
  assert.equal(s.large, true); assert.deepEqual(s.sudden, ['2020']);
  assert.match(s.text, /Sin incendios forestales/); assert.match(s.text, /2025/);
});

test('HU-MAF-02: tamaño del marcador acotado', () => {
  assert.equal(fireRadius(0), 3); assert.equal(fireRadius(10000), 11);
  assert.ok(fireRadius(25) > fireRadius(4));
});

test('HU-MAF-02: el aviso separa el cambio de la masa forestal de los incendios (capa opcional)', () => {
  const s = buildFireSummary(comparison(), [], { fires: [fire(2020)], missingYears: [] });
  assert.match(s.changeText, /masa forestal/); assert.doesNotMatch(s.changeText, /CONAFOR/);
  assert.match(s.fireText, /CONAFOR/);
  assert.equal(`${s.changeText}${s.fireText}`, s.text);
});
