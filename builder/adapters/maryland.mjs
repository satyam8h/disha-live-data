// Maryland, USA: the State Highway Administration's CHART cameras. Live video only (HLS), no photos.
// The list gives a page per camera; that page plays the stream at the address built here.
// One call per build, no key needed.

const LIST = 'https://chartexp1.sha.maryland.gov/CHARTExportClientService/getCameraMapDataJSON.do';

const REGIONS = { 'Wash. DC': 'Washington DC area' };

export function parseList(json) {
  const cameras = [], skipped = [];
  for (const c of json?.data || []) {
    if (!/^[0-9a-f]{16,64}$/i.test(c.id || '')) continue;
    const id = `md:${c.id}`;
    // COMM_MARGINAL is a weak link that still sends video; COMM_FAILURE sends none.
    if (c.commMode !== 'ONLINE' || !/^(OK|COMM_MARGINAL)$/.test(c.opStatus || '')) { skipped.push({ id, why: 'provider: camera offline' }); continue; }
    if (!/^[\w-]+(\.[\w-]+)*\.maryland\.gov$/i.test(c.cctvIp || '')) { skipped.push({ id, why: 'provider: no stream address' }); continue; }
    const area = c.cameraCategories?.[0];
    cameras.push({
      id, src: 'maryland',
      name: String(c.description || '').replace(/^RWIS\s+/, '').replace(/ AT /g, ' at '),
      about: /^RWIS\s/.test(c.description || '') ? 'Road weather station' : '',
      lat: c.lat, lon: c.lon, cc: 'US',
      region: area ? `${REGIONS[area] || area}, Maryland` : 'Maryland',
      cat: 'road',
      views: [{ hls: `https://${c.cctvIp}/rtplive/${c.id}/playlist.m3u8` }],
      page: c.publicVideoURL || '',
      prov: { on: true },
    });
  }
  return { cameras, skipped };
}

export async function fetchCameras({ getJSON }) {
  const out = parseList(await getJSON(LIST, { timeout: 60000 }));
  if (!out.cameras.length) throw new Error('the list was empty');
  return out;
}
