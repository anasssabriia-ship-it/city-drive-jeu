import * as THREE from 'three';
const prepared=new WeakMap();
const LEAF=/leaf|leaves|foliage|frond|palme|lft|crown/i;
// Biological surfaces are dielectric. Retain albedo/UVs/maps, even if the
// generated PBR atlas carries spurious metalness. Thin foliage receives a
// small wrapped diffuse response; specular light and global lighting stay intact.
export function naturalMaterial(material,{leaf=null}={}) {
 if(!material)return material;
 const foliage=leaf??(material.transparent||material.alphaTest>0||LEAF.test(material.name??''));
 if(material.map)material.map.anisotropy=Math.max(material.map.anisotropy,8);
 if(material.transparent){material.transparent=false;material.alphaTest=Math.max(material.alphaTest,.4);material.depthWrite=true;}
 if(foliage)material.side=THREE.DoubleSide;
 if(!material.isMeshStandardMaterial)return material;
 material.metalness=0;material.roughness=Math.max(material.roughness,.75);
 if(prepared.has(material)){
  const state=prepared.get(material);if(foliage&&!state.leaf){state.leaf=true;material.needsUpdate=true;}return material;
 }
 const state={leaf:foliage};prepared.set(material,state);
 const before=material.onBeforeCompile,key=material.customProgramCacheKey.bind(material);
 material.onBeforeCompile=(shader,renderer)=>{
  before?.call(material,shader,renderer);
  shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor=max(roughnessFactor,0.72);');
  if(state.leaf){
   const physical=THREE.ShaderChunk.lights_physical_pars_fragment.replace(
    'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
    `float naturalWrap = saturate((dot(geometryNormal,directLight.direction)+0.18)/1.18);
     reflectedLight.directDiffuse += naturalWrap * directLight.color * BRDF_Lambert(material.diffuseColor);`);
   shader.fragmentShader=shader.fragmentShader.replace('#include <lights_physical_pars_fragment>',physical);
  }
 };
 material.customProgramCacheKey=()=>key()+`|natural-v1:${state.leaf?1:0}`;material.needsUpdate=true;return material;
}
