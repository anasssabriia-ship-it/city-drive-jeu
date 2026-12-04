import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as THREE from 'three';
import {reliefPlacements,buildFacadeRelief} from '../src/facadeRelief.js';
function wall({phase=0,hole=false,photo=false}={}) {
 const g=new THREE.PlaneGeometry(12,12);g.translate(6,10.2,0);
 if(phase)for(let i=0;i<g.attributes.uv.count;i++)g.attributes.uv.setX(i,g.attributes.uv.getX(i)+phase);
 if(hole)g.setIndex([0,2,1]);
 const mat=new THREE.MeshStandardMaterial();
 if(!photo)mat.userData.facadeRelief={family:'paint',trim:'#e2ddd2'};
 const mesh=new THREE.Mesh(g,mat);mesh.updateMatrixWorld(true);return mesh;
}
test('frames align with the atlas windows across the triangle diagonal, with matching trim color',()=>{
 const {batches,count}=reliefPlacements([wall()]);assert.equal(count,12);
 const [[model,matrices]]=batches;assert.equal(model.material.color.getHexString(),'e2ddd2');
 const centers=matrices.map(m=>new THREE.Vector3().setFromMatrixPosition(m));
 assert.deepEqual([...new Set(centers.map(p=>p.x))].sort((a,b)=>a-b),[1.5,4.5,7.5,10.5]);
 assert.ok(centers.every(p=>Math.abs(p.z-.012)<1e-6 && p.y<16));
 assert.equal((model.geometry.index.count/3),60);
});
test('UV phase and wall transforms retain physical alignment',()=>{
 const a=wall({phase:.25}),b=wall();b.rotation.y=Math.PI/2;b.position.set(20,0,-15);b.updateMatrixWorld(true);
 const phase=reliefPlacements([a]),turned=reliefPlacements([b]);assert.equal(phase.count,12);assert.equal(turned.count,12);
 for(const matrices of turned.batches.values())for(const m of matrices){const p=new THREE.Vector3().setFromMatrixPosition(m);assert.ok(Math.abs(p.x-20.012)<1e-5);}
});
test('skip photographs, invisible walls, incomplete corners and upper floors; bound count per tile',()=>{
 assert.equal(reliefPlacements([wall({photo:true})]).count,0);
 const hidden=wall();hidden.visible=false;assert.equal(reliefPlacements([hidden]).count,0);
 assert.ok(reliefPlacements([wall({hole:true})]).count<12);
 assert.equal(reliefPlacements([wall()],{max:5}).count,5);
 assert.equal(reliefPlacements([wall()],{maxHeight:5}).count,0);
});
test('instances share resources, have a short visibility range and add no per-window draw calls',async()=>{
 const p=new THREE.Group();await buildFacadeRelief(p,[wall()]);
 assert.equal(p.userData.facadeRelief.windows,12);assert.equal(p.children.length,1);
 const inst=p.children[0];assert.equal(inst.count,12);assert.equal(inst.userData.detailDistance,95);assert.equal(inst.userData.detailShadow,false);assert.equal(inst.castShadow,false);
 assert.equal(inst.material.transparent,false);assert.equal(inst.material.map,null);
 const other=new THREE.Group();await buildFacadeRelief(other,[wall()]);assert.equal(inst.geometry,other.children[0].geometry);assert.equal(inst.material,other.children[0].material);
});
test('tile streaming hides nearby detail at distance and never enables its shadow casting',async()=>{
 const {cpuModule}=await import('./helpers/cpu-modules.mjs');const {TiledCity}=await cpuModule('src/tiles.js');
 const p=new THREE.Group();await buildFacadeRelief(p,[wall()]);const inst=p.children[0];
 const city=new TiledCity(new THREE.Scene(),{});city.loaded.set('fixture',{group:p});
 city.updateProps(new THREE.Vector3(6,0,0));assert.equal(inst.visible,true);assert.equal(inst.castShadow,false);
 city.updateProps(new THREE.Vector3(250,0,0));assert.equal(inst.visible,false);
 city.updateProps(new THREE.Vector3(6,0,0));assert.equal(inst.visible,true);assert.equal(inst.castShadow,false);
});
test('cooperative preparation yields while keeping identical positions and no partial scene additions',async()=>{
 const {reliefPlacementsAsync}=await import('../src/facadeRelief.js');
 const source=[wall()],prior=globalThis.scheduler;let yields=0;
 globalThis.scheduler={yield:async()=>{yields++}};
 try {
  const sync=reliefPlacements(source),async=await reliefPlacementsAsync(source,{sliceMs:0});assert.ok(yields>0);assert.equal(async.count,sync.count);
  assert.deepEqual([...async.batches.values()].flat().map(m=>m.toArray()),[...sync.batches.values()].flat().map(m=>m.toArray()));assert.equal(source[0].parent,null);
 } finally {globalThis.scheduler=prior;}
});
test('the per-tile draw-call budget also limits geographically scattered windows',async()=>{
 const meshes=Array.from({length:20},(_,i)=>{const m=wall();m.position.x=i*150;m.updateMatrixWorld(true);return m});
 const parent=new THREE.Group();await buildFacadeRelief(parent,meshes);
 assert.ok(parent.userData.facadeRelief.windows<=192);assert.ok(parent.children.length<=8);assert.equal(parent.userData.facadeRelief.draws,parent.children.length);
});

test('photographic relief keeps every matrix and paints between preparation slices',async()=>{
 const {photoPlacements,photoPlacementsAsync}=await import('../src/photoFacadeRelief.js');
 const mesh=wall({photo:true});mesh.material.userData.photoRelief={size:[12,12],rects:[[.1,.1,.2,.3],[.5,.3,.7,.5]]};
 const source=[mesh],sync=photoPlacements(source);
 assert.ok(sync.count>0);
 const priorFrame=globalThis.requestAnimationFrame,priorScheduler=globalThis.scheduler,priorTimeout=globalThis.setTimeout;
 let paints=0,taskYields=0,afterPaint=0;
 globalThis.requestAnimationFrame=callback=>{paints++;queueMicrotask(()=>callback(0))};
 globalThis.scheduler={yield:async()=>{taskYields++}};
 globalThis.setTimeout=(callback)=>{afterPaint++;queueMicrotask(callback)};
 try{
  const result=await photoPlacementsAsync(source,{sliceMs:0});
  assert.equal(result.count,sync.count);
  assert.deepEqual([...result.batches.values()].flat().map(m=>m.toArray()),[...sync.batches.values()].flat().map(m=>m.toArray()));
  assert.ok(paints>0);assert.equal(afterPaint,paints);assert.equal(taskYields,0);assert.equal(mesh.parent,null);
 }finally{globalThis.requestAnimationFrame=priorFrame;globalThis.scheduler=priorScheduler;globalThis.setTimeout=priorTimeout}
});
