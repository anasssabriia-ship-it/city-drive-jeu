import * as THREE from 'three';

// The distant traffic mesh used to give tyres, chrome and plastics one
// identical finish. Two normalized bytes per vertex retain their authored
// roughness/metalness without restoring all the original draw calls/maps.
export function retainTrafficFinish(geometry,material,average=()=>new THREE.Color(1,1,1)) {
 const rough=(material.roughness??1)*(material.roughnessMap?average(material.roughnessMap).g:1);
 const metal=(material.metalness??0)*(material.metalnessMap?average(material.metalnessMap).b:1);
 const values=new Uint8Array(geometry.attributes.position.count*2);
 for(let i=0;i<values.length;i+=2){values[i]=Math.round(THREE.MathUtils.clamp(rough,0,1)*255);values[i+1]=Math.round(THREE.MathUtils.clamp(metal,0,1)*255);}
 geometry.setAttribute('trafficFinish',new THREE.Uint8BufferAttribute(values,2,true));
}
export function farTrafficMaterial(){
 const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:1,metalness:1});
 m.onBeforeCompile=shader=>{
  shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nattribute vec2 trafficFinish;\nvarying vec2 vTrafficFinish;').replace('#include <begin_vertex>','#include <begin_vertex>\nvTrafficFinish=trafficFinish;');
  shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vTrafficFinish;').replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\nroughnessFactor *= vTrafficFinish.x;').replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>\nmetalnessFactor *= vTrafficFinish.y;');
 };
 m.customProgramCacheKey=()=> 'traffic-finish-v1';return m;
}
