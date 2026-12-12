import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildComposition, landUseCategories, speciesGenera, LAND_USE_CATEGORIES } from '../dist/domain.js';
const snapshot = JSON.parse(readFileSync(new URL('../dist/data/piloto.json', import.meta.url)));
const catalog = JSON.parse(readFileSync(new URL('../dist/data/especies.json', import.meta.url)));
const geo = JSON.parse(readFileSync(new URL('../dist/data/municipios.json', import.meta.url)));
const municipalities = geo.features.map(f => f.properties);

test('Uso de suelo por categorías: cada clase MapBiomas pertenece a una sola categoría', () => {
  const codes = LAND_USE_CATEGORIES.flatMap(c => c.codes);
  assert.equal(new Set(codes).size, codes.length);
  assert.deepEqual([...codes].sort((a, b) => a - b), snapshot.landUseLegend.map(c => c.code).sort((a, b) => a - b));
  assert.equal(new Set(LAND_USE_CATEGORIES.map(c => c.color)).size, LAND_USE_CATEGORIES.length);
});

test('Uso de suelo por categorías: suman el 100 % y separan agrícola de ganadero', () => {
  const landUse = buildComposition({ municipality: '15110', year: '2024' }, municipalities, snapshot, catalog).landUse;
  const cats = landUseCategories(landUse);
  assert.equal(cats.length, LAND_USE_CATEGORIES.length);
  assert.ok(Math.abs(cats.reduce((n, c) => n + c.territoryPct, 0) - 100 * landUse.totalHa / landUse.areaHa) < 1e-6);
  const forest = landUse.groups.find(g => g.code === 1).ha;
  const plantation = landUse.groups.flatMap(g => g.classes).find(c => c.code === 9)?.ha || 0;
  assert.ok(Math.abs(cats.find(c => c.key === 'forestal').ha - (forest + plantation)) < 1e-6);
  assert.ok(cats.find(c => c.key === 'ganadero').classes.every(n => /Pastizal/.test(n)));
  assert.deepEqual(landUseCategories(null), []);
});

test('Especies: géneros del INFyS por municipio y para todo el estado', () => {
  const vb = speciesGenera(catalog, '15110');
  assert.ok(vb.length > 0 && vb.length <= 6);
  assert.equal(vb[0].name, 'Pinus');
  assert.ok(vb.every(g => !/^zz/i.test(g.name)));
  const state = speciesGenera(catalog, '15', 10);
  assert.ok(state.reduce((n, g) => n + g.pct, 0) <= 100.0001);
  assert.deepEqual(speciesGenera(null, '15110'), []);
});
