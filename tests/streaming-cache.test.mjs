import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { TiledCity, cityModule } from './helpers/cache-fixture.mjs';
import { collisionBuilder } from '../src/collisionBuilder.js';
import { vegetationBuild } from '../src/vegetation.js';
import { GrassField } from '../src/grass.js';

let serial = 0;
function fixture({ memoryCacheMB = 256, standIns = false } = {}) {
  const prefix = `/cache-test-${++serial}/`;
  const records = [], loads = [];
  const original = GLTFLoader.prototype.loadAsync;
  GLTFLoader.prototype.loadAsync = async (url) => {
    loads.push(url);
    if (url.includes('.collision.') && !standIns) throw new Error('Optional collider absent');
    const geometry = new THREE.BoxGeometry(4, 2, 4);
    const image = { width: 64, height: 64, closed: 0, close() { this.closed++; } };
    const texture = new THREE.Texture(image);
    const material = new THREE.MeshStandardMaterial({ map: texture }); material.name = 'floor';
    const record = { url, geometry, image, texture, material, disposed: { geometry: 0, texture: 0, material: 0 } };
    for (const key of ['geometry', 'texture', 'material']) record[key].addEventListener('dispose', () => record.disposed[key]++);
    const scene = new THREE.Group();
    scene.add(new THREE.Mesh(geometry, material), new THREE.Mesh(geometry, material));
    scene.children[1].position.x = 4;
    if (url.includes('tile')) scene.children.forEach((m) => { m.name = 'vegetation'; });
    records.push(record);
    return { scene };
  };
  let uploads = 0;
  const city = new TiledCity(new THREE.Scene(), { memoryCacheMB,
    grass: { match: /vegetation/, density: 1, max: 1000 }, upload: async () => { uploads++; } });
  city.base = prefix; city.extraProps = [];
  const landmark = (name = 'shared', far = null) => {
    const l = { def: { url: prefix + name + '.glb', matrix: null, keepDebris: true,
      ...(far ? { far: prefix + far + '.glb' } : {}) } };
    city.landmarks.push(l); return l;
  };
  return { city, landmark, records, loads, get uploads() { return uploads; }, cleanup() {
    city.clearMemoryCache();
    for (const l of city.landmarks) city.releaseLandmark(l);
    for (const file of [...city.loaded.keys()]) city.unloadTile(file);
    GLTFLoader.prototype.loadAsync = original;
  } };
}

test('returning to a tile reuses exact meshes, BVH, grass and uploads; clearing forces full reload', async () => {
  const f = fixture(), { city } = f;
  const info = { file: 'tile.glb', minX: -2, maxX: 6, minZ: -2, maxZ: 2 };
  try {
    await city.loadTile(info);
    const first = city.loaded.get(info.file), jobs = vegetationBuild.jobs;
    const builds = { ...collisionBuilder.stats };
    const prepared = cityModule.prepStats.tiles;
    city.unloadTile(info.file);
    assert.equal(city.scene.children.length, 0); assert.equal(city.collider.parts.size, 0);
    assert.ok(city.memoryCache.report().retainedBytes > 0);
    for (let i = 0; i < 4; i++) {
      await city.loadTile(info);
      assert.equal(city.loaded.get(info.file), first);
      assert.equal(city.collider.parts.size, 1);
      assert.equal(city.collider.groundHeight(0, 10, 0, 0), 1);
      city.unloadTile(info.file);
    }
    assert.equal(f.loads.length, 1); assert.equal(f.uploads, 1);
    assert.equal(vegetationBuild.jobs, jobs);
    assert.deepEqual(collisionBuilder.stats, builds);
    assert.equal(cityModule.prepStats.tiles, prepared);
    assert.equal(city.memoryCache.stats.hits, 4);
    city.clearMemoryCache();
    assert.deepEqual(f.records[0].disposed, { geometry: 1, texture: 1, material: 1 });
    assert.equal(f.records[0].image.closed, 1);
    await city.loadTile(info); assert.notEqual(city.loaded.get(info.file).group, first.group);
    assert.equal(f.loads.length, 2);
  } finally { f.cleanup(); }
});

