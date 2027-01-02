// Cities that publish their own traffic cameras as open data: Austin (Texas), Toronto and Calgary.
// Photos at fixed addresses, a new one every minute or few. One list per city per build, no keys.

const KEEP = /^(NE|NW|SE|SW|NB|SB|EB|WB|IH|US|TX|FM|RM|HOV|HEB|UT)$/;

/** "THE QUEENSWAY" -> "The Queensway"; a word that already has small letters is left alone. */
export function titleCase(s) {
  const t = String(s || '').replace(/\s+/g, ' ').trim();
  return t
    .replace(/(?<=\d)(ST|ND|RD|TH)\b/g, (w) => w.toLowerCase())
    .replace(/(?<!\d)[A-Z][A-Z']+/g, (w) => (KEEP.test(w) ? w : w[0] + w.slice(1).toLowerCase()));
}

const camera = (src, prefix, id, region, cc, rest) => ({ id: `${prefix}:${id}`, src, region, cc, cat: 'road', prov: { on: true }, ...rest });

export const parsers = {
  austin(rows) {
    const cameras = [], skipped = [];
    for (const r of Array.isArray(rows) ? rows : []) {
      if (!r.camera_id) continue;
      const id = `atx:${r.camera_id}`;
      if (r.camera_status !== 'TURNED_ON') { skipped.push({ id, why: 'provider: camera not turned on' }); continue; }
      if (!r.screenshot_address) { skipped.push({ id, why: 'provider: no picture' }); continue; }
      const [lon, lat] = r.location?.coordinates || [];
      cameras.push(camera('austin', 'atx', r.camera_id, 'Austin, Texas', 'US', { name: titleCase(r.location_name), lat, lon, views: [{ img: r.screenshot_address }] }));
    }
    return { cameras, skipped };
  },
  toronto(json) {
    const cameras = [], skipped = [];
    for (const f of json?.features || []) {
      const p = f.properties || {};
      if (!p.REC_ID) continue;
      if (!p.IMAGEURL) { skipped.push({ id: `tor:${p.REC_ID}`, why: 'provider: no picture' }); continue; }
      const at = f.geometry?.type === 'MultiPoint' ? f.geometry.coordinates?.[0] : f.geometry?.coordinates;
      cameras.push(camera('toronto', 'tor', p.REC_ID, 'Toronto, Ontario', 'CA', { name: [p.MAINROAD, p.CROSSROAD].filter(Boolean).map(titleCase).join(' at '), lat: at?.[1], lon: at?.[0], views: [{ img: p.IMAGEURL.replace(/^http:/, 'https:') }] }));
    }
    return { cameras, skipped };
  },
  calgary(rows) {
    const cameras = [], skipped = [];
    for (const r of Array.isArray(rows) ? rows : []) {
      const url = r.camera_url?.url || '';
      const n = /\/loc(\d+)\.jpe?g/i.exec(url)?.[1];
      if (!n) { skipped.push({ id: `yyc:${r.camera_url?.description || '?'}`, why: 'provider: no picture' }); continue; }
      const [lon, lat] = r.point?.coordinates || [];
      cameras.push(camera('calgary', 'yyc', n, 'Calgary, Alberta', 'CA', { name: r.camera_location, lat, lon, views: [{ img: url.replace(/^http:/, 'https:') }] }));
    }
    return { cameras, skipped };
  },
};

const LISTS = {
  austin: 'https://data.austintexas.gov/resource/b4k4-adkb.json?$limit=5000',
  toronto: 'https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/a3309088-5fd4-4d34-8297-77c8301840ac/resource/4a568300-c7f8-496d-b150-dff6f5dc6d4f/download/traffic-camera-list-4326.geojson',
  calgary: 'https://data.calgary.ca/resource/k7p9-kppz.json?$limit=5000',
};

export const cityOf = (city) => ({
  async fetchCameras({ getJSON }) {
    const out = parsers[city](await getJSON(LISTS[city], { timeout: 60000 }));
    if (!out.cameras.length) throw new Error('the list was empty');
    return out;
  },
});
