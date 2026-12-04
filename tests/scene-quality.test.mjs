import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {naturalMaterial} from '../src/naturalMaterials.js';
import {NearbyFacadeDetails,prepareNearbyFacadeDetails,updateFacadeDetails} from '../src/nearbyFacadeDetails.js';
import {buildFacadeRelief} from '../src/facadeRelief.js';
import {cpuModule} from './helpers/cpu-modules.mjs';
function wall(x=0){const m=new THREE.Mesh(new THREE.PlaneGeometry(12,12).translate(6,10.2,0),new THREE.MeshStandardMaterial());m.material.userData.facadeRelief={family:'paint',trim:'#e2ddd2'};m.position.x=x;m.updateMatrixWorld(true);return m;}
test('foliage becomes dielectric without recoloring, discards alpha padding and retains maps',()=>{
 const map=new THREE.Texture(),orm=new THREE.Texture();const m=new THREE.MeshStandardMaterial({name:'plant_leaf',color:'#365d28',map,metalnessMap:orm,metalness:1,roughness:.4,transparent:true,opacity:.95});const colour=m.color.clone();naturalMaterial(m);
 assert.deepEqual(m.color,colour);assert.equal(m.opacity,.95);assert.equal(m.map,map);assert.equal(m.metalnessMap,orm);assert.equal(m.metalness,0);assert.equal(m.transparent,false);assert.equal(m.depthWrite,true);assert.equal(m.side,THREE.DoubleSide);
 const s={fragmentShader:THREE.ShaderLib.standard.fragmentShader,vertexShader:THREE.ShaderLib.standard.vertexShader,uniforms:{}};m.onBeforeCompile(s,{});
 assert.match(s.fragmentShader,/naturalWrap/);assert.match(s.fragmentShader,/roughnessFactor=max/);assert.match(s.fragmentShader,/directSpecular \+= irradiance/);assert.doesNotMatch(s.fragmentShader,/emissive\s*=/);
 const key=m.customProgramCacheKey();naturalMaterial(m);assert.equal(m.customProgramCacheKey(),key);
});
test('nearby detail follows the player across the tile instead of spending the budget on its first walls',async()=>{
 const meshes=Array.from({length:20},(_,i)=>wall(i*150)),before=new THREE.Group();await buildFacadeRelief(before,meshes);
 assert.ok(before.children.every(o=>o.boundingSphere.center.x+o.boundingSphere.radius<1800-105));
 const parent=new THREE.Group(),c=await prepareNearbyFacadeDetails(parent,meshes);
 assert.equal(c.stats.candidates,240);assert.ok(c.stats.candidateBytes<=240*17*4);
 c.update(new THREE.Vector3(1806,0,4));assert.equal(c.stats.windows,12);assert.equal(c.stats.draws,1);
 assert.ok(parent.children.filter(o=>o.visible).every(o=>o.boundingSphere.center.x>1790));
 c.update(new THREE.Vector3(6,0,4));assert.equal(c.stats.windows,12);assert.ok(parent.children.filter(o=>o.visible).every(o=>o.boundingSphere.center.x<30));
 assert.equal(c.update(new THREE.Vector3(7,0,4)),false);
});
test('selection respects the window/draw budgets, ignores backsides and hides far tiles',async()=>{
 const parent=new THREE.Group(),c=await prepareNearbyFacadeDetails(parent,[wall()],{max:5,maxBatches:1});
 c.update(new THREE.Vector3(6,0,5));assert.equal(c.stats.windows,5);assert.equal(c.stats.draws,1);assert.ok(parent.children.every(m=>!m.castShadow));
 c.update(new THREE.Vector3(6,0,-5));assert.equal(c.stats.windows,0);
 c.update(new THREE.Vector3(1000,0,0));assert.ok(parent.children.every(m=>!m.visible&&m.count===0));
});
test('moving between detail locations reuses GPU slots, geometries and instance buffers',async()=>{
 const p=new THREE.Group(),c=await prepareNearbyFacadeDetails(p,[wall(),wall(150)]),slots=[...p.children],buffers=slots.map(s=>s.instanceMatrix.array);
 c.update(new THREE.Vector3(6,0,3));c.update(new THREE.Vector3(156,0,3));assert.deepEqual(p.children,slots);slots.forEach((s,i)=>assert.equal(s.instanceMatrix.array,buffers[i]));
 const root=new THREE.Group();root.add(p);updateFacadeDetails(root,new THREE.Vector3(6,0,3));assert.equal(c.last.x,6);
});
test('median keeps consistent palm models across three LODs and hides empty meshes',async()=>{
 const {Median}=await cpuModule('src/median.js'),median=new Median(new THREE.Scene());
 const make=()=>{const m=new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshStandardMaterial(),1);m.userData.local=new THREE.Matrix4();return m};
 const levels=[make(),make(),make()],hero=[make(),make(),make()],item={x:0,z:0,matrix:new THREE.Matrix4().makeTranslation(0,.3,0)};
 median.levels.set('palm_tall',{levels,list:[item]});median.heroPalmLevels=[hero,[make(),make(),make()],[make(),make(),make()]];item.heroMatrix=item.matrix;median.heroPalmItems=[item];
 median.update(new THREE.Vector3(0,0,5),1);assert.ok(hero.every(m=>m.count===1&&m.visible));assert.ok(levels.every(m=>m.count===0&&!m.visible));
 median.update(new THREE.Vector3(0,0,80),1);assert.ok(hero.every(m=>m.count===0&&!m.visible));assert.equal(median.heroPalmLevels[1][0].count,1);assert.equal(median.heroPalmLevels[1][0].visible,true);
 median.update(new THREE.Vector3(0,0,800),1);assert.ok([...levels,...median.heroPalmLevels.flat()].every(m=>!m.visible));
});
test('raised median grass uses the existing tuft pool and suppresses overlapping terrain tufts',async()=>{
 const {GrassField}=await import('../src/grass.js');const scene=new THREE.Scene(),field=new GrassField(scene,{radius:6,step:1,density:1});
 const inst=new THREE.InstancedMesh(new THREE.BoxGeometry(),new THREE.MeshStandardMaterial(),8);scene.add(inst);field.kinds=[{scale:1,room:8,parts:[{inst,matrix:new THREE.Matrix4()}]}];
 const lawn=new THREE.Mesh(new THREE.PlaneGeometry(2,2).rotateX(-Math.PI/2).translate(1,.5,1));lawn.updateMatrixWorld(true);
 await field.addSurfaces([lawn]);field.staticSources[0].grass=new Float32Array([1,.5,1]);
 const tiles=new Map([['ground',{info:{minX:0,maxX:4,minZ:0,maxZ:4},grass:new Float32Array([1,0,1,3,0,3])}]]);
 field.update(new THREE.Vector3(1,0,1),tiles);assert.equal(inst.count,2);assert.equal(scene.children.length,1);
 const a=new THREE.Matrix4(),b=new THREE.Matrix4();inst.getMatrixAt(0,a);inst.getMatrixAt(1,b);
 assert.equal(a.elements[13],.5);assert.equal(b.elements[13],0);assert.ok(new THREE.Vector3().setFromMatrixScale(a).x<.6);assert.ok(new THREE.Vector3().setFromMatrixScale(b).x>=.75);
 assert.equal(inst.instanceMatrix.count,8);
});
test('unlit foliage still keeps the original cutout conversion without adding PBR properties',()=>{
 const m=new THREE.MeshBasicMaterial({transparent:true,opacity:.8,color:'#365d28'});const color=m.color.clone();naturalMaterial(m);assert.equal(m.transparent,false);assert.equal(m.depthWrite,true);assert.equal(m.alphaTest,.4);assert.deepEqual(m.color,color);assert.equal(m.roughness,undefined);assert.equal(m.metalness,undefined);
});
