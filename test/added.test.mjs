import test from 'node:test';
import assert from 'node:assert/strict';
import { proper, strange } from '../added/run.mjs';

const id = (n) => `u${String(n).padStart(24, '0')}`, ok = (n, more = {}) => [id(n), 25.7, 85.1, { name: 'Shop', shop: 'yes', ...more }];
test('added places: only what is whole goes to everyone', () => {
  assert.deepEqual(proper({ v: 1, p: [ok(1), ok(1), ok(2, { x: {} }), ['o1', 25, 85, { name: 'a' }], [id(3), 51, 0, { name: 'London' }], [id(4), 25, 85, {}], null] }).p, [ok(1)]);
  for (const bad of [null, {}, { v: 2, p: [] }, { v: 1 }]) assert.throws(() => proper(bad));
});
test('added places: opening hours go along, without what is broken', () => {
  assert.deepEqual(proper({ v: 1, p: [], h: { n5: 'Mo,We-Sa 09:00-20:00', w7: '24/7', x1: '24/7', n6: 'always', n8: 5 } }).h, { n5: 'Mo,We-Sa 09:00-20:00', w7: '24/7' });
  assert.deepEqual(proper({ v: 1, p: [] }).h, {});
});
test('added places: an empty answer does not wipe out many', () => {
  const many = { p: Array.from({ length: 30 }, (_, i) => ok(i)) };
  assert.deepEqual([strange({ p: [] }, many), strange({ p: [] }, null), strange({ p: [ok(1)] }, many)], [true, false, false]);
});
