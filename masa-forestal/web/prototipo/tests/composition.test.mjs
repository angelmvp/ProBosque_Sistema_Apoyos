import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildComposition, taxonRank } from '../dist/domain.js';
const read = name => JSON.parse(readFileSync(new URL(`../dist/data/${name}`, import.meta.url)));
const snapshot = read('piloto.json'), catalog = read('especies.json');
const withoutSpecies = { ...catalog, speciesSource: { ...catalog.speciesSource, loaded: false },
  municipalities: Object.fromEntries(Object.entries(catalog.municipalities).map(([id, m]) => [id, { ...m, species: [] }])) };
const municipalities = read('municipios.json').features.map(f => f.properties);
const record = (id, year) => snapshot.municipalRecords[id].find(r => r.period === year);
const withSpecies = (id, species) => ({ ...catalog, speciesSource: { ...catalog.speciesSource, loaded: true },
  municipalities: { ...catalog.municipalities, [id]: { ...catalog.municipalities[id], species } } });

test('HU-MAF-04-CA-1: tipos con superficie y proporción, y especies cuando existen', () => {
  const species = [{ name: 'Pinus pseudostrobus', family: 'Pinaceae', trees: 40, sites: 6 }, { name: 'Quercus laurina', family: 'Fagaceae', trees: 12, sites: 3 }];
  const result = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, withSpecies('15110', species));
  const source = record('15110', '2025');
  assert.equal(result.status, 'completa');
  assert.equal(result.totalHa, source.forestHa);
  assert.ok(Math.abs(result.types.reduce((n, t) => n + t.forestPct, 0) - 100) < 1e-9);
  for (const t of result.types) {
    assert.equal(t.ha, source.forestClasses.find(c => c.code === t.code).ha);
    assert.ok(Math.abs(t.territoryPct - 100 * t.ha / source.referenceAreaHa) < 1e-9);
  }
  assert.deepEqual(result.species.map(s => s.name), ['Pinus pseudostrobus', 'Quercus laurina']);
  assert.equal(result.speciesReason, '');
  assert.ok(result.communities.length > 0 && result.sites > 0);
});

test('HU-MAF-04-CA-2: sin especies se informa la limitación y se conservan los tipos', () => {
  const result = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, withoutSpecies);
  assert.equal(result.status, 'completa'); assert.ok(result.types.length > 0);
  assert.deepEqual(result.species, []); assert.match(result.speciesReason, /no permiten identificar especies/);
  const loaded = withSpecies('15110', []);
  assert.match(buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, loaded).speciesReason, /No hay registros de arbolado/);
  const missing = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, null);
  assert.equal(missing.status, 'completa'); assert.match(missing.speciesReason, /No se pudo cargar/);
});

test('HU-MAF-04-CA-3: varias categorías se presentan por separado, sin agrupar', () => {
  const result = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, catalog);
  const present = record('15110', '2025').forestClasses.filter(c => c.ha > 0);
  assert.equal(result.types.length, present.length); assert.ok(result.types.length > 1);
  assert.equal(new Set(result.types.map(t => t.code)).size, result.types.length);
  assert.deepEqual(result.absent, ['Manglar']);
  for (let i = 1; i < result.types.length; i++) assert.ok(result.types[i - 1].ha >= result.types[i].ha);
  const communities = result.communities.map(c => c.code); assert.equal(new Set(communities).size, communities.length);
});

test('año sin clasificación: sin tabla de tipos, con motivo', () => {
  const result = buildComposition({ municipality: '15110', year: '2026' }, municipalities, snapshot, catalog);
  assert.equal(result.status, 'sin_clasificacion'); assert.deepEqual(result.types, []); assert.match(result.reason, /2026/);
  assert.throws(() => buildComposition({ municipality: '15110', year: '2010' }, municipalities, snapshot, catalog));
  assert.throws(() => buildComposition({ municipality: '99999', year: '2025' }, municipalities, snapshot, catalog));
});

