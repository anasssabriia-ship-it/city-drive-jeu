import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as T from 'three';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';
import {buildEmbeddedCharacter} from '../src/embeddedCharacter.js';
import {Player} from '../src/player.js';
import {KEYS} from '../src/input.js';
import {solveTwoBone} from '../src/twoBoneIK.js';
const file=process.env.MOROCCO_GLB??new URL('../assets/characters/morocco/morocco.glb',import.meta.url);
const world={groundHeight:()=>0,pushSphere:()=>false},car={position:new T.Vector3(1000,0,1000),yaw:0,halfWidth:1,halfLength:2};
const input=(move=1,run=false,jump=false)=>({axis:(_,k)=>k===KEYS.forward?move:0,down:()=>run,justPressed:k=>jump&&k==='Space'});
async function fixture(){const {gltf:g}=await loadCharacter(file),c=buildEmbeddedCharacter(g,1.8),p=new Player(new T.Scene(),c);return {g,c,p};}

test('analytic limb solver reaches targets and preserves rigid segment lengths',()=>{
 const upper=new T.Bone(),lower=new T.Bone(),end=new T.Bone();upper.add(lower);lower.add(end);lower.position.y=-.45;end.position.y=-.40;upper.updateMatrixWorld(true);
 for(const target of [new T.Vector3(.2,-.6,.25),new T.Vector3(-.1,-.7,-.1),new T.Vector3(0,-2,0)]){
  assert.ok(solveTwoBone(upper,lower,end,target,new T.Vector3(0,0,1)));
  const a=upper.getWorldPosition(new T.Vector3()),b=lower.getWorldPosition(new T.Vector3()),c=end.getWorldPosition(new T.Vector3());
  assert.ok(Math.abs(a.distanceTo(b)-.45)<1e-6);assert.ok(Math.abs(b.distanceTo(c)-.40)<1e-6);
  if(target.length()<.85)assert.ok(c.distanceTo(target)<1e-5);else assert.ok(c.length()<=.850001);
 }
});

test('new bind pose matches the mesh, hips are raised, and soles follow the feet',async()=>{
 const {gltf:g}=await loadCharacter(file);g.scene.updateMatrixWorld(true);assert.ok(g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3()).y>.93);
 let shoes=0;
 g.scene.traverse(mesh=>{
  if(!mesh.isSkinnedMesh)return;mesh.skeleton.update();const p=mesh.geometry.attributes.position,ids=mesh.geometry.attributes.skinIndex,w=mesh.geometry.attributes.skinWeight;
  for(let i=0;i<p.count;i++){
   const rest=new T.Vector3().fromBufferAttribute(p,i),posed=mesh.getVertexPosition(i,new T.Vector3());assert.ok(rest.distanceTo(posed)<1e-5,'rebind must preserve the rest surface');
   if(rest.y<.14){let foot=0;for(let k=0;k<4;k++)if(/Foot$/.test(mesh.skeleton.bones[ids.getComponent(i,k)].name))foot+=w.getComponent(i,k);assert.ok(foot>.999,'rigid sneaker below the cuff');shoes++;}
  }
 });
 assert.ok(shoes>1500);
});

for(const run of [false,true])for(const fps of [30,60])test(`${run?'run':'walk'} contacts stay planted during actual Player movement at ${fps}fps`,async()=>{
 const {g,c,p}=await fixture(),last={};let contacts=0,maxDrift=0;
 for(let i=0;i<240;i++){
  p.update(1/fps,input(1,run),0,world,car);c.root.updateWorldMatrix(true,true);const state=c.rig.clipState();
  for(const [side,key]of [['Left','leftLocked'],['Right','rightLocked']]){
   const v=g.scene.getObjectByName(side+'Foot').getWorldPosition(new T.Vector3());
   if(i>60&&state[key]&&last[side]?.locked){maxDrift=Math.max(maxDrift,Math.hypot(v.x-last[side].v.x,v.z-last[side].v.z));contacts++;}
   last[side]={v,locked:state[key]};
  }
 }
 assert.ok(contacts>(run?30:120),'real stance periods');assert.ok(maxDrift<.003,`planted foot drift: ${maxDrift}m`);
 assert.ok(Math.abs(p.speed-(run?7.5:3))<1e-5,'movement speed retained');
});

test('cadence follows travelled distance and stops on blocked movement',async()=>{
 const {c}=await fixture();for(let i=0;i<60;i++)c.rig.apply(1/60,0,{speed:3,onGround:true,travelDistance:.05});
 const phase=c.rig.clipState().phase;
 for(let i=0;i<120;i++)c.rig.apply(1/60,0,{speed:3,onGround:true,travelDistance:0});
 assert.equal(c.rig.clipState().phase,phase);assert.ok(c.rig.clipState().Idle>.99);
});

test('turns, stops, jump and landing release contacts without discontinuous limbs',async()=>{
 const {g,c,p}=await fixture();let maxLean=0;
 for(let i=0;i<300;i++){
  p.update(1/60,input(i<240?1:0,true,i===180),Math.min(i/180,1)*Math.PI/2,world,car);c.root.updateWorldMatrix(true,true);
  const state=c.rig.clipState();maxLean=Math.max(maxLean,Math.abs(state.lean));
  if(!p.onGround){assert.equal(state.leftLocked,false);assert.equal(state.rightLocked,false);}
  g.scene.traverse(o=>{if(o.isBone)assert.ok(o.quaternion.toArray().every(Number.isFinite));});
 }
 assert.ok(p.onGround);assert.ok(c.rig.clipState().Idle>.99);assert.ok(maxLean>.01&&maxLean<.07);
 p.update(1/60,input(0,false,true),0,world,car);assert.ok(c.rig.clipState().jumpTime<.04,'fresh jump pose after landing');
});

test('ground is sampled at touchdown and a low curb remains traversable',async()=>{
 const {c,p}=await fixture();let queries=0;
 const stepped={pushSphere:()=>false,groundHeight:(x,y,z)=>{queries++;return z>1?.12:0;}};
 for(let i=0;i<180;i++)p.update(1/60,input(1,false),0,stepped,car);
 assert.ok(Math.abs(p.position.y-.12)<1e-6);assert.ok(p.onGround);
 assert.ok(queries>180&&queries<230,'extra ground queries only at a few foot contacts');
 assert.ok(Number.isFinite(c.rig.clipState().lean));
});
