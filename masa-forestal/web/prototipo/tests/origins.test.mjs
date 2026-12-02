import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildOrigins } from '../dist/domain.js';
const read = name => JSON.parse(readFileSync(new URL(`../dist/data/${name}`, import.meta.url)));
const snapshot = read('piloto.json'); const municipalities = read('municipios.json').features.map(f => f.properties);
const params = { municipality: '15110', from: '2017', to: '2025' };
// Transiciones reales de MapBiomas para Valle de Bravo 2017→2025, agregadas por clase (consulta del 2 de dic de 2026).
const lossBy = { 15: 199.01831136474766, 19: 374.33460318603636, 24: 53.09769151000964, 25: 2.1134035217285154, 33: 9.047268591308598, 34: 0.16918571166992186, 36: 47.8543105590819 };
const gainBy = { 15: 482.6783014465311, 19: 1030.4027234497116, 24: 4.903665911865234, 25: 1.4370384826660154, 33: 77.5330887878424, 34: 0.7610235229492186, 36: 62.146924908447 };
const real = { transitions: { municipality: '15110', items: [...Object.entries(lossBy).map(([to, ha]) => ({ from: 88, to: Number(to), ha })), ...Object.entries(gainBy).map(([from, ha]) => ({ from: Number(from), to: 88, ha }))] },
  incidents: { available: false, rows: [], invalidRows: 0 } };
const payload = (items, rows = []) => ({ transitions: { municipality: '15110', items }, incidents: { available: true, rows, invalidRows: 0 } });

test('HU-MAF-03-CA-1: cambio, periodo y origen probable por uso de destino', () => {
  const r = buildOrigins(params, municipalities, snapshot, real);
  assert.equal(r.status, 'completa'); assert.equal(r.from, '2017'); assert.equal(r.to, '2025');
  assert.equal(r.losses[0].label, 'Expansión agrícola'); assert.equal(r.losses[0].status, 'probable');
  assert.ok(Math.abs(r.losses[0].ha - (lossBy[19] + lossBy[36])) < 1e-9);
  assert.deepEqual(r.losses.map(l => l.key).sort(), ['agricola', 'agua', 'pastizal', 'sin_vegetacion', 'urbano'].sort());
  assert.equal(r.gains[0].key, 'recuperacion_agropecuaria');
  assert.ok(Math.abs(r.losses.reduce((n, l) => n + l.pct, 0) - 100) < 1e-9);
  assert.ok(Math.abs(r.totals.net - 974.22799206543) < 1e-6);
  const statsNet = r.totals.statsNet; assert.ok(Math.abs(statsNet - 972.5372610151353) < 1e-6);
  assert.ok(r.unexplained && Math.abs(r.unexplained.ha - (statsNet - r.totals.net)) < 1e-9); // ≈ −1.7 ha no explicado
});

test('HU-MAF-03-CA-2: sin información suficiente, no determinado y sin causa inventada', () => {
  const r = buildOrigins(params, municipalities, snapshot, payload([{ from: 88, to: 27, ha: 10 }]));
  assert.equal(r.losses.length, 1); assert.equal(r.losses[0].status, 'no_determinado');
  const none = buildOrigins(params, municipalities, snapshot, payload([]));
  assert.equal(none.losses.length + none.gains.length, 0);
  assert.equal(none.unexplained.status, 'no_determinado'); assert.ok(Math.abs(none.unexplained.ha - none.totals.statsNet) < 1e-9);
});

test('HU-MAF-03-CA-3: varios orígenes posibles o registros contradictorios requieren revisión', () => {
  const multi = buildOrigins(params, municipalities, snapshot, payload([{ from: 88, to: 66, ha: 30 }]));
  assert.equal(multi.losses[0].status, 'requiere_revision');
  assert.deepEqual(multi.losses[0].possibleLabels, ['Incendio', 'Tala', 'Plaga o enfermedad', 'Fenómeno natural']);
  assert.ok(multi.warnings.some(w => /más de un origen/.test(w)));
  const fire = buildOrigins(params, municipalities, snapshot, payload([{ from: 88, to: 66, ha: 30 }], [{ municipality: '15110', year: 2021, origin: 'incendio', areaHa: 25 }]));
  assert.equal(fire.losses[0].status, 'probable'); assert.match(fire.losses[0].label, /incendio registrado/);
  const two = buildOrigins(params, municipalities, snapshot, payload([{ from: 88, to: 66, ha: 30 }], [{ year: 2020, origin: 'incendio' }, { year: 2022, origin: 'tala' }]));
  assert.equal(two.losses[0].status, 'requiere_revision');
  const contra = buildOrigins(params, municipalities, snapshot, payload([{ from: 88, to: 19, ha: 30 }], [{ year: 2021, origin: 'urbanizacion' }]));
  assert.equal(contra.incidents[0].agreement, 'contradice'); assert.ok(contra.warnings.some(w => /no coincide/.test(w)));
  assert.equal(contra.losses[0].status, 'probable');
});

test('sin cambios y validación de rango', () => {
  const same = { ...snapshot, municipalRecords: { ...snapshot.municipalRecords, 15110: snapshot.municipalRecords['15110'].map(r => r.period === '2018' ? { ...snapshot.municipalRecords['15110'].find(x => x.period === '2017'), period: '2018' } : r) },
    records: snapshot.records.map(r => r.period === '2018' ? { ...snapshot.records.find(x => x.period === '2017'), period: '2018' } : r) };
  assert.equal(buildOrigins({ ...params, to: '2018' }, municipalities, same, payload([])).status, 'sin_cambios');
  assert.throws(() => buildOrigins({ ...params, from: '2025', to: '2017' }, municipalities, snapshot, real));
  assert.throws(() => buildOrigins({ ...params, municipality: '99999' }, municipalities, snapshot, real));
});

test('incendio sin pérdida asociada no contradice; tala o urbanización sin coincidencia sí', () => {
  const r = buildOrigins(params, municipalities, snapshot, payload([{ from: 88, to: 19, ha: 30 }], [{ year: 2021, origin: 'incendio', areaHa: 120 }, { year: 2022, origin: 'urbanizacion' }]));
  assert.deepEqual(r.incidents.map(i => i.agreement), ['sin_perdida_asociada', 'contradice']);
  assert.equal(r.warnings.filter(w => /no coincide/.test(w)).length, 1);
  assert.match(r.warnings.find(w => /no coincide/.test(w)), /Hay 1 registro/);
});

test('todo el estado: los registros se agrupan por año y origen', () => {
  const rows = [{ municipality: '15110', year: 2021, origin: 'incendio', areaHa: 10 }, { municipality: '15063', year: 2021, origin: 'incendio', areaHa: 5 },
    { municipality: '15063', year: 2022, origin: 'incendio', areaHa: null }];
  const r = buildOrigins({ municipality: '15', from: '2017', to: '2025' }, municipalities, snapshot, { transitions: { municipality: '15', items: [] }, incidents: { available: true, rows, invalidRows: 0 } });
  assert.deepEqual(r.incidents.map(i => [i.year, i.areaHa, i.source]), [[2021, 15, '2 municipios'], [2022, null, '1 municipio']]);
});
