import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { WorldCollider, CompositeCollider } from '../src/collision.js';
import { cpuModule } from './helpers/cpu-modules.mjs';
import { FrameTimings } from '../src/frameTimings.js';
const { DetailedBuildings } = await cpuModule('src/detailedBuildings.js');
const { TiledCity } = await cpuModule('src/tiles.js');
const { GrassField } = await cpuModule('src/grass.js');

function part(x, z, size = 4) {
  const collider = new WorldCollider(new THREE.BoxGeometry(size, 8, size).translate(x, 4, z));
  return { collider, minX: x - size / 2, maxX: x + size / 2, minZ: z - size / 2, maxZ: z + size / 2 };
}
function bruteRay(parts, origin, direction, far) {
  let best = null;
  const ray = new THREE.Ray(origin, direction);
  for (const p of parts) {
    const hit = p.collider.bvh.raycastFirst(ray, THREE.DoubleSide);
    if (hit && hit.distance <= far && (best === null || hit.distance < best)) best = hit.distance;
  }
  return best;
}
let seed = 42;
function random() { seed = (1664525 * seed + 1013904223) >>> 0; return seed / 2 ** 32; }

test('collision broad phase preserves hits, boundaries, vertical rays and overhanging geometry', () => {
  const world = new CompositeCollider();
  for (let x = -20; x <= 20; x += 10) for (let z = -20; z <= 20; z += 10) world.add(part(x, z));
  // Simulate a prop protruding outside its streaming tile's metadata.
  const overhang = part(40, 0); overhang.minX = 0; overhang.maxX = 1; world.add(overhang);
  const queries = [
    [new THREE.Vector3(40, 20, 0), new THREE.Vector3(0, -1, 0), Infinity],
    [new THREE.Vector3(2, 4, -8), new THREE.Vector3(0, 0, 1), 6],
    [new THREE.Vector3(0, 4, 0), new THREE.Vector3(1, 0, 0), 2],
    [new THREE.Vector3(38, 4, -2), new THREE.Vector3(0, 0, 1), 0],
    [new THREE.Vector3(0, 4, 0), new THREE.Vector3(), 100],
  ];
  for (let i = 0; i < 2500; i++) {
    const o = new THREE.Vector3(random() * 100 - 50, random() * 20 - 5, random() * 100 - 50);
    const d = new THREE.Vector3(random() - .5, random() - .5, random() - .5).normalize();
    queries.push([o, d, i % 5 === 0 ? Infinity : random() * 80]);
  }
  for (const [o, d, far] of queries) {
    const expected = bruteRay(world.parts, o, d, far), actual = world.raycast(o, d, far);
    if (expected === null) assert.equal(actual, null);
    else assert.ok(actual !== null && Math.abs(actual - expected) < 1e-5, `${actual} != ${expected}`);
  }
});

test('ray distance limits remain world distances for non-unit direction vectors', () => {
  const world = new CompositeCollider();
  world.add(part(0, 0));
  for (const scale of [.1, 1, 10]) for (const far of [2.9, 3, 20, Infinity]) {
    const o = new THREE.Vector3(-5, 4, 0), d = new THREE.Vector3(scale, 0, 0);
    const expected = bruteRay(world.parts, o, d, far), actual = world.raycast(o, d, far);
    assert.equal(actual, expected);
  }
});

test('ray queries skip distant BVHs and reduce the remaining search distance', () => {
  const world = new CompositeCollider();
  const close = part(0, 0), distant = part(100, 100);
  world.add(close); world.add(distant);
  let distantCalls = 0, remaining;
  distant.collider.raycast = () => { distantCalls++; return null; };
  world.add({ collider: { raycast: (o, d, far) => { remaining = far; return null; } } });
  assert.equal(world.raycast(new THREE.Vector3(-5, 4, 0), new THREE.Vector3(1, 0, 0), 20), 3);
  assert.equal(distantCalls, 0);
  assert.equal(remaining, 3);
});

