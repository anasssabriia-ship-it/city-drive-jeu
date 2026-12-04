import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as THREE from 'three';
import {retexture} from '../src/retexture.js';
import {subtleWear} from '../src/surfaceFx.js';
THREE.TextureLoader.prototype.load=()=>new THREE.Texture();
function surface(wear) {
 const mesh=new THREE.Mesh(new THREE.PlaneGeometry(8,.15).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial());
 mesh.name='markings_white';mesh.updateMatrixWorld(true);
 retexture(mesh,[{match:/markings_white/,color:'#f0f0ea',roughness:.7,layer:5,...(wear?{wear}:{})}]);return mesh;
}
for(const kind of ['paint','curb']) test(`${kind}: preserve palette, opaque rendering, geometry and material count`,()=>{
 const before=surface(),after=surface(kind),a=after.material[0],b=before.material[0];
 assert.deepEqual(a.color.toArray(),b.color.toArray());assert.equal(a.opacity,b.opacity);
 assert.equal(a.transparent,false);assert.equal(a.depthWrite,true);assert.equal(a.map,null);
 assert.equal(after.material.length,before.material.length);
 assert.deepEqual(after.geometry.attributes.position.array,before.geometry.attributes.position.array);
 const s={uniforms:{},vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader};
 a.onBeforeCompile(s,{});
 assert.match(s.fragmentShader,/wearNear/);assert.match(s.fragmentShader,/fwidth\(wearPoint\)/);
 assert.doesNotMatch(s.fragmentShader,/discard|texture2D\(/);
 assert.notEqual(a.customProgramCacheKey(),b.customProgramCacheKey());
});
test('different wear variants cannot share a shader program',()=>{
 const a=new THREE.MeshStandardMaterial(),b=a.clone();subtleWear(a,'paint');subtleWear(b,'curb');assert.notEqual(a.customProgramCacheKey(),b.customProgramCacheKey());
});
