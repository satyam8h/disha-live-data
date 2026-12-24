import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { buildAlerts, kindOf } from './alerts.mjs';

test('road alerts: kinds, squares and counts; other things and doubles are left out', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'alerts-'));
  const f = (id, tags, coordinates, type = 'Point') => JSON.stringify({ type: 'Feature', id, geometry: { type, coordinates }, properties: tags });
  const ring = [[77.2, 28.6], [77.2002, 28.6], [77.2002, 28.6002], [77.2, 28.6]];
  fs.writeFileSync(path.join(dir, 'in'), [
    f('n1', { railway: 'level_crossing' }, [77.12345, 28.54321]), f('n2', { traffic_calming: 'hump' }, [77.2, 28.6]),
    f('n3', { traffic_calming: 'rumble_strip' }, [77.2, 28.6]), f('n4', { traffic_calming: 'island' }, [77.2, 28.6]),
    f('w5', { barrier: 'toll_booth' }, ring, 'LineString'), f('a10', { barrier: 'toll_booth' }, [[ring]], 'MultiPolygon'),
    f('w6', { traffic_calming: 'bump' }, ring, 'LineString'), f('n7', { railway: 'level_crossing' }, [73.4, 18.7]),
  ].join('\n'));
  const out = path.join(dir, 'v1');
  const r = await buildAlerts(path.join(dir, 'in'), out);
  assert.deepEqual(r.counts, { x: 2, t: 1, b: 1, r: 1 });
  const index = JSON.parse(fs.readFileSync(path.join(out, 'index.json')));
  assert.deepEqual([index.v, index.size, index.squares], [1, 0.5, '146_37 154_57']);
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(out, '154_57.json'))), { x: [2854321, 7712345], t: [2860010, 7720010], b: [2860000, 7720000], r: [2860000, 7720000] });
  await assert.rejects(buildAlerts(path.join(dir, 'in'), out, { least: { x: 3 } }), /Only 2/);
  assert.equal(kindOf('n1', { barrier: 'gate' }), null);
});