test('evicting a cached copy preserves active shared sources; the last release frees them', async () => {
  const f = fixture(), { city } = f;
  try {
    const a = f.landmark(), b = f.landmark();
    await city.showLandmark(a); await city.showLandmark(b);
    assert.equal(f.records.length, 1); assert.equal(a.sources[0].scene, b.sources[0].scene);
    const merged = b.root.children[0].geometry; let disposed = 0;
    merged.addEventListener('dispose', () => disposed++);
    city.releaseLandmark(b); city.setMemoryCacheMB(0);
    assert.equal(disposed, 1);
    assert.deepEqual(f.records[0].disposed, { geometry: 0, texture: 0, material: 0 });
    assert.equal(f.records[0].image.closed, 0);
    assert.ok(cityModule.getLoadedFileScene(a.def.url));
    city.releaseLandmark(a);
    assert.deepEqual(f.records[0].disposed, { geometry: 1, texture: 1, material: 1 });
    assert.equal(f.records[0].image.closed, 1);
    assert.equal(cityModule.getLoadedFileScene(a.def.url), null);
    assert.equal(b.colliders, null); assert.equal(b.sources, null); assert.equal(b.spinners, null);
    await city.showLandmark(a); assert.equal(f.records.length, 2);
  } finally { f.cleanup(); }
});

test('the incoming cached placement protects shared resources while its older sibling is evicted', async () => {
  const f = fixture(), { city } = f;
  try {
    const a = f.landmark(), b = f.landmark();
    await city.showLandmark(a); await city.showLandmark(b);
    const bRoot = b.root, bPart = b.part;
    city.releaseLandmark(a);
    city.memoryCache.setBudget(city.memoryCache.stats.retainedBytes);
    city.releaseLandmark(b);
    assert.equal(city.memoryCache.stats.evictions, 1);
    assert.equal(city.cachedLandmarks.has(a), false);
    assert.equal(city.cachedLandmarks.has(b), true);
    assert.equal(f.records[0].image.closed, 0);
    await city.showLandmark(b);
    assert.equal(b.root, bRoot); assert.equal(b.part, bPart); assert.equal(f.uploads, 2);
    city.releaseLandmark(b); city.clearMemoryCache();
    assert.equal(f.records[0].image.closed, 1);
  } finally { f.cleanup(); }
});

test('shared far models and collision stand-ins remain alive until their final owner is gone', async () => {
  const f = fixture({ standIns: true }), { city } = f;
  try {
    const a = f.landmark('near-a', 'far'), b = f.landmark('near-b', 'far');
    await city.showLandmark(a); await city.showLandmark(b);
    assert.equal(a.sources.length, 4);
    city.setMemoryCacheMB(0); city.releaseLandmark(a);
    for (const r of f.records.filter((r) => r.url.includes('/far.'))) assert.equal(r.image.closed, 0);
    for (const r of f.records.filter((r) => r.url.includes('/near-a.'))) assert.equal(r.image.closed, 1);
    city.releaseLandmark(b);
    for (const r of f.records) { assert.equal(r.image.closed, 1, r.url); assert.equal(cityModule.getLoadedFileScene(r.url), null); }
  } finally { f.cleanup(); }
});

test('a pending upload pins source resources; failed uploads release the unattached placement', async () => {
  const f = fixture(), { city } = f;
  let rejectUpload;
  const warn = console.warn;
  try {
    const a = f.landmark(), b = f.landmark();
    await city.showLandmark(a); city.releaseLandmark(a);
    city.options.upload = () => new Promise((_, reject) => { rejectUpload = reject; });
    const loading = city.showLandmark(b);
    while (!rejectUpload) await new Promise((r) => setTimeout(r, 0));
    city.clearMemoryCache();
    assert.equal(f.records[0].image.closed, 0);
    console.warn = () => {};
    rejectUpload(new Error('Deliberate upload failure')); await loading;
    assert.equal(f.records[0].image.closed, 1);
    assert.equal(city.loadingSources.size, 0); assert.equal(b.loadingRoot, null);
    assert.equal(cityModule.getLoadedFileScene(b.def.url), null);
    assert.equal(city.scene.children.length, 0);
  } finally { console.warn = warn; f.cleanup(); }
});

