import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const data=await readFile(process.env.MOROCCO_GLB??new URL('../assets/characters/morocco/morocco.glb',import.meta.url));
const n=data.readUInt32LE(12),doc=JSON.parse(data.subarray(20,20+n));
async function model(){
 const json=structuredClone(doc);
 json.buffers[0].uri='data:application/octet-stream;base64,'+data.subarray(28+n).toString('base64');
 json.materials=json.materials.map(()=>({pbrMetallicRoughness:{metallicFactor:0}}));
 delete json.images;delete json.textures;
 globalThis.ProgressEvent??=class ProgressEvent{};
 return new GLTFLoader().parseAsync(JSON.stringify(json),'');
}

test('supplied walk and run are baked as single, closed cycles on the existing skeleton',async()=>{
 const g=await model();
 for(const [name,file]of [['Walk','mr_man_walking.glb'],['Run','neymar_runing.glb']]){
  const clip=g.animations.find(c=>c.name===name);
  assert.equal(doc.animations.find(c=>c.name===name).extras.sourceFile,file);
  assert.ok(clip.duration>.5&&clip.duration<1,`${name}: one cycle, ${clip.duration}s`);
  for(const t of clip.tracks){const size=t.getValueSize();for(let i=0;i<size;i++)assert.ok(Math.abs(t.values[i]-t.values[t.values.length-size+i])<1e-6,`${name}: closed ${t.name}`);}
 }
});

for(const name of ['Walk','Run'])test(`${name}: grounded soles, no root travel or stretched triangles across the full cycle`,async()=>{
 const g=await model(),clip=g.animations.find(c=>c.name===name),mixer=new THREE.AnimationMixer(g.scene);
 mixer.clipAction(clip).play();
 const meshes=[];g.scene.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o);});
 const hips=g.scene.getObjectByName('Hips'),hip0=hips.position.clone();
 const soleHeights=[],leftZ=[],a=new THREE.Vector3(),b=new THREE.Vector3();
 let spikes=0;
 for(let frame=0;frame<100;frame++){
  mixer.setTime(frame/100*clip.duration);g.scene.updateMatrixWorld(true);
  assert.ok(Math.hypot(hips.position.x-hip0.x,hips.position.z-hip0.z)<1e-5,'in-place hips');
  leftZ.push(g.scene.getObjectByName('LeftFoot').getWorldPosition(new THREE.Vector3()).z-hips.getWorldPosition(new THREE.Vector3()).z);
  let sole=Infinity;
  for(const mesh of meshes){
   mesh.skeleton.update();const p=mesh.geometry.attributes.position,index=mesh.geometry.index;
   const posed=Array.from({length:p.count},(_,i)=>mesh.getVertexPosition(i,new THREE.Vector3()));
   for(const v of posed)sole=Math.min(sole,mesh.localToWorld(v.clone()).y);
   for(let i=0;i<index.count;i+=3)for(let j=0;j<3;j++){
    const ai=index.getX(i+j),bi=index.getX(i+(j+1)%3);
    const before=a.fromBufferAttribute(p,ai).distanceTo(b.fromBufferAttribute(p,bi)),after=posed[ai].distanceTo(posed[bi]);
    if(after>.10&&after>before*8)spikes++;
   }
  }
  soleHeights.push(sole);
 }
 assert.equal(spikes,0);
 assert.ok(Math.min(...soleHeights)>-.015,`${name}: floor penetration ${Math.min(...soleHeights)}`);
 assert.ok(Math.max(...soleHeights)<.16,`${name}: floating ${Math.max(...soleHeights)}`);
 assert.ok(soleHeights.filter(y=>Math.abs(y)<.02).length>40,'frequent stance contacts');
 if(g.scene.userData.naturalLocomotion){
  // Heel strike occurs after the foot's furthest forward position: validate
  // the actual sole contact instead of mistaking the swing maximum for it.
  mixer.setTime(0);g.scene.updateMatrixWorld(true);
  const foot=g.scene.getObjectByName('LeftFoot'),supports=g.scene.userData.naturalLocomotion.soleSupports.l;
  const min=Math.min(...supports.map(p=>new THREE.Vector3(...p).applyMatrix4(foot.matrixWorld).y));
  assert.ok(Math.abs(min)<.008,`${name}: left heel strike ${min}`);
  assert.ok(leftZ[0]>.25,`${name}: forward heel contact`);
 }else assert.ok(leftZ[0]>Math.max(...leftZ)-.025,`${name}: left foot contact at phase zero`);
});