function buildings() {
  const model = new DetailedBuildings(new THREE.Scene(), 'unused');
  const items = [];
  for (let x = -150; x <= 150; x += 15) for (let z = -220; z <= 220; z += 15) {
    items.push({ position: new THREE.Vector3(x, 3, z), radius: 7,
      matrix: new THREE.Matrix4().makeTranslation(x, 3, z) });
  }
  const lods = Array.from({ length: 4 }, () => [0, 1].map(() => {
    const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial(), items.length);
    inst.count = 0; return inst;
  }));
  model.groups = [{ items, lods }];
  return model;
}
function expectedSelection(model, camera) {
  camera.updateMatrixWorld();
  const frustum = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  const eye = camera.getWorldPosition(new THREE.Vector3()), sphere = new THREE.Sphere();
  return model.groups.map((g) => {
    const selection = g.lods.map(() => []);
    for (const it of g.items) {
      if (!frustum.intersectsSphere(sphere.set(it.position, it.radius))) continue;
      const d = Math.max(0, eye.distanceTo(it.position) - it.radius * .5);
      if (d > it.radius * 40) continue;
      const level = [20, 60, 150, 1300].findIndex((limit) => d < limit);
      if (g.lods[level]) selection[level].push(it.matrix);
    }
    return selection;
  });
}
test('static instances match the original visibility and LOD through camera moves and reappearance', () => {
  const model = buildings(), camera = new THREE.PerspectiveCamera(70, 1.6, .1, 2000);
  for (const [x, y, z, tx, tz] of [[0, 12, 30, 0, -100], [0, 12, 30, 0, -100],
    [50, 8, -20, 80, -100], [0, 1000, 0, 0, -100], [0, 12, 30, 0, -100],
    [-80, 10, -50, -120, 100], [10000, 20, 10000, 11000, 10000], [0, 12, 30, 0, -100]]) {
    camera.position.set(x, y, z); camera.lookAt(tx, 3, tz);
    const expected = expectedSelection(model, camera);
    model.update(camera);
    model.groups.forEach((g, gi) => g.lods.forEach((list, level) => list.forEach((inst) => {
      assert.equal(inst.count, expected[gi][level].length);
      assert.equal(inst.visible, inst.count > 0);
      expected[gi][level].forEach((matrix, slot) => {
        const actual = new THREE.Matrix4(); inst.getMatrixAt(slot, actual);
        assert.deepEqual(actual.elements, matrix.elements);
      });
    })));
  }
});
test('unchanged instance selections cause no repeated matrix writes or GPU buffer updates', () => {
  const model = buildings(), camera = new THREE.PerspectiveCamera(70, 1.6, .1, 2000);
  camera.position.set(0, 12, 30); camera.lookAt(0, 3, -100);
  model.update(camera);
  const all = model.groups.flatMap((g) => g.lods.flat());
  const versions = all.map((inst) => inst.instanceMatrix.version);
  for (const inst of all) inst.setMatrixAt = () => assert.fail('redundant matrix write');
  for (let i = 0; i < 100; i++) model.update(camera);
  assert.deepEqual(all.map((inst) => inst.instanceMatrix.version), versions);
});

test('streaming keeps nearest-first ordering, ties, load radius, and progress while stationary', async () => {
  const city = new TiledCity(new THREE.Scene(), { loadRadius: 200, unloadRadius: 400 });
  city.index = Array.from({ length: 60 }, (_, i) => ({ file: `tile${i}`, minX: (i - 30) * 10, maxX: (i - 30) * 10 + 10, minZ: 0, maxZ: 10 }));
  city.updateProps = city.turnSpinners = city.unloadTile = () => {};
  city.landmarks = [];
  city.loadTile = async (info) => { city.loaded.set(info.file, { info }); return info; };
  const p = new THREE.Vector3(0, 0, 0), expected = city.needed(p).map((t) => t.file);
  for (const file of expected) {
    city.update(p); await city.loading;
    assert.equal([...city.loaded.keys()].at(-1), file);
  }
  city.update(p); assert.equal(city.loading, null);
});

