import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { Crowd } from '../src/crowd.js';
import { cpuModule } from './helpers/cpu-modules.mjs';
import { crowdFixture } from './helpers/crowd-fixture.mjs';
const { Crowd: Before } = await cpuModule('render-backups/animation_20261029/src/crowd.js');

function compare(a, b) {
  a.draw(); b.draw();
  for (const name of Object.keys(a.meshes)) {
    const old = a.meshes[name], current = b.meshes[name];
    assert.equal(current.count, old.count, name);
    assert.deepEqual(current.instanceMatrix.array.subarray(0, current.count * 16), old.instanceMatrix.array.subarray(0, old.count * 16), name);
    if (old.count) assert.deepEqual(current.instanceColor.array.subarray(0, current.count * 3), old.instanceColor.array.subarray(0, old.count * 3), name);
  }
}

test('all crowd poses, clothing, aiming, falling, and animated transforms match the original exactly', () => {
  const a = crowdFixture(Before), b = crowdFixture(Crowd);
  for (let frame = 0; frame < 80; frame++) {
    for (const crowd of [a, b]) for (const h of crowd.people) {
      h.phase += .08; h.pos.x += .01; h.yaw -= .02;
      if (h.state === 'down') h.downT -= .005;
    }
    compare(a, b);
  }
});

test('slot changes, new people and colour edits in place are reflected after removal and reappearance', () => {
  const a = crowdFixture(Before, 20), b = crowdFixture(Crowd, 20);
  compare(a, b);
  for (const crowd of [a, b]) {
    crowd.people.reverse(); crowd.people.splice(3, 4);
    crowd.people[0].colors.skin.setRGB(.1, .5, .8);
    crowd.people[2].colors.top.setRGB(.4, .6, .1);
    crowd.people.push(crowd.newPerson({ p: new THREE.Vector3(1, 2, 3), yaw: .9 }, 'cop'));
  }
  compare(a, b);
  const oldPeople = a.people, people = b.people;
  a.people = []; b.people = []; compare(a, b);
  a.people = oldPeople; b.people = people; compare(a, b);
});

test('stable appearances do not cause repeated colour writes or buffer revisions while the poses animate', () => {
  const crowd = crowdFixture(Crowd); crowd.draw();
  const versions = Object.values(crowd.meshes).map((m) => m.instanceColor?.version);
  for (const m of Object.values(crowd.meshes)) m.setColorAt = () => assert.fail('redundant colour copy');
  for (let i = 0; i < 100; i++) {
    for (const h of crowd.people) h.phase += .1;
    crowd.draw();
  }
  assert.deepEqual(Object.values(crowd.meshes).map((m) => m.instanceColor?.version), versions);
});

test('drawing reuses scratch matrices and performs no Matrix4/Vector3 clones', () => {
  const crowd = crowdFixture(Crowd, 110), pool = crowd.drawState.pool.slice();
  const oldMatrix = THREE.Matrix4.prototype.clone, oldVector = THREE.Vector3.prototype.clone;
  THREE.Matrix4.prototype.clone = THREE.Vector3.prototype.clone = () => assert.fail('temporary clone in draw');
  try { for (let i = 0; i < 50; i++) crowd.draw(); }
  finally { THREE.Matrix4.prototype.clone = oldMatrix; THREE.Vector3.prototype.clone = oldVector; }
  assert.deepEqual(crowd.drawState.pool, pool);
});
