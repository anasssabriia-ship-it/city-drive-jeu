import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import * as THREE from 'three';
import {streamingShaderGroup} from '../src/streamingShaders.js';

const recipes=JSON.parse(await readFile(new URL('../src/streamingShaderRecipes.json',import.meta.url),'utf8'));

test('startup representatives cover map shader hooks with tiny private geometry and textures',()=>{
 const group=streamingShaderGroup(recipes),textures=new Set();let bytes=0;
 assert.equal(group.parent,null);assert.equal(group.children.length,recipes.length);
 for(const [i,mesh] of group.children.entries()){
  const r=recipes[i],m=mesh.material;
  assert.equal(m.type,r.material.type);assert.equal(!!mesh.isInstancedMesh,r.instanced);
  assert.equal(m.side,r.material.side);assert.equal(m.alphaTest,r.material.alphaTest);
  assert.equal(m.vertexColors,r.material.vertexColors);
  assert.equal(!!mesh.instanceColor,!!r.instanceColor);
  for(const [key,spec] of Object.entries(r.material.maps)){
   const t=m[key];textures.add(t);assert.equal(t.image.width,1);assert.equal(t.image.height,1);
   assert.equal(t.channel,spec.channel);assert.equal(t.colorSpace,spec.colorSpace);
  }
  if(r.effect!=='flag')for(const [key,size] of Object.entries(r.attributes))assert.equal(mesh.geometry.attributes[key].itemSize,size);
  const key=m.customProgramCacheKey();
  assert.ok(r.effect==='plain'?key===THREE.Material.prototype.onBeforeCompile.toString():
   r.effect==='flag'?key==='flagWave':r.effect==='wall'?key.endsWith('fx-lmwall-0.7-2'):
   r.effect==='room'?key.endsWith('fx-rooms'):r.effect==='shop'?key.endsWith('fx-rooms-metal'):
   key.endsWith('|natural-v1:'+(r.effect==='leaf'?1:0)));
  const lib=THREE.ShaderLib[m.isMeshStandardMaterial?'physical':'basic'];
  const shader={vertexShader:lib.vertexShader,fragmentShader:lib.fragmentShader,uniforms:{}};
  m.onBeforeCompile(shader,{});
  assert.ok(!shader.fragmentShader.includes('undefined'));assert.ok(!shader.vertexShader.includes('undefined'));
  for(const a of Object.values(mesh.geometry.attributes))bytes+=a.array.byteLength;
 }
 assert.ok(bytes<100000);assert.ok(textures.size<10);
});

test('unknown recipes fail explicitly instead of silently warming a different shader',()=>{
 assert.throws(()=>streamingShaderGroup([{...recipes[0],material:{...recipes[0].material,type:'Unsupported'}}]),/Unsupported/);
 assert.throws(()=>streamingShaderGroup([{...recipes[0],effect:'Unsupported'}]),/Unsupported/);
});
