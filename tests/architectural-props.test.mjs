import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({createLinearGradient:()=>({addColorStop(){}}),measureText:()=>({width:0})},{get:(t,k)=>t[k]??(()=>{})})})};
THREE.TextureLoader.prototype.load=()=>new THREE.Texture();
const {buildFacadeBands,buildCurbDetails}=await import('../src/props.js');
function mesh(p){const m=new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(p,3)),new THREE.MeshStandardMaterial());m.updateMatrixWorld(true);return m;}
test('beveled cornice keeps its original cross-section dimensions and bounded complexity',()=>{
 const wall=mesh([0,0,0,12,4.2,0,0,4.2,0]);const parent=new THREE.Group();buildFacadeBands(parent,[wall]);
 assert.equal(parent.children.length,1);const g=parent.children[0].geometry;g.computeBoundingBox();const size=g.boundingBox.getSize(new THREE.Vector3());
 assert.ok(Math.abs(size.x-1)<1e-6 && Math.abs(size.y-.25)<1e-6 && Math.abs(size.z-.6)<1e-6);
 assert.equal(g.attributes.position.count/3,28);assert.ok([...g.attributes.position.array].every(Number.isFinite));
});
test('modeled drain stays inside the supported footprint and has real openings between its bars',async()=>{
 const curb=mesh([0,.018,2,12,.018,2,12,.2,2,0,.018,2,12,.2,2,0,.2,2]);
 const road=mesh([-2,.048,-2,-2,.048,2,14,.048,2,-2,.048,-2,14,.048,2,14,.048,-2]);
 const parent=new THREE.Group();await buildCurbDetails(parent,[curb],[road]);
 const grate=parent.children.find(o=>o.geometry.attributes.position.count/3===156);assert.ok(grate);const g=grate.geometry;g.computeBoundingBox();
 const s=g.boundingBox.getSize(new THREE.Vector3());assert.ok(Math.abs(s.x-.9)<1e-6 && Math.abs(s.z-.42)<1e-6 && s.y<.02);
 const sample=new THREE.Mesh(g,new THREE.MeshBasicMaterial());sample.updateMatrixWorld(true);
 const ray=new THREE.Raycaster(new THREE.Vector3(-.35,1,0),new THREE.Vector3(0,-1,0));assert.ok(ray.intersectObject(sample).length);
 ray.ray.origin.x=-.30625;assert.equal(ray.intersectObject(sample).length,0);
});
