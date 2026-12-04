import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { applyBuildingLods, createLandmarkLod } from '../src/buildingLods.js';
import { sharedLodMaterials, sourceMaterialTable } from '../src/lodMaterials.js';
function part(x) {
  const root=new THREE.Group(),mesh=new THREE.Mesh(new THREE.BoxGeometry(20,10,20));
  mesh.position.x=x;root.add(mesh);root.updateMatrixWorld(true);
  return {root,colliders:null,groundY:0};
}
test('catalog respects custom LODs and untouched buildings',()=>{
  const defs=[{url:'a'},{url:'b',far:'custom'},{url:'c'}];
  applyBuildingLods(defs,{a:{url:'a-low'},b:{url:'b-low'}});
  assert.equal(defs[0].far,'a-low');assert.equal(defs[0].farShareMaterials,true);
  assert.equal(defs[1].far,'custom');assert.equal(defs[2].far,undefined);
});
test('world-space buildings keep alignment, original collisions and stable transitions',()=>{
  const near=part(1000),far=part(1000),mesh=near.root.children[0];
  const before=new THREE.Box3().setFromObject(near.root);
  const result=createLandmarkLod(near,far,{farDistance:180,farHysteresis:.12,farDistanceFromBounds:true});
  assert.ok(new THREE.Box3().setFromObject(near.root).equals(before));
  assert.ok(new THREE.Box3().setFromObject(far.root).equals(before));
  assert.deepEqual(result.collisionMeshes,[mesh]);assert.equal(result.colliders,null);
  const camera=new THREE.PerspectiveCamera();
  const update=(x)=>{camera.position.set(x,0,0);camera.updateMatrixWorld();result.root.update(camera);};
  update(1000);assert.equal(near.root.visible,true);assert.equal(far.root.visible,false);
  const d=result.root.levels[1].distance;
  update(1000+d+1);assert.equal(far.root.visible,true);
  update(1000+d-1);assert.equal(far.root.visible,true);
  update(1000+d*.87);assert.equal(near.root.visible,true);
});
test('explicit collision proxy is preserved',()=>{
  const near=part(0),proxy=new THREE.Mesh();near.colliders=[proxy];
  const result=createLandmarkLod(near,part(0),{});
  assert.deepEqual(result.collisionMeshes,[proxy]);assert.equal(result.colliders,near.colliders);
});
test('LOD materials share texture identity and reject missing bindings',async()=>{
  const texture=new THREE.Texture(),material=new THREE.MeshStandardMaterial({map:texture});
  const plugin=sharedLodMaterials(new Map([[7,material]]))({json:{materials:[{extras:{lodSourceMaterialIndex:7}},{extras:{lodSourceMaterialIndex:8}}]}});
  const shared=await plugin.loadMaterial(0);assert.equal(shared,material);assert.equal(shared.map,texture);
  await assert.rejects(plugin.loadMaterial(1),/unavailable/);
});
test('source table uses base material instead of already adjusted per-mesh normal variant',async()=>{
  const base=new THREE.MeshStandardMaterial(),variant=base.clone();variant.normalScale.y=-1;
  const scene=new THREE.Group();scene.add(new THREE.Mesh(new THREE.BoxGeometry(),variant));
  const table=await sourceMaterialTable({scene,parser:{associations:new Map([[variant,{materials:2}]]),getDependency:async()=>base}});
  assert.equal(table.get(2),base);assert.equal(table.get(2).normalScale.y,1);
});
