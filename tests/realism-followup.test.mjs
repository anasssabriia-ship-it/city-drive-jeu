import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { flatWorld } from './helpers/driving-fixture.mjs';
import { FollowCamera } from '../src/camera.js';
import { WorldCollider } from '../src/collision.js';

const near=(a,b,e=1e-6)=>assert.ok(Math.abs(a-b)<e,`${a} != ${b}`);

const keys={mouseDX:0,mouseDY:0,lastMouseTime:performance.now()};
function camera(world=flatWorld) {
  const cam=new THREE.PerspectiveCamera(60,16/9,.1,100),follow=new FollowCamera(cam,world);follow.pitch=0;
  const update=(options={})=>follow.update(1/60,keys,{target:new THREE.Vector3(),height:1.6,distance:4,...options});
  return {cam,follow,update};
}

test('camera pull-in is immediate but recovery after an obstacle is progressive',()=>{
  let blocked=true;
  const f=camera({...flatWorld,raycast:()=>blocked?1:null});f.update();
  assert.ok(f.follow.clearDistance<1);
  blocked=false;f.update();assert.ok(f.follow.clearDistance>1&&f.follow.clearDistance<1.5);
  for(let i=0;i<240;i++)f.update();assert.ok(f.follow.clearDistance>3.99);
});

test('an obstacle closer than the old 0.5m minimum cannot put the camera beyond the wall',()=>{
  const f=camera({...flatWorld,raycast:()=>.3});f.update();
  assert.ok(f.cam.position.z>-.3);assert.ok(f.cam.position.z<0);
});

test('near-plane corners detect a narrow obstacle missed by the centre ray',()=>{
  const geometry=new THREE.BoxGeometry(.06,2,.08).translate(.055,1.6,-3).toNonIndexed();
  const world=new WorldCollider(geometry),f=camera(world);
  assert.equal(world.raycast(new THREE.Vector3(0,1.6,0),new THREE.Vector3(0,0,-1),4),null);
  f.update();assert.ok(f.follow.clearDistance<3.1,f.follow.clearDistance);
  geometry.dispose();
});

test('the over-shoulder focus cannot pass through a wall next to the player',()=>{
  const geometry=new THREE.BoxGeometry(.06,4,10).translate(-.3,1.5,0).toNonIndexed();
  const f=camera(new WorldCollider(geometry));f.update({side:-.7});
  assert.ok(f.follow.focus.x>-.27);assert.ok(f.cam.position.x>-.27);
  geometry.dispose();
});

test('aim zoom changes the FOV smoothly and releases to the original user FOV',()=>{
  const f=camera();f.update({aiming:true});assert.ok(f.cam.fov<60&&f.cam.fov>52);
  for(let i=0;i<120;i++)f.update({aiming:true});near(f.cam.fov,52,.001);
  f.update();assert.ok(f.cam.fov>52&&f.cam.fov<60);
  for(let i=0;i<120;i++)f.update();near(f.cam.fov,60,.001);
});
