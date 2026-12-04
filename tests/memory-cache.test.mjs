import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { MemoryCache } from '../src/memoryCache.js';
import { sceneResources, estimateSceneBytes, disposeSceneResources, retainedResourceSet, refreshTextureQuality } from '../src/sceneResources.js';

test('LRU transfers ownership on hits and evicts the oldest released entry within budget', () => {
  const disposed = [], cache = new MemoryCache(100);
  const put = (key, bytes = 40) => cache.put(key, key, bytes, (v) => disposed.push(v), 1);
  put('A'); put('B');
  assert.equal(cache.take('A', 1), 'A');
  put('A'); put('C');
  assert.deepEqual(disposed, ['B']);
  assert.equal(cache.stats.retainedBytes, 80);
  assert.equal(cache.stats.hits, 1);
  assert.equal(cache.stats.evictions, 1);
  assert.deepEqual([...cache.values()], ['A', 'C']);
  cache.clear(); assert.deepEqual(disposed, ['B', 'A', 'C']);
  assert.equal(cache.stats.retainedBytes, 0);
});

test('version mismatches, disabled cache and oversized entries never return stale data', () => {
  const disposed = [], cache = new MemoryCache(100);
  const put = (key, bytes, version = 1) => cache.put(key, key, bytes, (v) => disposed.push(v), version);
  put('old', 40); assert.equal(cache.take('old', 2), null);
  put('keep', 40); assert.equal(put('huge', 101), false);
  assert.equal(cache.stats.entries, 1); assert.equal(cache.stats.retainedBytes, 40);
  cache.setBudget(0); put('disabled', 1);
  assert.equal(cache.stats.entries, 0);
  assert.deepEqual(disposed, ['old', 'huge', 'keep', 'disabled']);
  assert.equal(cache.stats.invalidations, 1); assert.equal(cache.stats.rejected, 2);
});

test('an incoming entry is already protected while a shared-resource victim is evicted', () => {
  const cache = new MemoryCache(10), seen = [];
  cache.put('A', 'old', 6, () => seen.push([...cache.values()]), 1);
  cache.put('B', 'incoming', 6, () => {}, 1);
  assert.deepEqual(seen, [['incoming']]);
  assert.equal(cache.stats.retainedBytes, 6);
});

test('budget reduction, invalid sizes, replacement and disposal errors preserve accounting', () => {
  const cache = new MemoryCache(100, () => {}), disposed = [];
  cache.put('A', 1, 30, (v) => disposed.push(v));
  cache.put('A', 2, 30, (v) => disposed.push(v));
  cache.put('B', 3, 30, () => { throw new Error('listener'); });
  cache.setBudget(20);
  assert.deepEqual(disposed, [1, 2]);
  assert.equal(cache.stats.disposalErrors, 1);
  assert.equal(cache.stats.retainedBytes, 0);
  assert.throws(() => cache.setBudget(Infinity), RangeError);
  assert.throws(() => cache.put('bad', {}, NaN, () => {}), RangeError);
  assert.equal(cache.stats.retainedBytes, 0);
});

test('resource estimation deduplicates backing buffers and includes collision/grass/image costs', () => {
  const geometry = new THREE.BoxGeometry(), texture = new THREE.Texture({ width: 256, height: 128 });
  const material = new THREE.MeshStandardMaterial({ map: texture });
  const group = new THREE.Group(); group.add(new THREE.Mesh(geometry, material), new THREE.Mesh(geometry, material));
  const r = sceneResources([group]);
  assert.equal(r.geometries.size, 1); assert.equal(r.materials.size, 1); assert.equal(r.textures.size, 1);
  const baseline = estimateSceneBytes(r);
  assert.ok(baseline > 256 * 128 * 4 * 2);
  const grass = new Float32Array(300);
  const bvh = { geometry: new THREE.BoxGeometry(), _roots: [new ArrayBuffer(1000)] };
  assert.ok(estimateSceneBytes(r, { arrays: [grass], collider: { bvh } }) >= baseline + 2200);
});

test('disposal protects shared geometry, materials, textures and decoded bitmaps until the last owner', () => {
  let closed = 0;
  const image = { width: 64, height: 64, close: () => closed++ }, texture = new THREE.Texture(image);
  const geometry = new THREE.BoxGeometry(), material = new THREE.MeshStandardMaterial({ map: texture });
  const a = new THREE.Mesh(geometry, material), b = new THREE.Mesh(geometry, material);
  let disposed = 0;
  for (const r of [geometry, material, texture]) r.addEventListener('dispose', () => disposed++);
  disposeSceneResources(sceneResources([a]), retainedResourceSet([sceneResources([b])]));
  assert.equal(disposed, 0); assert.equal(closed, 0);
  disposeSceneResources(sceneResources([b]));
  assert.equal(disposed, 3); assert.equal(closed, 1);
});

test('tile instances and procedural materials borrow resources from global pools', () => {
  const geometry = new THREE.BoxGeometry(), material = new THREE.MeshStandardMaterial({ map: new THREE.Texture({ width: 32, height: 32 }) });
  material.userData.shared = true;
  const root = new THREE.Group();
  const inst = new THREE.InstancedMesh(geometry, material, 8); inst.userData.matrices = inst.instanceMatrix.array.slice();
  root.add(inst);
  let instDisposed = 0, sharedDisposed = 0;
  inst.addEventListener('dispose', () => instDisposed++);
  for (const r of [geometry, material, material.map]) r.addEventListener('dispose', () => sharedDisposed++);
  const resources = sceneResources([root], { tile: true });
  assert.equal(resources.geometries.size, 0);
  assert.ok(estimateSceneBytes(resources) >= 8 * 16 * 4 * 3);
  disposeSceneResources(resources);
  assert.equal(instDisposed, 1); assert.equal(sharedDisposed, 0);
});

test('restored textures follow the current quality without changing fixed filtering', () => {
  const texture = new THREE.Texture(), fixed = new THREE.Texture(); fixed.userData.fixedAniso = true;
  const root = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial({ map: texture, normalMap: fixed }));
  const version = texture.version;
  refreshTextureQuality(root, 8);
  assert.equal(texture.anisotropy, 8); assert.equal(texture.version, version + 1);
  assert.equal(fixed.anisotropy, 1);
  refreshTextureQuality(root, 8); assert.equal(texture.version, version + 1);
});
