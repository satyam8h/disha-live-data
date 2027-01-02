// Iowa, Maryland, Taiwan and the city lists. The rows are copies of real ones (2 Jan 2027).
import test from 'node:test';
import assert from 'node:assert/strict';
import { normalize } from '../builder/lib/record.mjs';
import { ADAPTERS } from '../builder/run.mjs';
import { SOURCES } from '../builder/sources.mjs';
import * as iowa from '../builder/adapters/iowa.mjs';
import * as maryland from '../builder/adapters/maryland.mjs';
import * as taiwan from '../builder/adapters/taiwan.mjs';
import { parsers, titleCase } from '../builder/adapters/cities.mjs';

const valid = (list) => list.map((c) => { const n = normalize(c); assert.ok(n.rec, `${c.id}: ${n.error}`); return n.rec; });
const row = (a) => ({ attributes: a });

test('every source has its licence, credit and home page', () => {
  for (const id of Object.keys(ADAPTERS)) for (const k of ['name', 'operator', 'licence', 'licenceUrl', 'credit', 'home', 'media']) assert.ok(SOURCES[id]?.[k], `${id}.${k}`);
});

test('iowa: video first, rows of one device become one camera, rest areas left out', () => {
  const rwis = { device_id: 59682453, Desc_: 'RWIS - US 34 MM 263 @ Burlington', Type: 'RWIS', REGION: 'RWIS Cameras', FUNCTION: 'RWIS', VideoURL: null, latitude: 40.813, longitude: -91.0992 };
  const { cameras, skipped } = iowa.parseList({ features: [
    row({ device_id: 59682735, Desc_: 'SC - US 20 @ MM 3.4 (Morningside Ave)', Type: 'Iowa DOT', REGION: 'Sioux City', FUNCTION: 'General', ImageURL: 'https://atmsqf.iowadot.gov/SNAPSHOTS/PUBLIC/Metro/sctv17hd.jpeg', VideoURL: 'https://video.iowadot.gov/hls/siouxcity/sctv17lb/playlist.m3u8', latitude: 42.460034, longitude: -96.327589 }),
    row({ ...rwis, ImageURL: 'https://atmsqf.iowadot.gov/snapshots/Public/RWIS/RWIS_7-01.jpg' }),
    row({ ...rwis, ImageURL: 'https://atmsqf.iowadot.gov/snapshots/Public/RWIS/RWIS_7-00.jpg' }),
    row({ device_id: 59683072, Desc_: 'Rest Area: I-80 WB MM 300 near Davenport', Type: 'Rest Area/Parking', FUNCTION: 'Rest Area', ImageURL: 'https://x.gov/a.jpg', latitude: 41.5, longitude: -90.4 }),
  ] });
  const [a, b] = valid(cameras);
  assert.equal(cameras.length, 2);
  assert.deepEqual([a.kind, a.name, a.region], ['live', 'US 20 at mile 3.4 (Morningside Ave)', 'Sioux City, Iowa']);
  assert.ok(a.views[0].hls && a.views[0].img);
  assert.deepEqual([b.kind, b.name, b.views.length], ['photo', 'US 34 at mile 263, Burlington', 2]);
  assert.match(b.views[0].img, /-00\.jpg$/);
  assert.equal(skipped.length, 1);
  assert.equal(iowa.cleanName('D1 - I-35 @ MM 142.5 (US 20)-Q'), 'I-35 at mile 142.5 (US 20)');
});

test('iowa: reads every page of a long list, and an error answer is an error', async () => {
  const one = row({ device_id: 1, Desc_: 'DM - I-235', Type: 'Iowa DOT', ImageURL: 'https://x.gov/a.jpg', latitude: 41, longitude: -93 });
  const asked = [];
  const out = await iowa.fetchCameras({ getJSON: async (u) => { asked.push(u); return asked.length === 1 ? { features: [one], exceededTransferLimit: true } : { features: [row({ ...one.attributes, device_id: 2 })] }; } });
  assert.equal(out.cameras.length, 2);
  assert.match(asked[1], /resultOffset=2000/);
  await assert.rejects(iowa.fetchCameras({ getJSON: async () => ({ error: { code: 400, message: 'Invalid' } }) }), /Invalid/);
});

