import test from 'node:test';
import assert from 'node:assert/strict';
import { parsePathRings, landUseBands } from '../dist/domain.js';

const area = (rings, y0, y1, steps = 4000) => { // área del polígono entre y0 y y1, por muestreo fino
  let total = 0; const dy = (y1 - y0) / steps;
  for (let i = 0; i < steps; i++) {
    const y = y0 + (i + .5) * dy, xs = [];
    for (const r of rings) for (let k = 0; k < r.length; k++) { const [a, b] = [r[k], r[(k + 1) % r.length]]; if ((a[1] <= y) !== (b[1] <= y)) xs.push(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])); }
    xs.sort((p, q) => p - q); for (let k = 0; k + 1 < xs.length; k += 2) total += (xs[k + 1] - xs[k]) * dy;
  }
  return total;
};

test('lee los anillos de una ruta SVG con huecos', () => {
  const rings = parsePathRings('M0.00,0.00 L10.00,0.00 L10.00,10.00 L0.00,10.00Z M2.00,2.00 L4.00,2.00 L4.00,4.00Z');
  assert.equal(rings.length, 2); assert.deepEqual(rings[0][2], [10, 10]);
});

test('cuadrado: franjas con altura proporcional a cada uso', () => {
  const rings = parsePathRings('M0,0 L100,0 L100,100 L0,100Z');
  const bands = landUseBands(rings, [{ name: 'A', ha: 60 }, { name: 'B', ha: 30 }, { name: 'C', ha: 0 }, { name: 'D', ha: 10 }]);
  assert.deepEqual(bands.map(b => b.name), ['A', 'B', 'D']);
  assert.ok(Math.abs(bands[0].y1 - 60) < .5 && Math.abs(bands[1].y1 - 90) < .5);
  assert.equal(bands[0].y0, 0); assert.equal(bands.at(-1).y1, 100);
});

test('triángulo: el área de cada franja dentro del polígono es proporcional', () => {
  const rings = parsePathRings('M50,0 L100,100 L0,100Z');
  const parts = [{ name: 'Bosque', ha: 70 }, { name: 'Agropecuario', ha: 20 }, { name: 'Urbano', ha: 10 }];
  const bands = landUseBands(rings, parts), total = area(rings, 0, 100);
  for (const [i, b] of bands.entries()) assert.ok(Math.abs(area(rings, b.y0, b.y1) / total - parts[i].ha / 100) < .01, b.name);
});

test('sin superficie o sin polígono no hay franjas', () => {
  assert.deepEqual(landUseBands(parsePathRings('M0,0 L1,0 L1,1Z'), [{ name: 'A', ha: 0 }]), []);
  assert.deepEqual(landUseBands([], [{ name: 'A', ha: 1 }]), []);
});
