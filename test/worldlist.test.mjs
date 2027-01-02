import test from 'node:test';
import assert from 'node:assert/strict';
import { buildWorld } from '../builder/lib/world.mjs';
import { readList } from '../builder/adapters/youtube.mjs';

test('world list: only streams outside India, the picks first and in order', () => {
  const r = (id, cc, name, src = 'youtube') => ({ id, src, cc, name, views: [] });
  const out = buildWorld([r('yt:a', 'IN', 'A'), r('yt:z', 'JP', 'Zoo'), r('yt:b', '', 'Wall'), r('yt:p2', 'FR', 'Paris'), r('yt:p1', 'JP', 'Shibuya'), r('ca:1', 'US', 'Road', 'caltrans')],
    { 'yt:p1': { at: 5000, ok: true, live: true } }, [{ id: 'yt:p2', pick: 2 }, { id: 'yt:p1', pick: 1 }]);
  assert.deepEqual(out.map((c) => c.id), ['yt:p1', 'yt:p2', 'yt:b', 'yt:z']);
  assert.deepEqual(out[0].check, { at: 5, ok: true, live: true });
});

test('youtube.json: picks are 1, 2, 3… without a gap, and every place abroad says its time zone', () => {
  const list = readList(), picks = list.filter((e) => e.pick).map((e) => e.pick).sort((a, b) => a - b);
  assert.deepEqual(picks, picks.map((_, i) => i + 1));
  for (const e of list.filter((x) => x.cc !== 'IN')) assert.doesNotThrow(() => new Intl.DateTimeFormat('en', { timeZone: e.tz }), e.id);
});
