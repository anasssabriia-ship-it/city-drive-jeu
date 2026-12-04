import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { CollisionBuilder } from '../src/collisionBuilder.js';
import { WorldCollider } from '../src/collision.js';
import { BrowserWorker } from './helpers/browser-worker.mjs';

function geometry(indexed = false) {
  const g = new THREE.BoxGeometry(10, 10, 10, 15, 15, 15).translate(0, 5, 0);
  g.clearGroups();
  return indexed ? g : g.toNonIndexed();
}
function sameCollisions(actual, expected) {
  for (let i = 0; i < 80; i++) {
    const origin = new THREE.Vector3(Math.sin(i * 1.78) * 20, 2 + i % 10, Math.cos(i * 1.37) * 20);
    const direction = new THREE.Vector3(-origin.x, 5 - origin.y, -origin.z).normalize();
    const a = actual.raycast(origin, direction, i % 2 ? 4 : 50);
    const b = expected.raycast(origin, direction, i % 2 ? 4 : 50);
    assert.equal(a, b);
    assert.equal(actual.groundHeight(origin.x, 20, origin.z, 2), expected.groundHeight(origin.x, 20, origin.z, 2));
  }
  for (const x of [-5.3, -4.8, 4.8, 5.3]) {
    const a = new THREE.Vector3(x, 3, 0), b = a.clone();
    assert.equal(actual.pushSphere(a, .5), expected.pushSphere(b, .5));
    assert.ok(a.distanceTo(b) < 1e-9);
  }
  assert.deepEqual(actual.bounds, expected.bounds);
}

test('real worker returns the same collider for indexed and non-indexed inputs, preserving positions', async () => {
  const builder = new CollisionBuilder({ workerFactory: () => new BrowserWorker(), minTriangles: 0 });
  try {
    for (const indexed of [false, true]) {
      const g = geometry(indexed), original = g.attributes.position.array.slice();
      const expected = new WorldCollider(g.clone());
      const actual = await builder.build(g);
      assert.deepEqual(g.attributes.position.array, original);
      sameCollisions(actual, expected);
    }
    assert.equal(builder.stats.workerBuilds, 2);
    assert.equal(builder.stats.synchronousBuilds, 0);
    assert.equal(builder.stats.failures, 0);
  } finally { builder.dispose(); }
});

test('simultaneous requests are serialized in one reusable worker', async () => {
  let created = 0, active = 0, peak = 0;
  const builder = new CollisionBuilder({ minTriangles: 0, workerFactory: () => {
    created++;
    const worker = new BrowserWorker();
    const post = worker.postMessage.bind(worker);
    worker.postMessage = (data) => { active++; peak = Math.max(peak, active); post(data); };
    worker.thread.prependListener('message', () => active--);
    return worker;
  } });
  try {
    const colliders = await Promise.all(Array.from({ length: 4 }, (_, i) => builder.build(geometry().translate(i * 20, 0, 0))));
    assert.equal(created, 1); assert.equal(peak, 1);
    assert.equal(colliders.length, 4);
    assert.equal(builder.stats.workerBuilds, 4);
  } finally { builder.dispose(); }
});

for (const mode of ['constructor', 'post', 'error', 'messageerror', 'timeout', 'invalid', 'reported']) {
  test(`worker failure (${mode}) falls back without detached geometry and disables repeated failures`, async () => {
    let made = 0, terminated = 0, warnings = 0;
    const builder = new CollisionBuilder({ minTriangles: 0, timeoutMs: 10, warn: () => warnings++, workerFactory: () => {
      made++;
      if (mode === 'constructor') throw new Error('unsupported worker');
      const worker = {
        terminate: () => terminated++,
        postMessage: ({ id }) => {
          if (mode === 'post') throw new Error('cannot post');
          if (mode !== 'timeout') queueMicrotask(() => {
            if (mode === 'error') worker.onerror({ message: 'load failed' });
            else if (mode === 'messageerror') worker.onmessageerror();
            else worker.onmessage({ data: { id, ...(mode === 'reported' ? { error: 'build failed' } : {}) } });
          });
        },
      };
      return worker;
    } });
    try {
      for (let i = 0; i < 2; i++) {
        const g = geometry(), original = g.attributes.position.array.slice();
        const actual = await builder.build(g);
        assert.deepEqual(g.attributes.position.array, original);
        sameCollisions(actual, new WorldCollider(geometry()));
      }
      assert.equal(builder.stats.synchronousBuilds, 2);
      assert.equal(builder.stats.failures, 1);
      assert.equal(warnings, 1); assert.equal(made, 1);
      assert.equal(terminated, mode === 'constructor' ? 0 : 1);
    } finally { builder.dispose(); }
  });
}

test('small colliders use the synchronous path without starting a worker', async () => {
  const builder = new CollisionBuilder({ workerFactory: () => assert.fail('unnecessary worker') });
  const g = new THREE.BoxGeometry();
  const actual = await builder.build(g);
  assert.equal(builder.stats.synchronousBuilds, 1);
  assert.equal(builder.stats.workerBuilds, 0);
  sameCollisions(actual, new WorldCollider(new THREE.BoxGeometry()));
});

test('disposing a pending worker settles its queue through the synchronous fallback', async () => {
  let called = false;
  const builder = new CollisionBuilder({ minTriangles: 0, warn: () => {}, workerFactory: () => ({
    postMessage: () => { called = true; }, terminate: () => {},
  }) });
  const task = builder.build(geometry());
  await Promise.resolve();
  assert.equal(called, true);
  builder.dispose();
  assert.ok(await task instanceof WorldCollider);
  assert.equal(builder.stats.failures, 1);
});
