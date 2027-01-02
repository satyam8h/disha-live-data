import test from 'node:test';
import assert from 'node:assert/strict';
import { refresh, apply, fits } from '../finder/refresh.mjs';
import { readList } from '../builder/adapters/youtube.mjs';

const CH = 'UC' + 'a'.repeat(22);
const vid = (id, title, o = {}) => ({ id, snippet: { channelId: o.channel || CH, title, liveBroadcastContent: o.state || 'live' }, status: { embeddable: o.embed !== false }, liveStreamingDetails: { actualStartTime: o.at || '2027-01-01T00:00:00Z' } });
const world = (all, asked = []) => async (what, p) => {
  asked.push(what);
  if (what === 'playlistItems') return { items: all.filter((v) => v.snippet.channelId === CH).map((v) => ({ contentDetails: { videoId: v.id } })) };
  const ids = p.id.split(',');
  return { items: all.filter((v) => ids.includes(v.id)) };
};
const s = (id, video, match) => ({ id, channel: CH, video, match });

test('refresh: a stream that is still live is left alone, without reading the channel', async () => {
  const asked = [];
  const r = await refresh([s('yt:a', 'AAAAAAAAAAA', ['bridge'])], world([vid('AAAAAAAAAAA', 'The Bridge')], asked));
  assert.deepEqual([r.changes.length, r.off.length, asked], [0, 0, ['videos']]);
});

test('refresh: finds the new address by title, the newest one that may be embedded', async () => {
  const all = [vid('AAAAAAAAAAA', 'Bridge', { state: 'none' }), vid('BBBBBBBBBBB', 'Bridge'), vid('CCCCCCCCCCC', 'Bridge', { at: '2027-01-02T00:00:00Z' }), vid('DDDDDDDDDDD', 'Bridge', { at: '2027-01-03T00:00:00Z', embed: false }), vid('EEEEEEEEEEE', 'Beach', { at: '2027-01-04T00:00:00Z' })];
  const r = await refresh([s('yt:a', 'AAAAAAAAAAA', ['bridge']), s('yt:b', 'ZZZZZZZZZZZ', ['harbour'])], world(all));
  assert.deepEqual(r.changes.map((c) => [c.id, c.to]), [['yt:a', 'CCCCCCCCCCC']]);
  assert.deepEqual(r.off, ['yt:b']);
});

test('refresh: an address that now shows another place is replaced', async () => {
  const r = await refresh([s('yt:a', 'AAAAAAAAAAA', ['bridge'])], world([vid('AAAAAAAAAAA', 'Night walk'), vid('BBBBBBBBBBB', 'Bridge')]));
  assert.equal(r.changes[0].to, 'BBBBBBBBBBB');
});

test('apply: changes only that entry', () => {
  const text = JSON.stringify({ streams: [s('yt:a', 'AAAAAAAAAAA', ['x']), s('yt:b', 'AAAAAAAAAAA', ['y'])] }, null, 2);
  const out = JSON.parse(apply(text, [{ id: 'yt:b', from: 'AAAAAAAAAAA', to: 'BBBBBBBBBBB' }]));
  assert.deepEqual(out.streams.map((x) => x.video), ['AAAAAAAAAAA', 'BBBBBBBBBBB']);
  assert.throws(() => apply(text, [{ id: 'yt:a', from: 'nope', to: 'BBBBBBBBBBB' }]));
});

test('youtube.json: ids and videos are not repeated; each match fits the title in the evidence', () => {
  const list = readList(), fixed = list.filter((e) => e.match);
  assert.equal(new Set(list.map((e) => e.id)).size, list.length);
  assert.equal(new Set(fixed.map((e) => e.video)).size, fixed.length);
  for (const e of fixed) assert.ok(fits(e.evidence, e.match), e.id);
});
