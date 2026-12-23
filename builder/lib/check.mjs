// Checking that a camera really works, from the build machine, the way the app will load it:
// - a photo or clip: the file answers 200, is an image or video, and how old it is
// - a live stream (HLS): the playlist answers, has video segments, is still going (no end
//   marker), its newest segment answers, and whether the app may read it (CORS, which hls.js
//   needs; phones that play HLS themselves do not)
// Only a sample is checked each build (the oldest checks first), so no provider gets a burst.
// A check is a fact about one moment and the app always shows when it was made.

import { peek, textWithHeaders, pool } from './net.mjs';

const MAGIC = [
  { type: 'image', test: (b) => b[0] === 0xff && b[1] === 0xd8 },                       // JPEG
  { type: 'image', test: (b) => b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e },      // PNG
  { type: 'image', test: (b) => b.toString('latin1', 0, 4) === 'RIFF' },               // WebP
  { type: 'image', test: (b) => b.toString('latin1', 0, 3) === 'GIF' },
  { type: 'video', test: (b) => b.toString('latin1', 4, 8) === 'ftyp' },               // MP4
  { type: 'video', test: (b) => b[0] === 0x47 },                                        // MPEG-TS
];

export function sniff(buf) {
  if (!buf || buf.length < 4) return '';
  const m = MAGIC.find((x) => x.test(buf));
  return m ? m.type : '';
}

export function parsePlaylist(text, base) {
  const lines = String(text || '').split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  if (lines[0] !== '#EXTM3U') return { valid: false, variants: [], segments: [], ended: false, pdt: null };
  const variants = [], segments = [];
  let ended = false, pdt = null, target = null;
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (l.startsWith('#EXT-X-STREAM-INF')) {
      const uri = lines[i + 1];
      if (uri && !uri.startsWith('#')) { variants.push(new URL(uri, base).toString()); i++; }
    } else if (l.startsWith('#EXT-X-ENDLIST')) ended = true;
    else if (l.startsWith('#EXT-X-PROGRAM-DATE-TIME:')) pdt = Date.parse(l.slice('#EXT-X-PROGRAM-DATE-TIME:'.length)) || pdt;
    else if (l.startsWith('#EXT-X-TARGETDURATION:')) target = Number(l.slice('#EXT-X-TARGETDURATION:'.length));
    else if (!l.startsWith('#')) segments.push(new URL(l, base).toString());
  }
  return { valid: true, variants, segments, ended, pdt, target };
}

const ageOf = (now, then) => (now && then ? Math.max(0, Math.round((now - then) / 1000)) : null);

/**
 * Some answers say nothing about the camera, only about our check: a server that refuses it (403,
 * 429: rate limits, or a block on the build servers) or a connection that never opens. Those
 * checks are "inconclusive" (ok: null): the camera counts as not checked, never as broken.
 */
export const refusedStatus = (status) => status === 403 || status === 429;
export function inconclusive(now, why) { return { at: now, ok: null, why }; }
const netWhy = (e) => (e.code === 'timeout' ? null : 'could not reach the server');

/**
 * Picture servers that answer phones but give the build machine a web page instead of the photo.
 * They are not asked again and again: their cameras count as not checked.
 */
const NOT_ASKED = new Set(['webcams.transport.nsw.gov.au']);
const NOT_ASKED_WHY = 'its server does not answer our checks';
export const notAsked = (rec) => { const v = rec.views[0] || {}; const u = v.hls || v.vid || v.img; return !!u && NOT_ASKED.has(new URL(u).hostname); };

/** Older checks, kept between builds, read with today's rules. */
export function reclassify(c, id = '') {
  if (c && c.ok === false && id.startsWith('nsw:') && /text\/html/.test(c.why || '')) return inconclusive(c.at, NOT_ASKED_WHY);
  if (!c || c.ok !== false) return c;
  if (/^((stream |video segment )?HTTP (403|429)|fetch failed|could not reach)/.test(c.why || '')) {
    const { live, cors, age, ...rest } = c;
    return { ...rest, ok: null, why: `inconclusive: ${c.why}` };
  }
  return c;
}

