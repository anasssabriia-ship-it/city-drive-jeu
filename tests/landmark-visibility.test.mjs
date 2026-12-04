import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {LandmarkVisibility} from '../src/landmarkVisibility.js';
const camera=()=>{const c=new THREE.PerspectiveCamera(60,1,.1,100);c.position.set(0,3,10);c.lookAt(0,3,0);c.updateMatrixWorld();return c};
const landmark=(x,y,z)=>({root:new THREE.Group(),bounds:new THREE.Box3(new THREE.Vector3(x-1,y-1,z-1),new THREE.Vector3(x+1,y+1,z+1)),spinners:[]});

test('only hierarchies outside the view are hidden, and rotation restores them immediately',()=>{
  const c=camera(),front=landmark(0,3,0),back=landmark(0,3,30),side=landmark(100,3,0);
  const visibility=new LandmarkVisibility([front,back,side]);visibility.update(c,null,false);
  assert.equal(front.root.visible,true);assert.equal(back.root.visible,false);assert.equal(side.root.visible,false);
  assert.equal(visibility.stats.hidden,2);
  c.lookAt(0,3,40);visibility.update(c,null,false);assert.equal(back.root.visible,true);assert.equal(front.root.visible,false);
  visibility.reset();assert.ok([front,back,side].every(l=>l.root.visible));
});
test('offscreen sun-shadow casters stay visible even when the camera cannot see their geometry',()=>{
  const c=camera(),caster=landmark(0,3,30),far=landmark(300,3,0);
  const sun=new THREE.DirectionalLight();sun.castShadow=true;sun.position.set(0,60,0);sun.target.position.set(0,0,0);
  Object.assign(sun.shadow.camera,{left:-45,right:45,top:45,bottom:-45,near:1,far:100});sun.shadow.camera.updateProjectionMatrix();
  const v=new LandmarkVisibility([caster,far]);v.update(c,sun,true);
  assert.equal(caster.root.visible,true);assert.equal(far.root.visible,false);
  v.update(c,sun,false);assert.equal(caster.root.visible,false);
});
test('explicit hidden roots and moving parts are preserved; detached cached roots restore correctly',()=>{
  const c=camera(),hidden=landmark(0,3,0),spinning=landmark(300,3,0),cached=landmark(300,3,0);
  hidden.root.visible=false;spinning.spinners=[new THREE.Group()];
  const v=new LandmarkVisibility([hidden,spinning,cached]);v.update(c,null,false);
  assert.equal(hidden.root.visible,false);assert.equal(spinning.root.visible,true);assert.equal(cached.root.visible,false);
  const root=cached.root;cached.root=null;v.update(c,null,false);cached.root=root;
  cached.bounds.translate(new THREE.Vector3(-300,0,0));v.update(c,null,false);assert.equal(root.visible,true);
  v.reset();assert.equal(hidden.root.visible,false);
});

test('lights or deforming roots marked unbounded remain active beyond the camera, and bounds stay immutable',()=>{
  const c=camera(),lightRoot=landmark(300,3,0),staticRoot=landmark(300,3,0);
  lightRoot.visibilityUnbounded=true;
  const before=staticRoot.bounds.clone(),v=new LandmarkVisibility([lightRoot,staticRoot]);v.update(c,null,false);
  assert.equal(lightRoot.root.visible,true);assert.equal(staticRoot.root.visible,false);
  assert.ok(staticRoot.bounds.equals(before));
});
