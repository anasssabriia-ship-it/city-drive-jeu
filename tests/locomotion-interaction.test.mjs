import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { FollowCamera } from '../src/camera.js';
const ground={groundHeight:()=>0,pushSphere:()=>false,raycast:()=>null};

test('look input is applied once, aim uses the current frame and recoil recovers upward',()=>{
  const camera=new THREE.PerspectiveCamera(),follow=new FollowCamera(camera,ground);
  const keys={mouseDX:80,mouseDY:-20,lastMouseTime:performance.now()};
  follow.updateLook(1/60,keys);const yaw=follow.yaw,direction=follow.direction();
  follow.update(1/60,keys,{target:new THREE.Vector3(),height:1.6,distance:3,lookUpdated:true});
  assert.equal(follow.yaw,yaw);
  assert.ok(camera.getWorldDirection(new THREE.Vector3()).distanceTo(direction)<1e-6);
  const before=direction.y;follow.kick(.8);assert.ok(follow.direction().y>before);
  for(let i=0;i<100;i++)follow.updateLook(1/60,{mouseDX:0,mouseDY:0,lastMouseTime:performance.now()});
  assert.ok(follow.recoilPitch<1e-7);
});
