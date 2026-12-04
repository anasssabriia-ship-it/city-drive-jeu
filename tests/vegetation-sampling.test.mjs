import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { lawnSpots, lawnSpotsAsync, vegetationBuild, scatterPlants } from '../src/vegetation.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { cpuModule } from './helpers/cpu-modules.mjs';
const { lawnSpots: before, scatterPlants: beforeScatter } = await cpuModule('render-backups/animation_20261029/src/vegetation.js');

function lawn({ indexed = true, interleaved = false, slope = 0 } = {}) {
  let geometry = new THREE.PlaneGeometry(50, 40, 20, 20).rotateX(-Math.PI / 2);
  if (!indexed) geometry = geometry.toNonIndexed();
  if (interleaved) {
    const p = geometry.attributes.position, buffer = new Float32Array(p.count * 4);
    for (let i = 0; i < p.count; i++) buffer.set([p.getX(i), p.getY(i), p.getZ(i), 42], i * 4);
    geometry.setAttribute('position', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(buffer, 4), 3, 0));
  }
  const mesh = new THREE.Mesh(geometry); mesh.position.set(12, 4, -7);
  mesh.rotation.set(slope, .37, 0); mesh.scale.set(-1.2, 1, .8); mesh.updateMatrixWorld();
  return mesh;
}

for (const options of [{}, { indexed: false }, { interleaved: true }, { slope: .4 }, { slope: 1.2 }]) {
  test(`lawn positions match the original bit for bit in sync and async modes: ${JSON.stringify(options)}`, async () => {
    const meshes = [lawn(options), lawn({ ...options, slope: .1 })];
    const expected = before(meshes, .8, 5000);
    assert.deepEqual(lawnSpots(meshes, .8, 5000), expected);
    assert.deepEqual(await lawnSpotsAsync(meshes, .8, 5000), expected);
  });
}
test('empty or degenerate surfaces and sampling limits preserve the original results', async () => {
  const degenerate = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Array(9).fill(0), 3)));
  degenerate.updateMatrixWorld();
  for (const [meshes, density, max] of [[[], 1, 20], [[degenerate], 1, 20], [[lawn()], 0, 20], [[lawn()], 1, 0],
    [[lawn()], -1, 20], [[lawn()], 1, -1], [[lawn()], 1, 1.5]]) {
    assert.deepEqual(lawnSpots(meshes, density, max), before(meshes, density, max));
    assert.deepEqual(await lawnSpotsAsync(meshes, density, max), before(meshes, density, max));
  }
});
test('a dense job yields to the event loop and remains deterministic across simultaneous jobs', async () => {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(300, 300, 180, 180).rotateX(-Math.PI / 2)); mesh.updateMatrixWorld();
  let ticks = 0; const timer = setInterval(() => ticks++, 0);
  const oldYields = vegetationBuild.yields;
  try {
    const [a, b] = await Promise.all([lawnSpotsAsync([mesh], 1.2, 150000), lawnSpotsAsync([mesh], 1.2, 150000)]);
    assert.deepEqual(a, b);
    assert.ok(ticks > 0);
    assert.ok(vegetationBuild.yields > oldYields);
    assert.equal(a.length, 108000 * 3);
  } finally { clearInterval(timer); }
});

test('tree placement keeps polygon filters, exclusions, weighted species and multipart transforms', async () => {
  const originalLoad = GLTFLoader.prototype.loadAsync;
  const tree = new THREE.Group();
  tree.add(new THREE.Mesh(new THREE.BoxGeometry(1, 4, 1).translate(0, 2, 0), new THREE.MeshStandardMaterial()));
  const crown = new THREE.Mesh(new THREE.SphereGeometry(2, 6, 4), new THREE.MeshStandardMaterial()); crown.position.y = 4; tree.add(crown);
  GLTFLoader.prototype.loadAsync = async () => ({ scene: tree.clone(true) });
  try {
    const meshes = [lawn(), lawn({ indexed: false })];
    meshes.forEach((m) => { m.name = 'vegetation'; });
    const config = { match: /vegetation/, density: .15, max: 300,
      inside: [[[-10, -22], [30, -22], [30, 8], [-10, 8]]],
      outside: [[[0, -10], [8, -10], [8, 0], [0, 0]]],
      plants: [{ url: 'fixture:treeA', height: 3, weight: 1 }, { url: 'fixture:treeB', height: 6, weight: 3 }],
    };
    const a = new THREE.Group(), b = new THREE.Group();
    const skip = (x, z) => x > 22 && z < -16;
    await beforeScatter(a, meshes, config, skip); await scatterPlants(b, meshes, config, skip);
    assert.ok(a.children.length > 0);
    assert.equal(a.children.length, b.children.length);
    a.children.forEach((inst, i) => {
      assert.equal(inst.count, b.children[i].count);
      assert.deepEqual(inst.instanceMatrix.array, b.children[i].instanceMatrix.array);
      assert.deepEqual(inst.boundingSphere, b.children[i].boundingSphere);
    });
  } finally { GLTFLoader.prototype.loadAsync = originalLoad; }
});
