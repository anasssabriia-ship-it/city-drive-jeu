import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import * as T from 'three';
import {realCar,exportCar} from './model.mjs';
import {loadCharacter} from '../morocco_character/shoulder_io.mjs';
import {buildEmbeddedCharacter} from '../../src/embeddedCharacter.js';
import {Player} from '../../src/player.js';
import {VehicleEntry} from '../../src/vehicleEntry.js';
import {planVehicleEntry} from '../../src/vehicleEntryPath.js';

const carOptions=process.env.ENTRY_CAR?{path:new URL(process.env.ENTRY_CAR,'file://'+process.cwd()+'/'),length:Number(process.env.ENTRY_CAR_LENGTH??5.08)}:{};
const work=process.env.ENTRY_OUTPUT?new URL(process.env.ENTRY_OUTPUT, 'file://'+process.cwd()+'/'):new URL('./',import.meta.url),{car,raw}=await realCar(carOptions);
const characterPath=process.env.MOROCCO_GLB??new URL('../../assets/characters/morocco/morocco.glb',import.meta.url);
const characterSource=await loadCharacter(characterPath),g=characterSource.gltf;g.scene.updateMatrixWorld(true);
const bind={};g.scene.traverse(o=>{if(o.isBone)bind[o.name]=o.matrixWorld.toArray();});
const character=buildEmbeddedCharacter(g,1.8),player=new Player(new T.Scene(),character);player.position.set(2.7,0,-.65);
const world={groundHeight:()=>0,pushSphere:()=>false};for(let i=0;i<60;i++)player.rig.apply(1/60,1,{speed:0,onGround:true});
let complete=false,opened=false;const entry=new VehicleEntry({player,world,onComplete:()=>{complete=true;player.group.visible=false;}});
const plan=planVehicleEntry(player,car,world,[]),start=performance.now();if(!entry.start(car,plan,{onDoorOpen:()=>{opened=true;}}))throw Error('Cannot enter actual BMW');
const prepareMs=performance.now()-start,layout=entry.active.layout;
let triangles=0,exported=false;
const frames=[],roofSamples=[],timings=[],prepareTimings=[],grips=[],contacts=[];
for(let i=0;i<360&&!complete;i++){
 const preparing=!entry.active.door.ready,frameStart=performance.now();entry.update(1/60);const elapsed=performance.now()-frameStart;timings.push(elapsed);if(preparing)prepareTimings.push(elapsed);player.group.updateWorldMatrix(true,true);
 const a=entry.active,head=g.scene.getObjectByName('Head').getWorldPosition(new T.Vector3());
 if(a?.door.ready&&!exported){const angle=a.door.pivot.rotation.y;a.door.pivot.rotation.y=0;await exportCar(car,raw,new URL('car-preview.glb',work));a.door.pivot.rotation.y=angle;triangles=a.door.triangles;exported=true;}
 if(a?.stage==='enter'&&player.position.x<car.halfWidth+.08)roofSamples.push({time:i/60,x:player.position.x,headY:head.y,topEstimate:head.y+.23,roof:layout.roof});
 if(a&&a.stage!=='approach'){const point=name=>g.scene.getObjectByName(name).getWorldPosition(new T.Vector3()).toArray();contacts.push({stage:a.stage,time:a.time,root:player.position.toArray(),angle:a.door.pivot.rotation.y,head:point('Head'),hips:point('Hips'),leftFoot:point('LeftFoot'),rightFoot:point('RightFoot'),leftHand:point('LeftHand'),leftTarget:a.leftHandTarget?.toArray(),pull:a.door.pullWorld().toArray()});}
 if(a?.stage==='enter')grips.push({time:i/60,error:g.scene.getObjectByName('LeftHand').getWorldPosition(new T.Vector3()).distanceTo(a.leftHandTarget)});
 if(i%3===0||complete){const bones={};g.scene.traverse(o=>{if(o.isBone)bones[o.name]=o.matrixWorld.toArray();});frames.push({time:i/60,stage:a?.stage??'complete',visible:player.group.visible,position:player.position.toArray(),doorAngle:a?.door.pivot.rotation.y??0,bones});}
}
timings.sort((a,b)=>a-b);
const characterAfter=await readFile(characterPath),carAfter=await readFile(carOptions.path??new URL('../../assets/cars/bmw_m8.glb',import.meta.url));
if(!characterSource.data.equals(characterAfter)||!raw.data.equals(carAfter))throw Error('Source asset changed during entry');
const hash=buffer=>createHash('sha256').update(buffer).digest('hex');
const report={complete,opened,startMilliseconds:prepareMs,preparationUpdates:prepareTimings.length,maxPreparationUpdateMs:Math.max(...prepareTimings),medianUpdateMs:timings[Math.floor(timings.length/2)],doorTriangles:triangles,layout:JSON.parse(JSON.stringify(layout)),duration:frames.at(-1).time,frames:frames.length,maxHeadTopInDoor:Math.max(...roofSamples.map(s=>s.topEstimate)),maxInsertionHandError:Math.max(...grips.map(s=>s.error)),grips,roofSamples,characterFileBytes:characterAfter.length,sourceCarGlbUnchanged:true,sourceCharacterGlbUnchanged:true,assets:{characterSha256:hash(characterAfter),carSha256:hash(carAfter)},electronLaunched:false};
await writeFile(new URL('contacts.json',work),JSON.stringify(contacts));
await writeFile(new URL('poses.json',work),JSON.stringify({bind,frames}));await writeFile(new URL('audit.json',work),JSON.stringify(report,null,2)+'\n');
console.log({...report,roofSamples:report.roofSamples.length,grips:report.grips.length});
