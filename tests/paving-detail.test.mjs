import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import * as THREE from 'three';
import {retexture} from '../src/retexture.js';
const loaded=[];
THREE.TextureLoader.prototype.load = (path) => {
  loaded.push(path);const t=new THREE.Texture();t.name=path;return t;
};
// Codex's photo-atlas layout (2026-10-30), kept to test the colorDetail shader;
// the game now uses Claude's drawn paving (tools/touche_claude/esplanade_hassan2)
const layout=JSON.parse(await readFile(new URL('../old/src_20261030/esplanade_layout_codex.json',import.meta.url),'utf8'));
function ground(surface,x=100,z=-280) {
  const g=new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute([
    x,0,z,x,0,z+2,x+2,0,z],3));
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial());m.name='test_paving';m.updateMatrixWorld(true);
  retexture(m,[{...surface,match:/test_paving/}]);return m;
}
function shader(material) {
  const s={vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader,uniforms:{}};
  material.onBeforeCompile(s,{});return s;
}
test('the actual plaza keeps its macro UV field and uses a separate 4 m detail field',()=>{
  const m=ground(layout);const p=m.geometry.attributes.position,u=m.geometry.attributes.uv;
  for(let i=0;i<p.count;i++) {
    assert.equal(u.getX(i),Math.fround(p.getX(i)/512));
    assert.equal(u.getY(i),Math.fround(p.getZ(i)/512));
  }
  const mat=m.material[0];assert.equal(mat.map.name,layout.texture);
  assert.deepEqual(mat.map.repeat.toArray(),[1,1]);
  assert.deepEqual(mat.normalMap.repeat.toArray(),[128,128]);
  assert.deepEqual(mat.roughnessMap.repeat.toArray(),[128,128]);
  assert.equal(mat.normalMap.name,'assets/textures/esplanade_hassan2/detail_n.jpg');
  assert.equal(mat.map.anisotropy,16);assert.equal(mat.map.generateMipmaps,true);
  const s=shader(mat);
  assert.deepEqual(s.uniforms.pavingDetailRepeat.value.toArray(),[128,128]);
  assert.equal(s.uniforms.pavingColorDetail.value.name,layout.pbr.colorDetail);
  assert.equal(s.uniforms.pavingColorDetail.value.colorSpace,THREE.NoColorSpace);
  assert.deepEqual(s.uniforms.pavingDetailFade.value.toArray(),[12,60]);
  assert.match(s.fragmentShader,/texture2D\(pavingColorDetail, vMapUv \* pavingDetailRepeat\)/);
  assert.match(s.fragmentShader,/length\(vViewPosition\)/);
  assert.match(s.fragmentShader,/#include <map_fragment>/);
  assert.match(s.fragmentShader,/#include <normal_fragment_maps>/);
});
test('adjacent pieces share the same near-detail phase, including negative world UVs',()=>{
  const a=ground(layout,-2,-2),b=ground(layout,0,-2);
  const ua=a.geometry.attributes.uv,ub=b.geometry.attributes.uv;
  assert.equal(ua.getX(2),ub.getX(0));assert.equal(ua.getY(2),ub.getY(0));
  assert.equal(a.material[0].map,b.material[0].map);
  assert.equal(a.material[0].normalMap,b.material[0].normalMap);
  assert.equal(shader(a.material[0]).uniforms.pavingColorDetail.value,shader(b.material[0]).uniforms.pavingColorDetail.value);
});
test('ordinary road materials retain their PBR directory, UV scale and shader',()=>{
  const m=ground({texture:'assets/textures/road/asphalt.jpg',size:[16.2,8.1],worldSpace:true,
    pbr:{normal:.8,detail:'asphalt026c',repeat:[8,4]}});
  assert.equal(m.material[0].normalMap.name,'assets/textures/pbr/asphalt026c_n.jpg');
  assert.equal(m.material[0].map.anisotropy,8);
  assert.doesNotMatch(shader(m.material[0]).fragmentShader,/pavingColorDetail/);
});
test('near paving modulation composes with the wet-weather shader',()=>{
  const m=ground({...layout,fx:'wet',ground:'plain'});
  const s=shader(m.material[0]);
  assert.match(s.fragmentShader,/pavingColorDetail/);assert.match(s.fragmentShader,/fxDamp/);
  assert.match(m.material[0].customProgramCacheKey(),/paving-colour-detail-v1/);
  assert.ok(!loaded.some(p=>p.includes('pbr/assets/')));
});
