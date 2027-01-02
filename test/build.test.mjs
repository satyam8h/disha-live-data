// The whole build against fake providers: lists in, tiles, index, report and page out.

import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import * as fx from './fixtures.mjs';
import { build } from '../builder/run.mjs';
import { readList } from '../builder/adapters/youtube.mjs';
import { readPages } from '../builder/adapters/pages.mjs';

const PAGES = readPages('aqiin');

function fakeFetch(overrides = {}) {
  const seen = [];
  const f = async (url, init = {}) => {
    seen.push({ url, headers: init.headers || {} });
    const u = new URL(url);
    const body = (b, type, status = 200, extra = {}) => new Response(b, { status, headers: { 'content-type': type, date: new Date('2026-12-20T17:00:00Z').toUTCString(), ...extra } });
    const json = (o) => body(JSON.stringify(o), 'application/json');
    if (overrides[url]) return overrides[url]();
    if (u.host === 'tie.digitraffic.fi') return json(u.pathname.endsWith('/data') ? fx.FINTRAFFIC_DATA : fx.FINTRAFFIC_LIST);
    if (u.host === 'api.tfl.gov.uk') return json(fx.TFL_LIST);
    if (u.host === 'cwwp2.dot.ca.gov' && u.pathname.endsWith('.json')) return json(u.pathname.includes('/d7/') ? fx.CALTRANS_D7 : { data: [] });
    if (u.host === 'static.data.gov.hk') return body(fx.HK_XML, 'application/xml');
    if (u.host === 'www.drivebc.ca' && u.pathname.startsWith('/api/')) return json(fx.DRIVEBC_LIST);
    if (u.host === 'www.youtube.com' && u.pathname === '/oembed') return json({ title: 'Live', author_name: 'Shree Kashi Vishwanath Mandir Trust' });
    if (u.pathname.endsWith('playlist.m3u8')) return body(fx.MASTER, 'application/vnd.apple.mpegurl', 200, { 'access-control-allow-origin': '*' });
    if (u.pathname.endsWith('chunklist_w123.m3u8')) return body(fx.MEDIA_LIVE, 'application/vnd.apple.mpegurl', 200, { 'access-control-allow-origin': '*' });
    if (u.pathname.endsWith('.ts')) return body(fx.TS, 'video/mp2t', 200, { 'access-control-allow-origin': '*' });
    if (u.pathname.endsWith('.mp4')) return body(fx.MP4, 'video/mp4', 200, { 'last-modified': new Date('2026-12-20T16:58:00Z').toUTCString() });
    if (/\.jpe?g$/i.test(u.pathname)) {
      if (u.pathname.includes('H210F')) return body('<html>down</html>', 'text/html', 503);
      if (u.pathname.includes('C0155500')) return body('<html>slow down</html>', 'text/html', 429);
      return body(fx.JPEG, 'image/jpeg', 200, { 'last-modified': new Date(u.host === 'www.drivebc.ca' ? '2026-12-20T12:00:00Z' : '2026-12-20T16:55:00Z').toUTCString() });
    }
    return body('not found', 'text/plain', 404);
  };
  f.seen = seen;
  return f;
}

async function withFetch(fake, fn) {
  const real = globalThis.fetch;
  globalThis.fetch = fake;
  try { return await fn(); } finally { globalThis.fetch = real; }
}

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'dl-'));

test('build: tiles, index, report and page from every source, with checks', async () => {
  const out = tmp(), carry = tmp();
  const fake = fakeFetch();
  const { report } = await withFetch(fake, () => build({ OUT_DIR: out, CARRY_DIR: carry, FULL_CHECK: '1' }));

  const index = JSON.parse(fs.readFileSync(path.join(out, 'v1/index.json'), 'utf8'));
  assert.equal(index.version, 1);
  assert.equal(index.total, 2 + 1 + 2 + 2 + 1 + readList().length + PAGES.length); // fi, tfl, caltrans, hk, bc, youtube, aqi.in
  assert.ok(index.cells['65_28'], 'Varanasi square');
  assert.equal(index.sources.on511, undefined, 'a source that published nothing has no credit line');
  assert.ok(index.sources.fintraffic.credit);
  assert.equal(index.sources.fintraffic.key, undefined);

  for (const key of Object.keys(index.cells)) {
    const tile = JSON.parse(fs.readFileSync(path.join(out, `v1/tiles/${key}.json`), 'utf8'));
    assert.equal(tile.cameras.length, index.cells[key].n);
  }

  const t = report.totals;
  assert.equal(t.uniqueCameras, 8 + readList().length + PAGES.length);
  assert.equal(t.verified.live, 1, 'the Caltrans stream');
  assert.equal(t.verified.liveAlsoPlayableWithHlsJs, 1);
  assert.equal(t.verified.liveWithWorkingPhoto, 1);
  assert.equal(t.verified.clip, 1, 'the TfL clip');
  assert.equal(t.verified.photo, 1 + 1 + 1, 'one Finnish, one Hong Kong, one Caltrans still');
  assert.equal(t.failing, 1, 'the Hong Kong camera answering 503');
  assert.equal(t.stale, 1, 'the DriveBC photo five hours old');
  assert.equal(t.untested, 1 + readList().length, 'the YouTube streams (live needs the API key) and the Finnish camera whose server refused the check (429)');
  assert.equal(t.providerOff, 1 + 1 + 1 + 1, 'fi removed, tfl unavailable, caltrans out of service, bc off');
  assert.deepEqual(t.countries, [...new Set(['CA', 'FI', 'GB', 'HK', 'IN', 'US', ...readList().map((e) => e.cc).filter(Boolean)])].sort());
  assert.equal(t.india, readList().filter((e) => e.cc === 'IN').length + PAGES.length);
  const on = report.sources.find((s) => s.id === 'on511');
  assert.equal(on.status, 'needs key');
  assert.match(fs.readFileSync(path.join(out, 'index.html'), 'utf8'), /Disha Live camera catalogue/);

  // every request said who we are; Digitraffic got its own header
  assert.ok(fake.seen.every((r) => /DishaLive/.test(r.headers['user-agent'])));
  assert.ok(fake.seen.filter((r) => r.url.includes('digitraffic')).every((r) => r.headers['digitraffic-user']));
});

