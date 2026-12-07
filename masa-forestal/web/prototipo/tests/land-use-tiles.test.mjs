import test from 'node:test';
import assert from 'node:assert/strict';
import { tilesForBounds } from '../dist/domain.js';
import { createApiClient, ServiceError } from '../dist/api-client.js';

test('teselas que cubren Valle de Bravo, con límites geográficos correctos', () => {
  const bounds = [-100.25, 19.05, -99.95, 19.32];
  const tiles = tilesForBounds(bounds);
  assert.ok(tiles.length > 1 && tiles.length <= 64);
  const z = tiles[0].z; assert.ok(z >= 9 && z <= 13);
  assert.ok(tiles.every(t => t.z === z));
  assert.ok(Math.min(...tiles.map(t => t.west)) <= bounds[0] && Math.max(...tiles.map(t => t.east)) >= bounds[2]);
  assert.ok(Math.max(...tiles.map(t => t.north)) >= bounds[3] && Math.min(...tiles.map(t => t.south)) <= bounds[1]);
  for (const t of tiles) { assert.ok(t.east > t.west && t.north > t.south); assert.ok(Math.abs(t.east - t.west - 360 / 2 ** z) < 1e-9); }
  const z10 = tilesForBounds(bounds, { minZoom: 10, maxZoom: 10 });
  assert.ok(z10.some(t => t.x === 227 && t.y === 456));
});

test('limita el número de teselas bajando el zoom', () => {
  const tiles = tilesForBounds([-100.6, 18.4, -98.6, 20.3], { across: 40, maxTiles: 30 });
  assert.ok(tiles.length <= 30);
});

test('cliente: plantilla de teselas válida o error', async () => {
  const good = 'https://earthengine.googleapis.com/v1/projects/mapbiomas/maps/abc-123/tiles/{z}/{x}/{y}';
  const fetcher = body => async url => { assert.match(url, /^\/api\/uso-suelo\?municipality=15110&year=2025$/); return { ok: true, json: async () => body }; };
  const ok = await createApiClient({ fetcher: fetcher({ tiles: good }) }).landUseTiles('15110', '2025');
  assert.equal(ok.tiles, good);
  await assert.rejects(createApiClient({ fetcher: fetcher({ tiles: 'https://evil.example.com/{z}/{x}/{y}' }) }).landUseTiles('15110', '2025'), ServiceError);
});
