import test from 'node:test';
import assert from 'node:assert/strict';
import { judge, strange, PARTS } from '../answers/judge.mjs';

const H = 3600 * 1000, O = (n) => `o${String(n).padStart(32, '0')}`, NONE = { gone: [], doubt: [], here: [], moved: {} };
const t = (votes, spots = []) => [{ v: 1, votes: votes.map(([p, s, n, hours = 0]) => [p, s, n, 0, hours * H]), spots }];

test('one voice changes nothing, two make a place sure, and a no against it takes that back', () => {
  assert.deepEqual(judge(t([[O(1), 'yes', 1]])), NONE);
  assert.deepEqual(judge(t([[O(1), 'yes', 2]])), { ...NONE, here: [O(1)] });
  assert.deepEqual(judge(t([[O(1), 'yes', 2], [O(1), 'no', 1]])), NONE);
});
test('gone: two are a doubt; three hide it only when they came over most of a day; those who know it bring it back', () => {
  assert.deepEqual(judge(t([[O(1), 'no', 2, 48]])), { ...NONE, doubt: [O(1)] });
  assert.deepEqual(judge(t([[O(1), 'no', 9, 2]])), { ...NONE, doubt: [O(1)] });
  assert.deepEqual(judge(t([[O(1), 'no', 3, 21]])), { ...NONE, gone: [O(1)] });
  assert.deepEqual(judge(t([[O(1), 'no', 3, 21], [O(1), 'yes', 2]])), { ...NONE, doubt: [O(1)] });
  assert.deepEqual(judge(t([[O(1), 'no', 3, 21], [O(1), 'yes', 3]])), NONE);
});
test('moved: two marks close together, each from another network, and never far', () => {
  const s = (net, lat, lon) => [O(1), net, lat, lon, 25.6, 85.1], v = (n) => [[O(1), 'moved', n]];
  assert.deepEqual(judge(t(v(3), [s('a', 25.605, 85.105), s('b', 25.6054, 85.105), s('c', 25.62, 85.12)])).moved, { [O(1)]: [25.6052, 85.105, 25.6, 85.1] });
  assert.deepEqual(judge(t(v(2), [s('a', 25.605, 85.105), s('b', 25.62, 85.105)])), NONE);
  assert.deepEqual(judge(t(v(1), [s('a', 25.605, 85.105), s('a', 25.605, 85.105)])), NONE);
  assert.deepEqual(judge(t(v(2), [s('a', 26.6, 85.1), s('b', 26.6, 85.1)])), NONE);
});
test('a place on the ignore list, and what is no place, change nothing; something else than a tally is an error', () => {
  assert.deepEqual(judge(t([[O(1), 'yes', 5], ['n12', 'yes', 5], ['<b>', 'no', 5, 30]]), new Set([O(1)])), NONE);
  assert.throws(() => judge([{ error: 1 }]));
});
test('hundreds of places at once are strange, a few are not', () => {
  const many = (n) => ({ gone: Array(n).fill('x'), moved: {} });
  assert.equal(strange(many(150), null), false); assert.equal(strange(many(250), null), true);
  assert.equal(strange(many(1400), many(1000)), false); assert.equal(strange(many(1600), many(1000)), true);
  assert.equal(new Set(PARTS).size, 42);
});