test('todo el estado suma tipos y agrega sitios de los 125 municipios', () => {
  const result = buildComposition({ municipality: '15', year: '2025' }, municipalities, snapshot, catalog);
  assert.equal(result.status, 'completa');
  const sum = Object.values(snapshot.municipalRecords).reduce((n, rows) => n + rows.find(r => r.period === '2025').forestHa, 0);
  assert.ok(Math.abs(result.totalHa - sum) < 1e-6);
  assert.equal(result.sites, Object.values(catalog.municipalities).reduce((n, m) => n + m.sites, 0));
});

test('catálogo de composición: 125 municipios y conteos consistentes', () => {
  assert.equal(Object.keys(catalog.municipalities).length, 125);
  for (const m of Object.values(catalog.municipalities)) assert.equal(m.sites, m.communities.reduce((n, c) => n + c.sites, 0));
});

test('uso de suelo: grupos y clases de MapBiomas suman el territorio', () => {
  const result = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, catalog);
  const land = result.landUse, source = record('15110', '2025');
  assert.ok(land);
  assert.ok(Math.abs(land.totalHa - source.referenceAreaHa) < 0.01);
  assert.ok(Math.abs(land.groups.reduce((n, g) => n + g.territoryPct, 0) - 100) < 1e-6);
  const forest = land.groups.find(g => g.code === 1);
  assert.ok(Math.abs(forest.ha - source.forestHa) < 1e-6);
  assert.ok(land.groups.some(g => g.name === 'Agropecuario') && land.groups.some(g => g.name === 'No vegetado'));
  for (const g of land.groups) {
    assert.ok(g.ha > 0); assert.ok(Math.abs(g.classes.reduce((n, c) => n + c.ha, 0) - g.ha) < 1e-6);
    for (let i = 1; i < g.classes.length; i++) assert.ok(g.classes[i - 1].ha >= g.classes[i].ha);
  }
  for (let i = 1; i < land.groups.length; i++) assert.ok(land.groups[i - 1].ha >= land.groups[i].ha);
});

test('uso de suelo estatal y casos sin datos', () => {
  const state = buildComposition({ municipality: '15', year: '2025' }, municipalities, snapshot, catalog).landUse;
  const urban = Object.values(snapshot.municipalRecords).reduce((n, rows) => n + rows.find(r => r.period === '2025').landUseHa['24'], 0);
  assert.ok(Math.abs(state.groups.find(g => g.name === 'No vegetado').classes.find(c => c.code === 24).ha - urban) < 1e-6);
  assert.equal(buildComposition({ municipality: '15110', year: '2026' }, municipalities, snapshot, catalog).landUse, null);
  const noLegend = { ...snapshot, landUseLegend: undefined };
  assert.equal(buildComposition({ municipality: '15110', year: '2025' }, municipalities, noLegend, catalog).landUse, null);
});

test('especies: rango taxonómico y exclusión de no identificados', () => {
  assert.equal(taxonRank('Pinus pseudostrobus'), 'especie'); assert.equal(taxonRank('Pinus'), 'genero');
  assert.equal(taxonRank('Quercus sp.'), 'genero'); assert.equal(taxonRank('ZZ Genero Desconocido'), 'desconocido'); assert.equal(taxonRank(''), 'desconocido');
  const species = [{ name: 'Pinus', family: 'Pinaceae', trees: 70, sites: 5 }, { name: 'ZZ Genero Desconocido', family: 'Zz familia desconocida', trees: 9, sites: 2 },
    { name: 'Quercus laurina', family: 'Fagaceae', trees: 12, sites: 3 }];
  const result = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, withSpecies('15110', species));
  assert.deepEqual(result.species.map(s => [s.name, s.rank]), [['Quercus laurina', 'especie'], ['Pinus', 'genero']]);
  assert.equal(result.unidentifiedTrees, 9);
});

test('datos INFyS cargados: Valle de Bravo tiene especies identificadas', () => {
  if (!catalog.speciesSource.loaded) return;
  const result = buildComposition({ municipality: '15110', year: '2025' }, municipalities, snapshot, catalog);
  assert.ok(result.species.some(s => s.rank === 'especie'));
  assert.ok(result.species.every(s => taxonRank(s.name) !== 'desconocido'));
});
