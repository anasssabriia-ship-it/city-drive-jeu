import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {retexture} from '../src/retexture.js';
import {photoPlacements,photoPlacementsAsync} from '../src/photoFacadeRelief.js';
import {PHOTO_FACADE_LAYOUTS} from '../src/photoFacadeLayouts.js';
import {selectLod,nearDetail} from '../src/lodSelection.js';
import {vehicleFinish,BMW_M8_FINISH} from '../src/vehicleFinish.js';
THREE.TextureLoader.prototype.load=()=>new THREE.Texture();
function photoWall(){const layout=PHOTO_FACADE_LAYOUTS['g_vitrines.jpg'];const [w,h]=layout.size;const mesh=new THREE.Mesh(new THREE.PlaneGeometry(w,h).translate(w/2,h/2,0),new THREE.MeshStandardMaterial());mesh.name='buildings_photo';mesh.updateMatrixWorld(true);retexture(mesh,[{match:/buildings_photo/,texture:'assets/textures/v3/g_vitrines.jpg',size:layout.size,photoRelief:layout,pbr:{normal:0}}]);return mesh;}
test('measured photo openings preserve the original colour/ORM maps and align with the actual reversed wall UVs',()=>{
 const source=photoWall(),result=photoPlacements([source]);assert.equal(result.count,2);
 const original=source.material[1];
 for(const [model,matrices] of result.batches){
  assert.equal(model.material.map,original.map);assert.equal(model.material.roughnessMap,original.roughnessMap);assert.equal(model.material.metalnessMap,original.metalnessMap);assert.deepEqual(model.material.color,original.color);
  const m=matrices[0];assert.ok(m.determinant()>0);
  const p=model.geometry.attributes.position,uv=model.geometry.attributes.uv;
  for(let i=0;i<p.count;i++){
   const point=new THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(m);
   const u=-point.x/model.su,v=point.y/model.sv;
   assert.ok(Math.abs((u-uv.getX(i))-Math.round(u-uv.getX(i)))<1e-5);
   assert.ok(Math.abs((v-uv.getY(i))-Math.round(v-uv.getY(i)))<1e-5);
  }
 }
});
test('photo layouts omit clipped source edges and remain inside the physical tile',()=>{
 for(const layout of Object.values(PHOTO_FACADE_LAYOUTS))for(const [a,b,c,d] of layout.rects)assert.ok(0<a&&a<c&&c<1&&0<b&&b<d&&d<1);
 const m=photoWall();m.visible=false;assert.equal(photoPlacements([m]).count,0);
});
test('photo preparation yields and produces identical matrices',async()=>{
 const mesh=photoWall(),prior=globalThis.scheduler;let count=0;globalThis.scheduler={yield:async()=>count++};
 try {const a=photoPlacements([mesh]),b=await photoPlacementsAsync([mesh],{sliceMs:0});assert.ok(count>0);assert.equal(a.count,b.count);assert.deepEqual([...a.batches.values()].flat().map(m=>m.toArray()),[...b.batches.values()].flat().map(m=>m.toArray()));}finally{globalThis.scheduler=prior;}
});
test('LOD remains stable inside the transition band, crosses in both directions and handles large jumps',()=>{
 const limits=[20,60,150,1300];assert.equal(selectLod(20,limits),1);
 assert.equal(selectLod(20.5,limits,0),0);assert.equal(selectLod(19.5,limits,1),1);
 assert.equal(selectLod(23,limits,0),1);assert.equal(selectLod(17,limits,1),0);
 assert.equal(selectLod(2000,limits,0),4);assert.equal(selectLod(1,limits,4),0);
 assert.equal(nearDetail(46,true,45),true);assert.equal(nearDetail(44,false,45),false);assert.equal(nearDetail(50,true,45),false);
});
test('BMW finish keeps base colours and maps, improves only identified surfaces, and is idempotent',()=>{
 const paint=new THREE.MeshPhysicalMaterial({name:'Material',color:'#116633',roughness:.10,metalness:.53});const color=paint.color.clone();vehicleFinish(paint,BMW_M8_FINISH);assert.equal(paint.clearcoat,.65);assert.deepEqual(paint.color,color);assert.equal(paint.metalness,.53);
 const glass=new THREE.MeshPhysicalMaterial({name:'Material.007',color:'#aaa',metalness:1,opacity:.25,transparent:true});vehicleFinish(glass,BMW_M8_FINISH);assert.equal(glass.metalness,0);assert.equal(glass.opacity,.25);
 const tire=new THREE.MeshStandardMaterial({name:'MA_tire_003',roughness:.62});vehicleFinish(tire);assert.equal(tire.roughness,.85);
 const unchanged=new THREE.MeshStandardMaterial({name:'Material.005',roughness:.66,metalness:.4});vehicleFinish(unchanged,BMW_M8_FINISH);assert.equal(unchanged.roughness,.66);assert.equal(unchanged.metalness,.4);
 const map=new THREE.Texture();tire.roughnessMap=map;tire.roughness=.3;vehicleFinish(tire);assert.equal(tire.roughness,.3);assert.equal(tire.roughnessMap,map);
 vehicleFinish(paint,BMW_M8_FINISH);assert.equal(paint.clearcoat,.65);
});
test('distant traffic retains rubber/chrome finish with only two bytes per vertex and no added texture',async()=>{
 const {retainTrafficFinish,farTrafficMaterial}=await import('../src/trafficFinish.js');
 const g=new THREE.BoxGeometry(),tire=new THREE.MeshStandardMaterial({roughness:.85,metalness:0});retainTrafficFinish(g,tire);
 const a=g.attributes.trafficFinish;assert.equal(a.normalized,true);assert.equal(a.array.BYTES_PER_ELEMENT,1);assert.equal(a.array.byteLength,g.attributes.position.count*2);assert.ok(Math.abs(a.getX(0)-.85)<1/255);assert.equal(a.getY(0),0);
 const map=new THREE.Texture(),chrome=new THREE.MeshStandardMaterial({roughness:.2,metalness:1,roughnessMap:map});retainTrafficFinish(g,chrome,()=>new THREE.Color(.5,.5,.5));assert.ok(Math.abs(g.attributes.trafficFinish.getX(0)-.1)<1/255);assert.equal(g.attributes.trafficFinish.getY(0),1);
 const m=farTrafficMaterial();assert.equal(m.map,null);assert.equal(m.roughnessMap,null);assert.equal(m.metalnessMap,null);
 const s={vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader,uniforms:{}};m.onBeforeCompile(s);assert.match(s.vertexShader,/attribute vec2 trafficFinish/);assert.match(s.fragmentShader,/roughnessFactor \*= vTrafficFinish.x/);assert.match(s.fragmentShader,/metalnessFactor \*= vTrafficFinish.y/);
});
test('photo geometry is grouped, respects tile culling and is owned by the tile for disposal',async()=>{
 const {buildFacadeRelief}=await import('../src/facadeRelief.js');const {sceneResources}=await import('../src/sceneResources.js');
 const p=new THREE.Group();await buildFacadeRelief(p,[photoWall()]);assert.equal(p.children.length,1);const child=p.children[0];
 assert.equal(child.isInstancedMesh,undefined);assert.equal(child.userData.noMerge,true);assert.equal(child.userData.detailDistance,95);assert.equal(child.userData.detailShadow,false);assert.ok(Number.isFinite(child.boundingSphere.radius));
 const r=sceneResources([p],{tile:true});assert.ok(r.geometries.has(child.geometry));assert.equal(r.materials.size,0);assert.equal(p.userData.facadeRelief.triangles,96);
});
test('detailed-building update uses stable LOD selections in the real instancing path',async()=>{
 const {cpuModule}=await import('./helpers/cpu-modules.mjs');const {DetailedBuildings}=await cpuModule('src/detailedBuildings.js');
 const buildings=new DetailedBuildings(new THREE.Scene(),'fixture');
 const lods=Array.from({length:4},()=>[new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshStandardMaterial(),1)]);
 const item={position:new THREE.Vector3(0,0,-20),radius:1,matrix:new THREE.Matrix4().makeTranslation(0,0,-20)};
 buildings.groups=[{items:[item],lods}];const cam=new THREE.PerspectiveCamera(60,1,.1,1000);cam.updateProjectionMatrix();
 buildings.update(cam);assert.equal(item.lodLevel,0);assert.equal(lods[0][0].visible,true);
 cam.position.z=1.1;buildings.update(cam);assert.equal(item.lodLevel,0);
 cam.position.z=4;buildings.update(cam);assert.equal(item.lodLevel,1);assert.equal(lods[0][0].visible,false);assert.equal(lods[1][0].count,1);
 cam.position.z=-3;buildings.update(cam);assert.equal(item.lodLevel,0);assert.equal(lods[1][0].visible,false);
});
test('body normal repair preserves triangle positions/UVs and sharp creases',async()=>{
 const {smoothBodyNormals}=await import('../src/bodyNormals.js');const g=new THREE.BoxGeometry(2,1,4),fixed=smoothBodyNormals(g);
 const a=g.toNonIndexed(),b=fixed.toNonIndexed();assert.equal(a.attributes.position.count,b.attributes.position.count);
 for(const name of ['position','uv'])assert.deepEqual(a.attributes[name].array,b.attributes[name].array);
 assert.deepEqual(a.attributes.normal.array,b.attributes.normal.array);
 assert.ok([...b.attributes.normal.array].every(Number.isFinite));
 // Two triangles that meet at a gentle angle, with duplicate seam vertices.
 const curved=new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute([0,0,0,1,0,0,0,1,0,0,0,0,0,1,0,-1,0,.25],3));curved.computeVertexNormals();
 const repaired=smoothBodyNormals(curved).toNonIndexed();assert.ok(Math.abs(repaired.attributes.normal.getX(0))>.01);
 assert.deepEqual(repaired.attributes.position.array,curved.attributes.position.array);
});
