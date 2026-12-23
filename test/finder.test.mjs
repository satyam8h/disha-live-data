import { test } from 'node:test';
import assert from 'node:assert/strict';
import { find, planFor, keyShape, markdown, queriesFor, score, QUERIES, SEARCHES_PER_RUN } from '../finder/find.mjs';

const NOW = Date.parse('2026-12-24T07:43:00Z');
const ch = (n) => `UC${String(n).padStart(22, '0')}`;
const vid = (n, title, extra = {}) => ({
  id: `video${String(n).padStart(6, '0')}`,
  snippet: { channelId: ch(n), channelTitle: `Channel ${n}`, title, description: '', liveBroadcastContent: 'live', categoryId: '19', ...extra },
  status: { embeddable: true }, liveStreamingDetails: { actualStartTime: '2026-12-23T01:00:00Z' },
});
const VIDEOS = [
  vid(1, 'Main Road Junction Live CCTV Camera, Kannur'),
  vid(2, 'Mumbai night driving traffic live'),
  vid(3, 'Breaking news live from Delhi road'),
  vid(4, 'Street live camera Tokyo Japan'),
  vid(5, 'Market road live camera', { liveBroadcastContent: 'none' }),
  vid(6, 'Beach live camera Goa'),
  vid(8, 'Street live camera Seoul 24/7'),
  vid(10, 'Village road live camera'),
  vid(7, 'Highway live camera, already listed'),
];
function api(calls = []) {
  return async (url, opts) => {
    calls.push({ url, opts });
    const u = new URL(url);
    if (u.pathname.endsWith('/search')) return { items: VIDEOS.map((v) => ({ id: { videoId: v.id }, snippet: { channelId: v.snippet.channelId } })) };
    if (u.pathname.endsWith('/channels')) return { items: [{ id: ch(10), snippet: { country: 'IN' } }] };
    const ids = u.searchParams.get('id').split(',');
    return { items: VIDEOS.filter((v) => ids.includes(v.id)) };
  };
}
const quiet = { log: () => {} };

test('finder: keeps fixed cameras in India, drops news, drives, other countries, ended and listed ones', async () => {
  const calls = [];
  const r = await find({ key: 'SECRET', now: NOW, get: api(calls), listed: [ch(7)], ...quiet });
  assert.deepEqual(r.found.map((c) => c.channel).sort(), [ch(1), ch(6), ch(10)]);
  assert.equal(calls.filter((c) => c.url.includes('/search')).length, SEARCHES_PER_RUN);
  assert.ok(calls.every((c) => !c.url.includes('SECRET')), 'the key is never in an address');
  assert.ok(calls.every((c) => c.opts.headers['x-goog-api-key'] === 'SECRET'));
  assert.ok(!JSON.stringify(r).includes('SECRET'));
});

test('finder: counts how often a stream was seen, forgets old ones, and never lists a rejected channel again', async () => {
  const a = await find({ key: 'k', now: NOW, get: api(), ...quiet });
  const later = NOW + 6 * 3600 * 1000;
  const old = { channel: ch(9), name: 'x', title: 'x', video: 'x', score: 9, first: '2026-10-01T00:00:00Z', last: '2026-10-02T00:00:00Z', times: 3, india: true };
  const b = await find({ key: 'k', now: later, get: api(), seen: [...a.found, old], rejected: [ch(6)], ...quiet });
  const one = b.found.find((c) => c.channel === ch(1));
  assert.equal(one.times, 2);
  assert.equal(one.first, new Date(NOW).toISOString());
  assert.ok(!b.found.some((c) => [ch(6), ch(9)].includes(c.channel)));
});

test('finder: stops at the day’s limit instead of asking again and again', async () => {
  let n = 0;
  const get = async () => { n++; throw Object.assign(new Error('HTTP 403'), { status: 403 }); };
  await assert.rejects(find({ key: 'k', now: NOW, get, ...quiet }), /quota/);
  assert.equal(n, 1);
});

test('finder: every search comes up within a day, and a day stays well under the limit', () => {
  const day = [0, 6, 12, 18].flatMap((h) => queriesFor(NOW + h * 3600 * 1000));
  assert.equal(new Set(day).size, QUERIES.length);
  assert.ok(day.length <= 40);
});

test('finder: titles cannot break the page', () => {
  const at = new Date(NOW).toISOString();
  const md = markdown([{ score: 5, live: true, title: 'A | [x](http://bad) <b> @someone', name: 'N', video: 'v', channel: 'c', times: 1, last: at }], at);
  const row = md.trim().split('\n').at(-1);
  assert.equal(row.split('|').length, 8);
  assert.ok(!row.includes('<b>') && !row.includes('](http://bad)') && !row.includes('@'));
  assert.ok(score({ ...VIDEOS[0], now: NOW }) > score({ ...VIDEOS[2], now: NOW }));
});

test('finder: says what is wrong with a pasted key without showing it', () => {
  const good = `AIza${'x'.repeat(35)}`;
  assert.match(keyShape(good), /has the shape/);
  assert.match(keyShape(`key=${good}`), /something extra/);
  assert.match(keyShape(good.slice(0, 20)), /too short/);
  assert.match(keyShape('API key 1'), /name of the key/);
  for (const k of [good, `key=${good}`, good.slice(0, 20), 'zzzzqqqq']) assert.ok(!keyShape(k).includes(k));
});

test('finder: also finds cameras that are off right now, and a large round stays within the day', () => {
  const D = 24 * 3600 * 1000;
  assert.notEqual(planFor(NOW)[0].ended, planFor(NOW + D)[0].ended);
  assert.ok(planFor(NOW, true).length <= 50);
});
