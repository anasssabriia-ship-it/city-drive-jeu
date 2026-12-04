import * as THREE from 'three';
import {reliefPlacementsAsync} from './facadeRelief.js';
import {photoPlacementsAsync} from './photoFacadeRelief.js';

// A tile is 1km wide. Giving its first 192 windows the entire budget left
// many streets with no visible detail. Keep compact candidate matrices and
// allocate the SAME finite GPU budget to the windows near the moving player.
const controllers=new WeakMap(),rootControllers=new WeakMap();
const STRIDE=17,CELL=32;
export class NearbyFacadeDetails {
 constructor(parent,batches,{max=192,maxBatches=8,radius=105,step=6}={}){
  this.parent=parent;this.models=[...batches.keys()];this.max=max;this.radius=radius;this.step=step;
  this.last=new THREE.Vector3(Infinity,0,Infinity);this.grid=new Map();this.slots=[];
  let count=0;for(const list of batches.values())count+=list.length;
  this.data=new Float32Array(count*STRIDE);let cursor=0,id=0;
  for(const [model,list] of batches){
   for(const matrix of list){this.data.set(matrix.elements,cursor*STRIDE);this.data[cursor*STRIDE+16]=id;
    const key=`${Math.floor(matrix.elements[12]/CELL)},${Math.floor(matrix.elements[14]/CELL)}`;
    if(!this.grid.has(key))this.grid.set(key,[]);this.grid.get(key).push(cursor++);
   }id++;
  }
  for(let i=0;i<Math.min(maxBatches,this.models.length);i++){
   const model=this.models[i],mesh=new THREE.InstancedMesh(model.geometry,model.material,max);
   mesh.count=0;mesh.visible=false;mesh.castShadow=false;mesh.receiveShadow=true;
   mesh.name='nearby_facade_detail';mesh.userData.noMerge=true;
   // The tile resource accountant already tracks this typed CPU buffer on
   // instanced meshes; it is not uploaded as a vertex attribute.
   if(i===0)mesh.userData.matrices=this.data;
   parent.add(mesh);this.slots.push(mesh);
  }
  this.stats={candidates:count,candidateBytes:this.data.byteLength,windows:0,draws:0,triangles:0,updates:0};
  parent.userData.facadeRelief=this.stats;controllers.set(parent,this);
 }
 update(position,force=false){
  if(!force&&Math.hypot(position.x-this.last.x,position.z-this.last.z)<this.step)return false;
  this.last.copy(position);const candidates=[],r=this.radius,r2=r*r,d=this.data;
  for(let x=Math.floor((position.x-r)/CELL);x<=Math.floor((position.x+r)/CELL);x++){
   for(let z=Math.floor((position.z-r)/CELL);z<=Math.floor((position.z+r)/CELL);z++){
    for(const i of this.grid.get(`${x},${z}`)??[]){
     const base=i*STRIDE,dx=position.x-d[base+12],dz=position.z-d[base+14],distance=dx*dx+dz*dz;
     if(distance>r2||dx*d[base+8]+dz*d[base+10]<-.2)continue;
     candidates.push({i,id:d[base+16],distance});
    }
   }
  }
  candidates.sort((a,b)=>a.distance-b.distance||a.i-b.i);
  const chosen=new Map();let windows=0;
  for(const c of candidates){
   if(windows===this.max)break;
   if(!chosen.has(c.id)){if(chosen.size===this.slots.length)continue;chosen.set(c.id,[]);}
   chosen.get(c.id).push(c.i);windows++;
  }
  let index=0,triangles=0;
  for(const [modelId,indices] of chosen){
   const slot=this.slots[index++],model=this.models[modelId];slot.geometry=model.geometry;slot.material=model.material;
   slot.count=indices.length;slot.visible=true;
   indices.forEach((i,k)=>slot.instanceMatrix.array.set(d.subarray(i*STRIDE,i*STRIDE+16),k*16));
   slot.instanceMatrix.needsUpdate=true;slot.boundingSphere=null;slot.computeBoundingSphere();
   triangles+=indices.length*(model.geometry.index?.count??model.geometry.attributes.position.count)/3;
  }
  for(;index<this.slots.length;index++){this.slots[index].count=0;this.slots[index].visible=false;}
  Object.assign(this.stats,{windows,draws:chosen.size,triangles,updates:this.stats.updates+1});return true;
 }
}
export async function prepareNearbyFacadeDetails(parent,meshes,options={}){
 const candidateOptions={...options,max:options.candidateMax??8192};
 const photo=await photoPlacementsAsync(meshes,candidateOptions),procedural=await reliefPlacementsAsync(meshes,candidateOptions);
 const controller=new NearbyFacadeDetails(parent,new Map([...photo.batches,...procedural.batches]),options);
 controller.stats.candidateLimitReached=photo.count===candidateOptions.max||procedural.count===candidateOptions.max;
 return controller;
}
export function updateFacadeDetails(root,position,force=false){
 let list=rootControllers.get(root);
 if(!list){list=[];root.traverse(o=>{const c=controllers.get(o);if(c)list.push(c)});rootControllers.set(root,list);}
 for(const c of list)c.update(position,force);
}

// (2026-11-09) One visible instanced mesh per facade detail model under root, for the shader precompile
// (main.js CITY.precompile): the 8 slots are hidden and take each model's material in turn as the player moves,
// and compileAsync skips hidden objects, so each model's instanced variant was compiled at its first use
// while driving (100-160 ms GetProgramInfoLog stalls near the mosque).
export function facadeWarmMeshes(root){
 const out=[],seen=new Set();
 root.traverse(o=>{const c=controllers.get(o);if(!c)return;
  for(const m of c.models){if(seen.has(m.material))continue;seen.add(m.material);
   const im=new THREE.InstancedMesh(m.geometry,m.material,1);im.receiveShadow=true;im.castShadow=false;im.frustumCulled=false;out.push(im);}});
 return out;
}
