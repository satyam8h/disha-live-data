import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { matcher, osmiumFilters, osmId, middle, cut, keepTags, readPoly, isInside, Cover, LEAF, BASE } from './lib.mjs';
import { build } from './build.mjs';

const CATS = [
  { id: 'atm', sel: ['["amenity"="atm"]', '["amenity"="bank"]["atm"="yes"]'] },
  { id: 'parking', sel: ['["amenity"="parking"]["access"!~"private|customers"]'] },
  { id: 'cafes', sel: ['["amenity"~"^(cafe|ice_cream)$"]', '["shop"="bakery"]'] },
];

test('selectors work as in Overpass', () => {
  assert.ok(matcher(CATS[0].sel[1])({ amenity: 'bank', atm: 'yes' }));
  assert.ok(!matcher(CATS[0].sel[1])({ amenity: 'bank' }));
  const parking = matcher(CATS[1].sel[0]);
  assert.ok(parking({ amenity: 'parking' }) && parking({ amenity: 'parking', access: 'yes' }) && !parking({ amenity: 'parking', access: 'private' }));
  assert.ok(!matcher(CATS[2].sel[0])({ amenity: 'cafeteria' }));
  assert.throws(() => matcher('["amenity"]'));
  assert.deepEqual(osmiumFilters(CATS), ['nwr/amenity=atm,bank,parking,cafe,ice_cream', 'nwr/shop=bakery']);
});

test('ids, middles and tags', () => {
  assert.deepEqual(['n5', 'w7', 'a24', 'a25', 'x1'].map(osmId), ['n5', 'w7', 'w12', 'r12', null]);
  assert.deepEqual(middle({ type: 'Polygon', coordinates: [[[77, 28], [79, 28], [79, 30], [77, 28]]] }), [78, 29]);
  assert.deepEqual(keepTags({ name: 'A', 'name:ta': 'B', source: 'x', 'fuel:diesel': 'yes', amenity: 'fuel' }), { name: 'A', 'fuel:diesel': 'yes', amenity: 'fuel' });
});

test('crowded squares are cut until they are small, and no place is lost', () => {
  const places = Array.from({ length: 5000 }, (_, i) => [`n${i}`, 28.5 + (i % 100) / 400, 77.1 + Math.floor(i / 100) / 200, {}]);
  const squares = cut([...places, ['n9999', 10.1, 76.2, {}]]);
  assert.equal([...squares.values()].flat().length, 5001);
  for (const [key, list] of squares) {
    assert.ok(list.length <= LEAF);
    const [level, x, y] = key.split('_').map(Number);
    const size = BASE / 2 ** level;
    for (const [, lat, lon] of list) assert.ok(lon >= x * size - 180 && lon < (x + 1) * size - 180 && lat >= y * size - 90 && lat < (y + 1) * size - 90);
  }
  assert.ok([...squares.keys()].some((k) => k.startsWith('0_'))); // the lonely one is in a big square
});

test('a whole build, and a broken one does not replace a good one', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'places-'));
  const f = (id, tags, geometry) => JSON.stringify({ type: 'Feature', id, geometry, properties: tags });
  const point = (lon, lat) => ({ type: 'Point', coordinates: [lon, lat] });
  const ring = [[77.2, 28.6], [77.2002, 28.6], [77.2002, 28.6002], [77.2, 28.6]];
  fs.writeFileSync(path.join(dir, 'in'), [
    f('n1', { amenity: 'atm', operator: 'SBI', source: 'x' }, point(77.2, 28.6)),
    f('w5', { amenity: 'bank', atm: 'yes', name: 'PNB' }, { type: 'LineString', coordinates: ring }),
    f('a10', { amenity: 'bank', atm: 'yes', name: 'PNB' }, { type: 'MultiPolygon', coordinates: [[ring]] }),
    f('n2', { amenity: 'parking', access: 'private' }, point(77.2, 28.6)), f('n3', { barrier: 'gate' }, point(77.2, 28.6)),
  ].join('\n'));
  const out = path.join(dir, 'v1');
  const r = await build(path.join(dir, 'in'), out, { categories: CATS });
  assert.deepEqual([r.places, r.counts], [2, { atm: 2, parking: 0, cafes: 0 }]);
  const index = JSON.parse(fs.readFileSync(path.join(out, 'index.json')));
  const leaf = JSON.parse(fs.readFileSync(path.join(out, 'atm', `${index.leaves.atm}.json`)));
  assert.deepEqual(leaf.p[0], ['n1', 28.6, 77.2, { amenity: 'atm', operator: 'SBI' }]);
  assert.equal(leaf.p[1][0], 'w5');
  await assert.rejects(build(path.join(dir, 'in'), out, { categories: CATS, previous: { places: 100 } }), /last build had 100/);
  await assert.rejects(build(path.join(dir, 'in'), out, { categories: CATS, least: 1 }), /Nothing found for/);
});

const POLY = ['india', '1', '   7.0E+01   1.0E+01', '   8.0E+01   1.0E+01', '   8.0E+01   3.0E+01', '   7.0E+01   3.0E+01', '   7.0E+01   1.0E+01', 'END',
  '!2', '   74.0 20.0', '   76.0 20.0', '   76.0 22.0', '   74.0 22.0', 'END', 'islands', '92 6', '94 6', '94 14', '92 14', 'END', 'END', ''].join('\n');

test('the outline of the map data: rings, holes and islands', () => {
  const o = readPoly(POLY);
  assert.deepEqual(o.map((r) => [r.hole, r.ring.length]), [[false, 5], [true, 4], [false, 4]]);
  assert.deepEqual([[75, 15], [75, 21], [93, 10], [85, 15], [75, 31]].map(([x, y]) => isInside(o, x, y)), [true, false, true, false, false]);
  assert.throws(() => readPoly('india\nEND\n'));
  assert.throws(() => readPoly('<html>\n<p>busy</p>\n<b>x</b>\n'));
  const c = new Cover();
  c.addOutline(o);
  assert.ok(c.has(70.01, 10.01) && c.has(79.99, 29.99) && !c.has(80.01, 15) && !c.has(75, 21));
  assert.equal(c.squares, 100 * 200 - 20 * 20 + 20 * 80);
});

test('squares inside the outline count as known, also without a place; a wrong outline is refused', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'places-'));
  fs.writeFileSync(path.join(dir, 'in'), JSON.stringify({ type: 'Feature', id: 'n1', geometry: { type: 'Point', coordinates: [75, 15] }, properties: { amenity: 'atm' } }));
  const r = await build(path.join(dir, 'in'), path.join(dir, 'v1'), { categories: CATS, outline: readPoly(POLY) });
  assert.deepEqual([r.squaresWithPlaces, r.squares], [1, 21200]);
  await assert.rejects(build(path.join(dir, 'in'), path.join(dir, 'v1'), { categories: CATS, outline: readPoly('x\n1\n1 1\n2 1\n2 2\n1 2\nEND\nEND') }), /outside the outline/);
});