test('landmark streaming preserves distance order, stable ties, and permanent landmarks', async () => {
  const city = new TiledCity(new THREE.Scene(), { loadRadius: 100, unloadRadius: 200 });
  const landmark = (name, x, root = null, always = false) => ({ name, root, always,
    bounds: new THREE.Box3(new THREE.Vector3(x, 0, 0), new THREE.Vector3(x + 5, 5, 5)) });
  city.landmarks = [landmark('far', 80), landmark('tie1', 20), landmark('tie2', 20),
    landmark('permanent', 900, {}, true), landmark('unload', 300, {}), landmark('outside', 100)];
  const loaded = [], unloaded = [];
  city.releaseLandmark = (l) => { l.root = null; unloaded.push(l.name); };
  city.showLandmark = async (l) => { l.root = {}; loaded.push(l.name); };
  for (let i = 0; i < 4; i++) {
    city.updateLandmarks(new THREE.Vector3()); await city.landmarkLoading;
  }
  assert.deepEqual(loaded, ['tie1', 'tie2', 'far']);
  assert.deepEqual(unloaded, ['unload']);
  assert.equal(city.landmarks.find((l) => l.name === 'outside').root, null);
});

test('grass placement uses identical transforms without per-part Matrix4 clones', () => {
  const scene = new THREE.Scene(), field = new GrassField(scene, { radius: 50, step: 2 });
  field.kinds = [{ scale: 1.2, room: 100, parts: [0, 1].map((i) => ({
    matrix: new THREE.Matrix4().makeTranslation(0, i, 0),
    inst: new THREE.InstancedMesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial(), 100),
  })) }];
  const points = new Float32Array([0, 0, 0, 10, 2, 10, 100, 0, 100, -2, 1, 5]);
  const tiles = new Map([['tile', { info: { minX: -10, maxX: 110, minZ: -10, maxZ: 110 }, grass: points }]]);
  const oldClone = THREE.Matrix4.prototype.clone;
  THREE.Matrix4.prototype.clone = () => assert.fail('per-tuft matrix clone');
  try { field.update(new THREE.Vector3(), tiles); } finally { THREE.Matrix4.prototype.clone = oldClone; }
  for (const part of field.kinds[0].parts) {
    assert.equal(part.inst.count, 3);
    const selected = [[0, 0, 0], [10, 2, 10], [-2, 1, 5]];
    selected.forEach(([x, y, z], slot) => {
      const v = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453, h = v - Math.floor(v);
      const sc = 1.2 * (.75 + (h * 7919 % 1) * .5);
      const matrix = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z),
        new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), h * 997 % (Math.PI * 2)),
        new THREE.Vector3(sc, sc, sc)).multiply(part.matrix);
      const actual = new THREE.Matrix4(); part.inst.getMatrixAt(slot, actual);
      assert.deepEqual(actual.elements, Array.from(new Float32Array(matrix.elements)));
    });
  }
});

test('frame measurements include between-frame stalls and roll over at fixed capacity', () => {
  const timing = new FrameTimings(3);
  assert.deepEqual(timing.report(), { frames: 0 });
  timing.record(0, 4);
  timing.record(16, 20);
  timing.record(32, 36);
  timing.record(132, 138);
  timing.record(152, 158);
  const report = timing.report();
  assert.equal(report.frames, 3);
  assert.equal(report.frameMs.median, 20);
  assert.equal(report.frameMs.p95, 100);
  assert.equal(report.frameMs.worst, 100);
  assert.equal(report.framesOver50ms, 1);
  assert.equal(report.fps, 3000 / 136);
  assert.equal(report.callbackMeanMs, 14 / 3);
  timing.suspend();
  timing.record(50000, 50005);
  assert.deepEqual(timing.report(), report);
  timing.record(50016, 50021);
  assert.equal(timing.report().frameMs.worst, 100);
  timing.reset(); assert.deepEqual(timing.report(), { frames: 0 });
});
