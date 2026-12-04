import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { buildEmbeddedCharacter } from '../src/embeddedCharacter.js';
import { Player } from '../src/player.js';
import { KEYS } from '../src/input.js';

const data = await readFile(process.env.MOROCCO_GLB ?? new URL('../assets/characters/morocco/morocco.glb', import.meta.url));
const jsonSize = data.readUInt32LE(12);
const document = JSON.parse(data.subarray(20, 20 + jsonSize));
const binaryOffset = 20 + jsonSize;
const binary = data.subarray(binaryOffset + 8, binaryOffset + 8 + data.readUInt32LE(binaryOffset));

// Node has no image decoder. Use the real geometry, skin, animations and
// buffer, with neutral materials; the browser preview checks the texture.
async function model() {
  const json = structuredClone(document);
  json.buffers[0].uri = `data:application/octet-stream;base64,${binary.toString('base64')}`;
  json.materials = json.materials.map(() => ({ pbrMetallicRoughness: { metallicFactor: 0 } }));
  delete json.images;
  delete json.textures;
  globalThis.ProgressEvent ??= class ProgressEvent {};
  return new GLTFLoader().parseAsync(JSON.stringify(json), '');
}

test('character is self-contained, below 5 MB and includes the GIF reference sequence', () => {
  assert.ok(data.length < 5_000_000);
  assert.equal(document.skins.length, 1);
  assert.deepEqual(document.animations.map((x) => x.name).sort(), ['GIFReference', 'Idle', 'Jump', 'Run', 'Walk']);
  assert.ok(document.images.every((image) => image.bufferView !== undefined && !image.uri));
  assert.ok(document.buffers.every((buffer) => !buffer.uri));
});

test('GIF timing and poses survive export and do not stretch a hand into the jeans', async () => {
  const gltf = await model();
  const clip = gltf.animations.find((a) => a.name === 'GIFReference');
  assert.ok(Math.abs(clip.duration - 1.68) < .001, clip.duration);
  const mixer = new THREE.AnimationMixer(gltf.scene);
  mixer.clipAction(clip).play();
  const meshes = [];
  gltf.scene.traverse((o) => { if (o.isSkinnedMesh) meshes.push(o); });
  let spikes = 0;
  for (const time of [.14, .56, .84, .98, 1.12, 1.26, 1.4, 1.54]) {
    mixer.setTime(time); gltf.scene.updateMatrixWorld(true);
    for (const mesh of meshes) {
      mesh.skeleton.update();
      const p = mesh.geometry.attributes.position;
      const posed = Array.from({ length: p.count }, (_, i) => mesh.getVertexPosition(i, new THREE.Vector3()));
      const index = mesh.geometry.index;
      const a = new THREE.Vector3(), b = new THREE.Vector3();
      for (let i=0; i<index.count; i+=3) {
        for (let j=0; j<3; j++) {
          const ai=index.getX(i+j), bi=index.getX(i+(j+1)%3);
          const before=a.fromBufferAttribute(p,ai).distanceTo(b.fromBufferAttribute(p,bi));
          const after=posed[ai].distanceTo(posed[bi]);
          if (after>.10 && after>before*8) spikes++;
        }
      }
    }
  }
  assert.equal(spikes, 0, `${spikes} edges stretch into visible spikes`);
});

test('actual skeleton blends walking/running, jumps, lands and can jump again', async () => {
  const gltf = await model();
  const character = buildEmbeddedCharacter(gltf, 1.8);
  const bounds = new THREE.Box3().setFromObject(character.root, true);
  assert.ok(Math.abs(bounds.max.y - bounds.min.y - 1.8) < 1e-5);
  assert.ok(Math.abs(bounds.min.y) < 1e-5);
  const player = new Player(new THREE.Scene(), character);
  const world = { groundHeight: () => 0, pushSphere: () => false };
  const car = { position: new THREE.Vector3(1000,0,1000), yaw: 0, halfWidth: 1, halfLength: 2 };
  const input = (forward, running, jump = false) => ({
    axis: (_, positive) => positive === KEYS.forward ? forward : 0,
    down: () => running,
    justPressed: (key) => key === 'Space' && jump,
  });
  const step = (frames, controls) => {
    for (let i=0; i<frames; i++) player.update(1/60, controls, 0, world, car);
  };
  step(120, input(1, false));
  assert.ok(character.rig.clipState().Walk > .99);
  const leg = gltf.scene.getObjectByName('LeftUpLeg');
  const pose = leg.quaternion.clone();
  step(15, input(1, false));
  assert.ok(pose.angleTo(leg.quaternion) > .05, 'the actual leg bone must move');
  step(120, input(1, true));
  assert.ok(character.rig.clipState().Run > .99);
  step(1, input(1, true, true));
  step(10, input(1, true));
  assert.ok(player.position.y > .7);
  assert.ok(character.rig.clipState().Jump > .9);
  step(90, input(0, false));
  assert.ok(player.onGround);
  assert.equal(player.position.y, 0);
  assert.ok(character.rig.clipState().Idle > .99);
  character.rig.applyReference(.1);
  step(120, input(1, false));
  assert.ok(character.rig.clipState().Walk > .99, 'locomotion resumes after the reference preview');
  step(1, input(0, false, true));
  assert.ok(character.rig.clipState().jumpTime < .04);
  player.aiming = true;
  step(10, input(0, false));
  gltf.scene.traverse((o) => {
    if (o.isBone) assert.ok(o.quaternion.toArray().every(Number.isFinite));
    if (o.isSkinnedMesh) {
      o.computeBoundingBox();
      assert.ok(o.boundingBox.min.toArray().every(Number.isFinite));
      assert.ok(o.boundingBox.max.toArray().every(Number.isFinite));
    }
  });
});

test('an incomplete model fails explicitly instead of silently losing an animation', async () => {
  const gltf = await model();
  gltf.animations = gltf.animations.filter((clip) => clip.name !== 'Run');
  assert.throws(() => buildEmbeddedCharacter(gltf), /Run/);
});