export async function checkFile(url, want, now = Date.now()) {
  try {
    const p = await peek(url, { bytes: 16 });
    if (refusedStatus(p.status)) return inconclusive(now, `refused our check (HTTP ${p.status})`);
    if (!p.ok) return { at: now, ok: false, why: `HTTP ${p.status}` };
    const kind = p.type.startsWith('image/') ? 'image' : p.type.startsWith('video/') ? 'video' : sniff(p.head);
    if (kind !== want && sniff(p.head) !== want) return { at: now, ok: false, why: `not ${want === 'image' ? 'an image' : 'a video'} (${p.type || 'unknown type'})` };
    if (p.read !== undefined && p.read < 4) return { at: now, ok: false, why: 'empty file' };
    return { at: now, ok: true, age: ageOf(p.date || now, p.lastModified), size: p.length };
  } catch (e) {
    return netWhy(e) ? inconclusive(now, netWhy(e)) : { at: now, ok: false, why: 'timed out' };
  }
}

export async function checkHls(url, now = Date.now()) {
  try {
    const a = await textWithHeaders(url);
    if (refusedStatus(a.status)) return inconclusive(now, `refused our check (HTTP ${a.status})`);
    if (!a.ok) return { at: now, ok: false, live: false, why: `HTTP ${a.status}` };
    let pl = parsePlaylist(a.text, a.url);
    if (!pl.valid) return { at: now, ok: false, live: false, why: 'not a playlist' };
    let cors = a.cors;
    if (pl.variants.length) {
      const b = await textWithHeaders(pl.variants[0]);
      if (refusedStatus(b.status)) return inconclusive(now, `refused our check (HTTP ${b.status})`);
      if (!b.ok) return { at: now, ok: false, live: false, why: `stream HTTP ${b.status}` };
      pl = parsePlaylist(b.text, b.url);
      cors = cors && b.cors;
      if (!pl.valid) return { at: now, ok: false, live: false, why: 'stream is not a playlist' };
    }
    if (!pl.segments.length) return { at: now, ok: false, live: false, why: 'no video in the stream' };
    const seg = await peek(pl.segments[pl.segments.length - 1], { bytes: 8 });
    if (refusedStatus(seg.status)) return inconclusive(now, `refused our check (HTTP ${seg.status})`);
    if (!seg.ok) return { at: now, ok: false, live: !pl.ended, why: `video segment HTTP ${seg.status}` };
    cors = cors && seg.cors;
    return { at: now, ok: true, live: !pl.ended, cors, age: ageOf(a.date || now, pl.pdt) };
  } catch (e) {
    return netWhy(e) ? inconclusive(now, netWhy(e)) : { at: now, ok: false, live: false, why: 'timed out' };
  }
}

/**
 * Check the first feed of a camera. A camera with a stream and a photo gets both checked, so the
 * app can fall back to the photo when the stream is down. YouTube entries are checked by their
 * adapter instead.
 */
export async function checkRecord(rec, now = Date.now()) {
  if (notAsked(rec)) return inconclusive(now, NOT_ASKED_WHY);
  const v = rec.views[0] || {};
  if (v.hls) {
    const s = await checkHls(v.hls, now);
    if (v.img) {
      const p = await checkFile(v.img, 'image', now);
      s.photo = { ok: p.ok, ...(Number.isFinite(p.age) ? { age: p.age } : {}), ...(p.why ? { why: p.why } : {}) };
    }
    return s;
  }
  if (v.vid) return checkFile(v.vid, 'video', now);
  if (v.img) return checkFile(v.img, 'image', now);
  return Promise.resolve(null);
}

/**
 * Which cameras to check this build: per source, those never checked first, then the oldest
 * checks, up to `budget` each. `full` checks everything (run by hand, for a report).
 */
export function pickForCheck(records, prev, { budget = 250, full = false, skip = new Set(['youtube']) } = {}) {
  const bySrc = new Map();
  for (const r of records) {
    if (skip.has(r.src)) continue;
    const v = r.views[0];
    if (!v || !(v.hls || v.vid || v.img)) continue;
    if (!bySrc.has(r.src)) bySrc.set(r.src, []);
    bySrc.get(r.src).push(r);
  }
  const lists = [];
  for (const list of bySrc.values()) {
    list.sort((a, b) => (prev[a.id]?.at || 0) - (prev[b.id]?.at || 0) || (a.id < b.id ? -1 : 1));
    lists.push(full ? list : list.slice(0, budget));
  }
  // one from each source in turn, so the checks run on several providers at once
  const out = [];
  for (let i = 0; lists.some((l) => i < l.length); i++) for (const l of lists) if (i < l.length) out.push(l[i]);
  return out;
}

export async function runChecks(records, { now = Date.now(), concurrency = 16, log = () => {} } = {}) {
  const results = {};
  let done = 0;
  await pool(records, concurrency, async (r) => {
    const c = await checkRecord(r, now);
    if (c) results[r.id] = c;
    if (++done % 200 === 0) log(`checked ${done}/${records.length}`);
  });
  return results;
}
