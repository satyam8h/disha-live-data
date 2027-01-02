// Taiwan: the Highway Bureau's cameras on provincial highways. The list also has a video address
// (pictures sent one after another, MJPEG), but it was never seen moving in our tests, so only the
// still picture is used and the camera counts as a photo.
// One XML list per build, no key needed. Names in the list are Chinese and often only technical,
// so the name shown is made from the highway number and the kilometre; the original goes in `about`.

const LIST = 'https://cctv-maintain.thb.gov.tw/opendataCCTVs.xml';

const BRANCH = { 甲: 'A', 乙: 'B', 丙: 'C', 丁: 'D', 戊: 'E', 己: 'F', 庚: 'G' };
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
const tag = (xml, name) => (new RegExp(`<${name}>([^<]*)</${name}>`).exec(xml)?.[1] || '').replace(/&(amp|lt|gt|quot|apos);/g, (_, e) => ENT[e]).trim();

/** "台62線" -> "Provincial Highway 62", "107甲" -> "County Road 107A"; '' for a plain street name. */
export function roadName(raw) {
  const s = String(raw || '');
  let m = /^[台臺](\d+)([甲乙丙丁戊己庚]?)線/.exec(s);
  if (m) return `Provincial Highway ${m[1]}${BRANCH[m[2]] || ''}`;
  m = /^國道(\d+)號/.exec(s);
  if (m) return `Freeway ${m[1]}`;
  m = /^(\d{3})([甲乙丙丁戊己庚]?)$/.exec(s);
  if (m) return `County Road ${m[1]}${BRANCH[m[2]] || ''}`;
  return '';
}

/** "9K+020" -> "km 9.0" */
export function kilometre(raw) {
  const m = /^(\d+)K\+?(\d{1,3})?/i.exec(String(raw || ''));
  return m ? `km ${(Number(m[1]) + Number(m[2] || 0) / 1000).toFixed(1)}` : '';
}

export function parseList(xml) {
  const cameras = [], skipped = [];
  for (const [, row] of String(xml || '').matchAll(/<CCTV>([\s\S]*?)<\/CCTV>/g)) {
    const cid = tag(row, 'CCTVID');
    if (!cid) continue;
    const id = `tw:${cid}`;
    const img = tag(row, 'VideoImageURL');
    if (!img) { skipped.push({ id, why: 'provider: no picture' }); continue; }
    const own = tag(row, 'RoadName'), road = roadName(own) || own, km = kilometre(tag(row, 'LocationMile'));
    cameras.push({
      id, src: 'taiwan',
      name: [road, km].filter(Boolean).join(', ') || cid,
      about: tag(row, 'SurveillanceDescription'),
      lat: tag(row, 'PositionLat'), lon: tag(row, 'PositionLon'), cc: 'TW',
      region: 'Taiwan',
      cat: 'road',
      views: [{ img }],
      dir: tag(row, 'RoadDirection'),
      prov: { on: true },
    });
  }
  return { cameras, skipped };
}

export async function fetchCameras({ getText }) {
  const out = parseList(await getText(LIST, { timeout: 90000 }));
  if (!out.cameras.length) throw new Error('the list was empty');
  return out;
}
