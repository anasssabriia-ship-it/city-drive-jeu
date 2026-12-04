import * as THREE from 'three';
import {naturalMaterial} from './naturalMaterials.js';
import {landmarkWall,interiorGlass} from './surfaceFx.js';
import {flagWave} from './flagWave.js';

// Tiny representatives of the materials encountered outside the spawn area.
// Compile these during loading: KHR_parallel_shader_compile still lets the
// GPU driver block presentation while it compiles a new streamed program.
// Keep this group alive (outside the scene) so Three.js retains its programs.
export function streamingShaderGroup(recipes) {
 const group=new THREE.Group();group.name='streaming_shader_warmup';
 const textures=new Map();
 const texture=spec=>{
  const key=JSON.stringify(spec);
  if(!textures.has(key)){
   const t=new THREE.DataTexture(new Uint8Array([128,128,255,255]),1,1);
   Object.assign(t,spec);t.needsUpdate=true;textures.set(key,t);
  }
  return textures.get(key);
 };
 const detail=texture({channel:0,colorSpace:'',mapping:THREE.UVMapping});
 for(const recipe of recipes){
  const {type,maps,...fields}=recipe.material;
  const Constructor={MeshStandardMaterial:THREE.MeshStandardMaterial,MeshPhysicalMaterial:THREE.MeshPhysicalMaterial,MeshBasicMaterial:THREE.MeshBasicMaterial}[type];
  if(!Constructor)throw Error('Unsupported warmup material '+type);
  let material=new Constructor(fields);
  for(const [key,spec] of Object.entries(maps))material[key]=texture(spec);
  const geometry=new THREE.BufferGeometry();
  for(const [key,size] of Object.entries(recipe.attributes)){
   const data=new Float32Array(3*size);
   if(key==='position')data.set([0,0,0,1,0,0,0,1,0]);
   else if(key==='normal')data.set([0,0,1,0,0,1,0,0,1]);
   else if(key.startsWith('uv'))data.set([0,0,1,0,0,1]);
   else data.fill(1);
   geometry.setAttribute(key,new THREE.BufferAttribute(data,size));
  }
  if(recipe.effect==='leaf'||recipe.effect==='bark')naturalMaterial(material,{leaf:recipe.effect==='leaf'});
  else if(recipe.effect==='wall')landmarkWall(material,detail,{strength:.7,dirt:2});
  else if(recipe.effect==='room')interiorGlass(material,detail);
  else if(recipe.effect==='shop')interiorGlass(material,detail,{mask:'metal',room:[4.5,5.6,5],light:1.8});
  else if(recipe.effect!=='plain'&&recipe.effect!=='flag')throw Error('Unsupported warmup effect '+recipe.effect);
  // Apply the captured flags after the hooks, just as the actual final
  // material is passed to the renderer (including authored alpha testing).
  Object.assign(material,fields);
  const mesh=recipe.instanced?new THREE.InstancedMesh(geometry,material,1):new THREE.Mesh(geometry,material);
  if(recipe.instanceColor)mesh.instanceColor=new THREE.InstancedBufferAttribute(new Float32Array([1,1,1]),3);
  if(recipe.effect==='flag'){
   material.name='drapeau';flagWave(mesh);
   if(mesh.geometry!==geometry)geometry.dispose();
   material.dispose();material=mesh.material;
  }
  mesh.frustumCulled=false;group.add(mesh);
 }
 return group;
}
