// Iowa, USA: Iowa DOT's traffic cameras, from its open-data list. Most have a live video stream
// (HLS) as well as a photo; the road weather stations have photos only, often one per direction.
// The list has one row per picture, so rows of one device become one camera with several views.
// Rest-area parking cameras are left out: they look at parked people, not at a road.
// One call per build (two if the list grows past 2000 rows), no key needed.

const LIST = 'https://services.arcgis.com/8lRhdTsQyJpO52F1/arcgis/rest/services/Traffic_Cameras_View/FeatureServer/0/query';
const PAGE = 2000;
export const listUrl = (offset = 0) => `${LIST}?where=1%3D1&outFields=*&orderByFields=FID&f=json&resultRecordCount=${PAGE}&resultOffset=${offset}`;

/** "SC - US 20 @ MM 3.4 (Morningside Ave)" -> "US 20 at mile 3.4 (Morningside Ave)" */
export function cleanName(s) {
  return String(s || '').replace(/^\s*(RWIS|[A-Z]{2,4}|D\d)\s*-\s+/, '').replace(/\s*-\s*[A-Z]\s*$/, '').replace(/\s*@\s*MM\s*/i, ' at mile ').replace(/\s+MM\s+(?=\d)/i, ' at mile ').replace(/\s*\(mini\)/i, '').replace(/\s*@\s*/g, ', ').replace(/\s+/g, ' ').trim();
}

export function parseList(json) {
  const byDevice = new Map(), skipped = [];
  for (const f of json?.features || []) {
    const a = f.attributes || {};
    if (!a.device_id) continue;
    const id = `iowa:${a.device_id}`;
    if (/rest area|parking/i.test(`${a.Type} ${a.FUNCTION}`)) {
      if (!skipped.some((s) => s.id === id)) skipped.push({ id, why: 'not a road: rest-area parking' });
      continue;
    }
    let c = byDevice.get(id);
    if (!c) {
      const weather = a.Type === 'RWIS';
      c = {
        id, src: 'iowa',
        name: cleanName(a.Desc_), about: weather ? 'Road weather station' : '',
        lat: a.latitude, lon: a.longitude, cc: 'US',
        region: !weather && /[a-z]/.test(a.REGION || '') ? `${a.REGION}, Iowa` : 'Iowa',
        cat: 'road', views: [], prov: { on: true },
      };
      byDevice.set(id, c);
    }
    const view = { img: a.ImageURL || '', hls: a.VideoURL || '' };
    if ((view.img || view.hls) && !c.views.some((v) => v.img === view.img && v.hls === view.hls)) c.views.push(view);
  }
  const cameras = [...byDevice.values()];
  for (const c of cameras) {
    c.views.sort((x, y) => (y.hls ? 1 : 0) - (x.hls ? 1 : 0) || (x.img < y.img ? -1 : 1)); // video first
    if (c.views.length > 1) c.views.forEach((v, i) => { v.label = `View ${i + 1}`; });
  }
  return { cameras, skipped };
}

export async function fetchCameras({ getJSON }) {
  const features = [];
  for (let offset = 0; offset < PAGE * 5; offset += PAGE) {
    const r = await getJSON(listUrl(offset), { timeout: 60000 });
    if (r?.error) throw new Error(`the list answered with an error: ${r.error.message || r.error.code}`);
    features.push(...(r?.features || []));
    if (!r?.exceededTransferLimit) break;
  }
  const out = parseList({ features });
  if (!out.cameras.length) throw new Error('the list was empty');
  return out;
}
