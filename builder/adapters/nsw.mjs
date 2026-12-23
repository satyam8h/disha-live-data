// New South Wales, Australia: Transport for NSW's Live Traffic cameras. Photos at fixed addresses,
// a new one about every minute, with the time printed on each. One GeoJSON list per build, no key needed.

const LIST = 'https://data.livetraffic.com/cameras/traffic-cam.json';

const REGIONS = {
  SYD_MET: 'Sydney', SYD_NORTH: 'Sydney North', SYD_SOUTH: 'Sydney South', SYD_WEST: 'Sydney West',
  REG_NORTH: 'Northern NSW', REG_SOUTH: 'Southern NSW', REG_WEST: 'Western NSW',
};
const dir = (d) => String(d || '').replace(/-/g, '');

export function parseList(json) {
  const cameras = [], skipped = [];
  for (const f of json?.features || []) {
    const p = f.properties || {};
    const id = `nsw:${f.id}`;
    // Where a camera is replaced by pictures of road works, the list says so in its text.
    if (/switched off|decommissioned|not available|unavailable/i.test(p.view || '')) { skipped.push({ id, why: 'provider: camera switched off' }); continue; }
    if (!p.href) { skipped.push({ id, why: 'provider: no picture' }); continue; }
    cameras.push({
      id,
      src: 'nsw',
      name: p.title,
      about: p.view || '',
      lat: f.geometry?.coordinates?.[1], lon: f.geometry?.coordinates?.[0],
      cc: 'AU',
      region: REGIONS[p.region] || 'New South Wales',
      cat: 'road',
      views: [{ img: p.href }],
      every: 60,
      dir: dir(p.direction),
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