test('asset invalidation drops cached versions safely and refreshes the footprint after the active owner leaves', async () => {
  const f = fixture(), { city } = f;
  try {
    const a = f.landmark(); await city.showLandmark(a);
    const oldBVH = a.bvh;
    assert.equal(city.invalidateAsset(a.def.url), false);
    assert.equal(f.records[0].image.closed, 0);
    city.releaseLandmark(a);
    assert.equal(city.memoryCache.stats.entries, 0);
    assert.equal(f.records[0].image.closed, 1);
    await city.showLandmark(a);
    assert.notEqual(a.bvh, oldBVH); assert.equal(f.records.length, 2);
    city.releaseLandmark(a);
    assert.equal(city.invalidateAsset(a.def.url), true);
    await city.showLandmark(a); assert.equal(f.records.length, 3);
    city.releaseLandmark(a);
    a.def.matrix = new THREE.Matrix4().makeTranslation(100, 0, 0).toArray();
    await city.showLandmark(a);
    assert.equal(a.bounds.min.x, 98); assert.equal(f.records.length, 4);
  } finally { f.cleanup(); }
});

test('invalidation during upload prevents recaching and keeps the footprint refresh pending', async () => {
  const f = fixture(), { city } = f;
  let finish;
  try {
    const a = f.landmark();
    city.options.upload = () => new Promise((resolve) => { finish = resolve; });
    const loading = city.showLandmark(a);
    while (!finish) await new Promise((r) => setTimeout(r, 0));
    assert.equal(city.invalidateAsset(a.def.url), false);
    finish(); await loading;
    assert.equal(a.needsFootprintRefresh, true);
    city.releaseLandmark(a);
    assert.equal(city.memoryCache.stats.entries, 0);
    assert.equal(f.records[0].image.closed, 1);
  } finally { finish?.(); f.cleanup(); }
});

test('tile metadata and in-flight cache invalidations cannot resurrect an obsolete preparation', async () => {
  const f = fixture(), { city } = f;
  const info = { file: 'tile.glb', minX: -2, maxX: 6, minZ: -2, maxZ: 2 };
  let finish;
  try {
    await city.loadTile(info); const old = city.loaded.get(info.file);
    city.unloadTile(info.file);
    const changed = { ...info, maxX: 8 };
    await city.loadTile(changed);
    assert.notEqual(city.loaded.get(info.file), old);
    assert.equal(city.memoryCache.stats.invalidations, 1);
    assert.equal(f.records[0].image.closed, 1);
    // A zero budget releases inactive entries without touching the live tile.
    city.setMemoryCacheMB(0);
    assert.equal(f.records[1].image.closed, 0);
    city.unloadTile(info.file); assert.equal(f.records[1].image.closed, 1);
    city.setMemoryCacheMB(256);
    city.options.upload = () => new Promise((resolve) => { finish = resolve; });
    const loading = city.loadTile(changed);
    while (!finish) await new Promise((r) => setTimeout(r, 0));
    city.clearMemoryCache(); finish(); await loading;
    city.unloadTile(info.file);
    assert.equal(city.memoryCache.stats.entries, 0);
    assert.equal(f.records[2].image.closed, 1);
  } finally { finish?.(); f.cleanup(); }
});

test('grass refreshes when a restored sector replaces another without moving or changing the loaded count', () => {
  const field = new GrassField(new THREE.Scene(), { radius: 20, step: 3 });
  const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial(), 10);
  field.kinds = [{ scale: 1, room: 10, parts: [{ inst, matrix: new THREE.Matrix4() }] }];
  const info = { minX: -10, maxX: 10, minZ: -10, maxZ: 10 };
  const tiles = new Map([['a', { info, grass: new Float32Array([1, 0, 0]) }]]);
  field.update(new THREE.Vector3(), tiles, 1);
  const matrix = new THREE.Matrix4(); inst.getMatrixAt(0, matrix);
  assert.equal(matrix.elements[12], 1);
  tiles.delete('a'); tiles.set('b', { info, grass: new Float32Array([2, 0, 0]) });
  field.update(new THREE.Vector3(), tiles, 3);
  inst.getMatrixAt(0, matrix); assert.equal(matrix.elements[12], 2);
  assert.equal(inst.count, 1);
  inst.dispose(); inst.geometry.dispose(); inst.material.dispose();
});
