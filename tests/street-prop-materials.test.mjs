import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
const requests=[];T.TextureLoader.prototype.load=function(url){requests.push(url);return new T.Texture();};
const {finishStreetMaterial}=await import('../src/streetPropMaterials.js');
test('furniture finish retains paint, emission and metalness and shares its maps',()=>{
 const a=new T.MeshStandardMaterial({color:'#2f6b3d',emissive:'#123456',emissiveIntensity:.6,metalness:.6,roughness:.5}),b=a.clone();const color=a.color.clone(),emission=a.emissive.clone();
 finishStreetMaterial(a,'coat');finishStreetMaterial(b,'coat');
 assert.ok(a.color.equals(color));assert.ok(a.emissive.equals(emission));assert.equal(a.emissiveIntensity,.6);assert.equal(a.metalness,.6);assert.ok(a.roughness>=.5);
 assert.equal(a.map,b.map);assert.equal(a.normalMap,b.normalMap);assert.equal(a.roughnessMap,b.roughnessMap);assert.equal(requests.length,3);
 assert.equal(a.map.colorSpace,T.SRGBColorSpace);assert.equal(a.normalMap.colorSpace,T.NoColorSpace);assert.equal(a.roughnessMap.colorSpace,T.NoColorSpace);assert.equal(a.map.wrapS,T.RepeatWrapping);
});
test('wood and bare metal reuse three small profile maps without a shader hook',()=>{
 for(const kind of ['wood','metal']){const a=new T.MeshStandardMaterial(),b=new T.MeshStandardMaterial();const hook=a.onBeforeCompile;finishStreetMaterial(a,kind);finishStreetMaterial(b,kind);assert.equal(a.onBeforeCompile,hook);assert.equal(a.map,b.map);assert.equal(a.normalMap,b.normalMap);assert.ok(a.normalScale.x>0&&a.normalScale.x<.3);}
 assert.equal(requests.length,9);assert.ok(requests.every(p=>p.startsWith('assets/textures/mobilier/')));
});