test('build: a refused check does not replace a real answer from the last two days', async () => {
  const out = tmp(), carry = tmp();
  await withFetch(fakeFetch(), () => build({ OUT_DIR: out, CARRY_DIR: carry, FULL_CHECK: '1' }));
  const before = JSON.parse(fs.readFileSync(path.join(carry, 'status.json'), 'utf8'))['fi:C01503'];
  assert.equal(before.ok, true);
  const refuse = { 'https://weathercam.digitraffic.fi/C0150301.jpg': () => new Response('no', { status: 403 }) };
  await withFetch(fakeFetch(refuse), () => build({ OUT_DIR: out, CARRY_DIR: carry, FULL_CHECK: '1' }));
  const after = JSON.parse(fs.readFileSync(path.join(carry, 'status.json'), 'utf8'))['fi:C01503'];
  assert.deepEqual(after, before);
});

test('build: a source that fails falls back to its last list, and checks carry over', async () => {
  const out = tmp(), carry = tmp();
  await withFetch(fakeFetch(), () => build({ OUT_DIR: out, CARRY_DIR: carry, CHECK_BUDGET: '1' }));
  const first = JSON.parse(fs.readFileSync(path.join(carry, 'status.json'), 'utf8'));
  const down = { 'https://api.tfl.gov.uk/Place/Type/JamCam': () => new Response('down', { status: 503 }) };
  const { report } = await withFetch(fakeFetch(down), () => build({ OUT_DIR: out, CARRY_DIR: carry, CHECK_BUDGET: '1' }));
  const tflSrc = report.sources.find((s) => s.id === 'tfl');
  assert.equal(tflSrc.status, 'stale list');
  assert.equal(tflSrc.published, 1);
  const second = JSON.parse(fs.readFileSync(path.join(carry, 'status.json'), 'utf8'));
  assert.ok(Object.keys(second).length > Object.keys(first).length, 'the second build checked other cameras and kept the first ones');
});

test('link-only cameras: a pin and the owner’s page, never a picture or a check, and honest about the position', async () => {
  const out = tmp(), carry = tmp();
  const fake = fakeFetch();
  const { kept, status } = await withFetch(fake, () => build({ OUT_DIR: out, CARRY_DIR: carry, FULL_CHECK: '1' }));
  const pins = kept.filter((r) => r.src === 'aqiin');
  assert.equal(pins.length, PAGES.length);
  assert.equal(new Set(PAGES.map((e) => e.page)).size, PAGES.length);
  for (const r of pins) {
    assert.equal(r.kind, 'page');
    assert.deepEqual(r.views, []);
    assert.equal(r.by, undefined, 'the app reads "by" as a YouTube channel');
    assert.match(r.page, /^https:\/\/www\.aqi\.in\/in\/live-camera\/india\//);
    assert.ok(!status[r.id], 'never claimed as checked');
    assert.ok(r.lat > 6 && r.lat < 37.5 && r.lon > 68 && r.lon < 97.5, `${r.id} is in India`);
  }
  for (const e of PAGES) assert.match(e.about, e.placed === 'city' ? /middle of the city$/ : /pin is approximate$/);
  assert.ok(pins.every((r) => /(middle of the city|approximate)$/.test(r.about)), 'the note on the position is not cut off');
  assert.ok(!fake.seen.some((r) => r.url.includes('aqi.in')), 'the build never asks AQI.in for anything');
});
