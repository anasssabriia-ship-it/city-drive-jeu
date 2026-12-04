import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { cpuModule } from './helpers/cpu-modules.mjs';
const { TiledCity } = await cpuModule('src/tiles.js', { citySource: `
  import * as THREE from ${JSON.stringify(import.meta.resolve('three'))};
  export const prepStats = {};
  export const prepareCityPart = async () => [];
  export const mergeSoups = () => new THREE.PlaneGeometry(300, 300).rotateX(-Math.PI/2);
  export const releaseFile = () => {};
  export const loadLandmarks = () => { throw new Error('Not used by this test'); };
` });

test('a sector remains detached until its asynchronous grass preparation is complete', async () => {
  const city = new TiledCity(new THREE.Scene(), { grass: { match: /vegetation/, density: 1.2, max: 150000 } });
  city.base = '/fixture/'; city.extraProps = []; city.landmarks = [];
  const info = { file: 'lawn.glb', minX: -150, maxX: 150, minZ: -150, maxZ: 150 };
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(300, 300, 200, 200).rotateX(-Math.PI / 2)); mesh.name = 'vegetation';
  const originalLoad = GLTFLoader.prototype.loadAsync;
  const originalScheduler = globalThis.scheduler;
  GLTFLoader.prototype.loadAsync = async () => ({ scene: mesh });
  let release, entered;
  const waiting = new Promise((resolve) => { entered = resolve; });
  globalThis.scheduler = { yield: () => { entered(); return new Promise((resolve) => { release = resolve; }); } };
  let task;
  try {
    task = city.fetchTile(info);
    await Promise.race([waiting, task.then(() => { throw new Error('Sector completed without yielding'); })]);
    assert.equal(city.loaded.size, 0);
    assert.equal(city.scene.children.length, 0);
    assert.equal(city.collider.parts.size, 0);
    globalThis.scheduler = originalScheduler;
    release(); await task;
    assert.equal(city.loaded.size, 1);
    assert.equal(city.scene.children.length, 1);
    assert.equal(city.collider.parts.size, 1);
    assert.equal(city.loaded.get(info.file).grass.length, 108000 * 3);
    assert.equal(city.collider.groundHeight(0, 20, 0, 0), 0);
    city.unloadTile(info.file);
    assert.equal(city.collider.parts.size, 0);
    assert.equal(city.scene.children.length, 0);
  } finally {
    globalThis.scheduler = originalScheduler;
    release?.(); if (task) await task.catch(() => {});
    GLTFLoader.prototype.loadAsync = originalLoad;
  }
});
