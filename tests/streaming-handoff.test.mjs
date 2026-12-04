import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { cpuModule } from './helpers/cpu-modules.mjs';
import { collisionBuilder } from '../src/collisionBuilder.js';
const { TiledCity } = await cpuModule('src/tiles.js', { citySource: `
  export const prepStats = {};
  export const mergeSoups = (soups) => soups;
  export const releaseFile = () => {};
  const unavailable = () => { throw new Error('Loading assets is outside this lifecycle test'); };
  export { unavailable as loadLandmarks, unavailable as prepareCityPart };
` });

test('a landmark is attached with its collider atomically after asynchronous construction and can be unloaded', async () => {
  const city = new TiledCity(new THREE.Scene(), {});
  const root = new THREE.Group();
  root.add(new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial()));
  const spinner = new THREE.Group(); spinner.name = 'spin_radar'; root.add(spinner);
  root.position.set(4, 2, 7);
  const l = { root, bounds: new THREE.Box3().setFromObject(root), soups: [new Float32Array(9)], def: { url: 'fixture.glb' } };
  city.landmarks = [l];
  let finish;
  const originalBuild = collisionBuilder.build;
  const collider = { ready: true };
  collisionBuilder.build = () => new Promise((resolve) => { finish = resolve; });
  try {
    const attaching = city.attachLandmark(l);
    assert.equal(root.parent, null);
    assert.equal(city.collider.parts.size, 0);
    assert.equal(l.part, undefined);
    finish(collider); await attaching;
    assert.equal(root.parent, city.scene);
    assert.equal(city.collider.parts.size, 1);
    assert.equal(l.part.collider, collider);
    assert.equal(l.soups, null);
    assert.deepEqual(l.spinners, [spinner]);
    assert.equal(root.matrixAutoUpdate, false);
    city.releaseLandmark(l);
    assert.equal(city.collider.parts.size, 0);
    assert.equal(city.scene.children.length, 0);
    assert.equal(l.root, null);
  } finally { collisionBuilder.build = originalBuild; }
});
