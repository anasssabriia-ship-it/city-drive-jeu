import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { pedestrianTextures,pedestrianMaterial } from '../src/crowdAppearance.js';
import { Crowd } from '../src/crowd.js';

test('pedestrians share deterministic cloth, denim, skin and face textures with a modest allocation',()=>{
  const textures=pedestrianTextures();assert.equal(textures,pedestrianTextures());
  let bytes=0;
  for(const t of Object.values(textures)) {
    assert.ok(t.isDataTexture);assert.equal(t.colorSpace,THREE.SRGBColorSpace);
    assert.ok(t.generateMipmaps);bytes+=t.image.data.byteLength;
    let low=255,high=0;
    for(let i=0;i<t.image.data.length;i+=4){low=Math.min(low,t.image.data[i]);high=Math.max(high,t.image.data[i]);}
    assert.ok(high-low>8,t.name);
  }
  assert.ok(bytes<600000,bytes);
});

test('face pigmentation stays opaque and preserves eyes across all per-person skin colours',()=>{
  const mat=pedestrianMaterial('head');assert.equal(mat.transparent,false);assert.equal(mat.alphaTest,0);
  const shader={fragmentShader:THREE.ShaderLib.standard.fragmentShader};mat.onBeforeCompile(shader);
  assert.match(shader.fragmentShader,/mix\(sampledDiffuseColor.rgb, diffuseColor.rgb \* sampledDiffuseColor.rgb, sampledDiffuseColor.a\)/);
  assert.doesNotMatch(shader.fragmentShader,/diffuseColor \*= sampledDiffuseColor/);
  assert.ok(mat.map.image.data.some((v,i)=>i%4===3&&v===0));
});

test('adding visible texture detail retains the same 12 instanced body-part meshes and shared maps',()=>{
  const crowd=new Crowd(new THREE.Scene(),{},{}),other=new Crowd(new THREE.Scene(),{},{});
  assert.equal(Object.keys(crowd.meshes).length,12);
  assert.equal(crowd.meshes.head.material.map,other.meshes.head.material.map);
  assert.equal(crowd.meshes.leg.material.map,pedestrianTextures().denim);
  assert.equal(crowd.meshes.torso.material.map,pedestrianTextures().cloth);
});
