import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as THREE from 'three';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';

const file=process.env.MOROCCO_GLB??new URL('../assets/characters/morocco/morocco.glb',import.meta.url);
const pos=o=>o.getWorldPosition(new THREE.Vector3());
const deg=THREE.MathUtils.radToDeg;

test('running clavicles stay near the character attachment and elbows remain flexed',async()=>{
 const {gltf:g}=await loadCharacter(file),clip=g.animations.find(a=>a.name==='Run'),mixer=new THREE.AnimationMixer(g.scene);
 mixer.clipAction(clip).play();
 const stats=[];
 for(let i=0;i<120;i++){
  mixer.setTime(i/120*clip.duration);g.scene.updateMatrixWorld(true);
  const chest=g.scene.getObjectByName('Chest'),inv=chest.getWorldQuaternion(new THREE.Quaternion()).invert();
  for(const side of ['Left','Right']){
   const bone=part=>g.scene.getObjectByName(side+part);
   const clavicle=pos(bone('Arm')).sub(pos(bone('Shoulder'))).applyQuaternion(inv);
   const upper=pos(bone('ForeArm')).sub(pos(bone('Arm'))).normalize().applyQuaternion(inv);
   const fore=pos(bone('Hand')).sub(pos(bone('ForeArm'))).normalize().applyQuaternion(inv);
   const elevation=deg(Math.atan2(clavicle.y,Math.abs(clavicle.x))),elbow=deg(Math.acos(THREE.MathUtils.clamp(upper.dot(fore),-1,1)));
   assert.ok(elevation>-15&&elevation<0,`${side}: collapsed clavicle ${elevation}°`);
   assert.ok(Math.abs(upper.x)<.28,`${side}: arm flares sideways ${upper.x}`);
   assert.ok(elbow>65&&elbow<110,`${side}: elbow ${elbow}°`);
   stats.push({side,upper});
  }
 }
 for(const side of ['Left','Right']){
  const f=stats.filter(s=>s.side===side).map(s=>s.upper.z);
  assert.ok(Math.max(...f)-Math.min(...f)>.7,'retain a real forward/back arm swing');
 }
});

test('opposite arms and legs remain coordinated after the shoulder correction',async()=>{
 const {gltf:g}=await loadCharacter(file),clip=g.animations.find(a=>a.name==='Run'),mixer=new THREE.AnimationMixer(g.scene);
 mixer.clipAction(clip).play();let covariance=0,arm2=0,leg2=0;
 for(let i=0;i<120;i++){
  mixer.setTime(i/120*clip.duration);g.scene.updateMatrixWorld(true);
  const inverse=g.scene.getObjectByName('Chest').getWorldQuaternion(new THREE.Quaternion()).invert();
  const direction=side=>pos(g.scene.getObjectByName(side+'ForeArm')).sub(pos(g.scene.getObjectByName(side+'Arm'))).normalize().applyQuaternion(inverse).z;
  const arms=direction('Left')-direction('Right'),legs=pos(g.scene.getObjectByName('LeftFoot')).z-pos(g.scene.getObjectByName('RightFoot')).z;
  covariance+=arms*legs;arm2+=arms*arms;leg2+=legs*legs;
 }
 const correlation=covariance/Math.sqrt(arm2*leg2);
 assert.ok(correlation<-.65,`opposing limbs must coordinate: ${correlation}`);
});

test('chest fabric is anchored and all edited skin influences remain normalized',async()=>{
 const {gltf:g}=await loadCharacter(file);g.scene.updateMatrixWorld(true);
 let samples=0,armWeight=0,clavicleWeight=0;
 g.scene.traverse(mesh=>{
  if(!mesh.isSkinnedMesh)return;
  const p=mesh.geometry.attributes.position,ids=mesh.geometry.attributes.skinIndex,weights=mesh.geometry.attributes.skinWeight;
  for(let i=0;i<p.count;i++){
   let sum=0;
   const v=mesh.localToWorld(new THREE.Vector3().fromBufferAttribute(p,i)),sternum=Math.abs(v.x)<.105&&v.y>1.32&&v.y<1.445;
   for(let j=0;j<4;j++){
    const w=weights.getComponent(i,j),name=mesh.skeleton.bones[ids.getComponent(i,j)]?.name;
    assert.ok(Number.isFinite(w)&&w>=0&&name,'valid skin influence');sum+=w;
    if(sternum&&/^(Left|Right)Arm$/.test(name))armWeight+=w;
    if(sternum&&/Shoulder/.test(name))clavicleWeight+=w;
   }
   assert.ok(Math.abs(sum-1)<1e-5,'normalized weights');if(sternum)samples++;
  }
 });
 assert.ok(samples>30);
 assert.ok(armWeight/samples<.08,'inner chest pulled by upper arm');
 assert.ok(clavicleWeight/samples<.20,'inner chest pulled by clavicles');
});
