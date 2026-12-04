import {writeFile} from 'node:fs/promises';
import * as T from 'three';
import {loadCharacter} from './shoulder_io.mjs';
import {buildEmbeddedCharacter} from '../../src/embeddedCharacter.js';
import {Player} from '../../src/player.js';
import {KEYS} from '../../src/input.js';
const work=new URL('./natural/',import.meta.url),output={},metrics={};
const world={groundHeight:()=>0,pushSphere:()=>false},car={position:new T.Vector3(1000,0,1000),yaw:0,halfWidth:1,halfLength:2};
const input=(move,run,jump=false)=>({axis:(_,k)=>k===KEYS.forward?move:0,down:()=>run,justPressed:k=>jump&&k==='Space'});
for(const mode of ['before','candidate']){
 output[mode]={};metrics[mode]={};
 for(const scenario of ['Idle','Walk','Run','Jump']){
  const {gltf:g}=await loadCharacter(new URL(mode+'.glb',work));g.scene.updateMatrixWorld(true);
  const bind={};g.scene.traverse(o=>{if(o.isBone)bind[o.name]=o.matrixWorld.toArray();});
  const c=buildEmbeddedCharacter(g,1.8),p=new Player(new T.Scene(),c),moving=scenario==='Walk'||scenario==='Run',run=scenario==='Run';
  const controls=input(moving?1:0,run);
  for(let i=0;i<300;i++)p.update(1/120,controls,0,world,car);
  if(moving){let previous=c.rig.clipState().phase;for(let i=0;i<1000;i++){p.update(1/240,controls,0,world,car);const f=c.rig.clipState().phase;if(previous>.8&&f<.1)break;previous=f;}}
  const period=scenario==='Idle'?2.8:scenario==='Jump'?.90:c.root.children[0].userData.naturalLocomotion?(run?3.6/7.5:1.6/3):g.animations.find(a=>a.name===scenario).duration;
  const frames=[],count=scenario==='Idle'?1:12;
  for(let i=0;i<count;i++){
   if(scenario==='Jump'&&i===0)p.update(1/240,input(0,false,true),0,world,car);
   if(i>0)for(let k=0;k<4;k++)p.update(period/count/4,controls,0,world,car);
   c.root.updateWorldMatrix(true,true);const bones={};g.scene.traverse(o=>{if(o.isBone)bones[o.name]=o.matrixWorld.toArray();});
   frames.push({position:p.position.toArray(),bones,state:c.rig.clipState()});
  }
  output[mode][scenario]={bind,period,frames};
  if(moving){
   const drift=[],last={},timings=[];let contacts=0,minHeight=Infinity,maxHeight=-Infinity;
   for(let i=0;i<360;i++){
    const start=performance.now();p.update(1/120,controls,0,world,car);timings.push(performance.now()-start);c.root.updateWorldMatrix(true,true);const s=c.rig.clipState();
    for(const [side,key]of [['Left','leftLocked'],['Right','rightLocked']]){
     const v=g.scene.getObjectByName(side+'Foot').getWorldPosition(new T.Vector3());
     if(last[side]?.contact&&s[key]){drift.push(Math.hypot(v.x-last[side].v.x,v.z-last[side].v.z));contacts++;}
     last[side]={v,contact:s[key]};
    }
    const y=g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3()).y;minHeight=Math.min(minHeight,y);maxHeight=Math.max(maxHeight,y);
   }
   timings.sort((a,b)=>a-b);
   metrics[mode][scenario]={period,hipRange:[minHeight,maxHeight],consecutivePlantedSamples:contacts,maxPlantedDriftM:drift.length?Math.max(...drift):null,meanPlantedDriftM:drift.length?drift.reduce((a,b)=>a+b,0)/drift.length:null,headlessPlayerUpdateMs:{median:timings[180],p95:timings[342]}};
  }
 }
}
await writeFile(new URL('runtime-poses.json',work),JSON.stringify(output));
await writeFile(new URL('runtime-metrics.json',work),JSON.stringify(metrics,null,2)+'\n');console.log(metrics);