test('maryland: a stream address per working camera, only on Maryland servers', () => {
  const c = { cameraCategories: ['Baltimore'], cctvIp: 'strmr3.sha.maryland.gov', commMode: 'ONLINE', opStatus: 'OK', description: 'I-70 W of Ex 82 US 40 Baltimore National Pike', id: '52005fc1009800e20062d336c4235c0a', lat: 39.30532, lon: -76.91994, publicVideoURL: 'https://chart.maryland.gov/Video/GetVideo/52005fc1009800e20062d336c4235c0a' };
  const id = (n) => c.id.slice(0, -1) + n;
  const { cameras, skipped } = maryland.parseList({ data: [c, { ...c, id: id(1), opStatus: 'COMM_MARGINAL' }, { ...c, id: id(2), opStatus: 'COMM_FAILURE' }, { ...c, id: id(3), commMode: 'OFFLINE' }, { ...c, id: id(4), cctvIp: 'evil.example/maryland.gov' }] });
  const recs = valid(cameras);
  assert.equal(recs.length, 2);
  assert.equal(recs[0].kind, 'live');
  assert.equal(recs[0].views[0].hls, `https://strmr3.sha.maryland.gov/rtplive/${c.id}/playlist.m3u8`);
  assert.equal(skipped.length, 3);
});

test('taiwan: readable names, the photo only', () => {
  const xml = (x) => `<CCTV><CCTVID>${x.id}</CCTVID><VideoStreamURL>https://cctv-ss02.thb.gov.tw:443/T62-9K+020</VideoStreamURL><VideoImageURL>${x.img ?? 'https://cctv-ss02.thb.gov.tw:443/T62-9K+020/snapshot'}</VideoImageURL><PositionLon>121.7321</PositionLon><PositionLat>25.10529</PositionLat><SurveillanceDescription>快速公路62號(W)</SurveillanceDescription><RoadName>${x.road}</RoadName><RoadDirection>W</RoadDirection><LocationMile>9K+020</LocationMile></CCTV>`;
  const { cameras, skipped } = taiwan.parseList(`<CCTVList><CCTVs>${xml({ id: 'CCTV-14-0620-009-002', road: '台62線' })}${xml({ id: 'B', road: '中山路' })}${xml({ id: 'C', road: '台1線', img: '' })}</CCTVs></CCTVList>`);
  const [a, b] = valid(cameras);
  assert.deepEqual([a.kind, a.name, a.about, a.dir, a.cc], ['photo', 'Provincial Highway 62, km 9.0', '快速公路62號(W)', 'W', 'TW']);
  assert.equal(b.name, '中山路, km 9.0');
  assert.equal(skipped.length, 1);
  assert.equal(taiwan.roadName('台9戊線'), 'Provincial Highway 9E');
  assert.equal(taiwan.roadName('107甲'), 'County Road 107A');
  assert.equal(taiwan.roadName('國道5號'), 'Freeway 5');
});

test('cities: Austin, Toronto and Calgary', () => {
  const a = { camera_id: '511', location_name: ' STASSNEY LN / TALLOW TREE DR', camera_status: 'TURNED_ON', screenshot_address: 'https://cctv.austinmobility.io/image/511.jpg', location: { type: 'Point', coordinates: [-97.856888, 30.189102] } };
  const atx = parsers.austin([a, { ...a, camera_id: '512', camera_status: 'REMOVED' }]);
  assert.equal(valid(atx.cameras)[0].name, 'Stassney Ln / Tallow Tree Dr');
  assert.equal(atx.skipped.length, 1);
  const tor = parsers.toronto({ features: [{ properties: { REC_ID: 8023, IMAGEURL: 'http://opendata.toronto.ca/loc8023.jpg', MAINROAD: 'THE QUEENSWAY', CROSSROAD: 'COLBORNE LODGE DR' }, geometry: { type: 'MultiPoint', coordinates: [[-79.46, 43.63]] } }] });
  const t = valid(tor.cameras)[0];
  assert.deepEqual([t.name, t.views[0].img], ['The Queensway at Colborne Lodge Dr', 'https://opendata.toronto.ca/loc8023.jpg']);
  const yyc = parsers.calgary([{ camera_url: { url: 'https://trafficcam.calgary.ca/loc100.jpg', description: 'Camera 101' }, camera_location: 'Stoney Trail / Beddington Trail NW', point: { type: 'Point', coordinates: [-114.1149257, 51.1565751] } }]);
  assert.equal(valid(yyc.cameras)[0].id, 'yyc:100');
  assert.equal(titleCase('830 BLK W RUNDBERG LN (Little Walnut Creek Library, HEB)'), '830 Blk W Rundberg Ln (Little Walnut Creek Library, HEB)');
  assert.equal(titleCase('7TH ST / COMAL ST'), '7th St / Comal St');
  assert.equal(titleCase('I-35 / E 51st St'), 'I-35 / E 51st St');
});
