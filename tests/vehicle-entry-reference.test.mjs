import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {realCar} from '../tools/vehicle_entry/model.mjs';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';
import {buildEmbeddedCharacter} from '../src/embeddedCharacter.js';
import {Player} from '../src/player.js';
import {VehicleEntry,VEHICLE_ENTRY_TIMING} from '../src/vehicleEntry.js';
import {planVehicleEntry,carPoint,carLocal} from '../src/vehicleEntryPath.js';

for(const [name,path,length,fps,yaw]of [
 ['BMW','assets/cars/bmw_m8.glb',5.08,60,0],
 ['BMW tournée','assets/cars/bmw_m8.glb',5.08,30,1.1],
 ['Classe S','assets/cars/mercedes_s600.glb',5.11,30,1.1],
 ['Aventador','assets/traffic/aventador.glb',4.78,60,-.8]
])test(`reference sequence: planted support leg, right leg first, sill, roof and door contacts — ${name}`,async(t)=>{
 const {car}=await realCar({path:new URL('../'+path,import.meta.url),length});car.position.set(3,1.4,-2);car.yaw=yaw;car.group.rotation.y=yaw;
 const world={groundHeight:()=>1.4,pushSphere:()=>false},g=(await loadCharacter(new URL('../assets/characters/morocco/morocco.glb',import.meta.url))).gltf;
 const player=new Player(new T.Scene(),buildEmbeddedCharacter(g));player.position.copy(carPoint(car,new T.Vector3(2.7,0,-.65)));
 for(let i=0;i<60;i++)player.rig.apply(1/60,1,{speed:0,onGround:true});player.group.updateWorldMatrix(true,true);
 let completed=0;const entry=new VehicleEntry({player,world,onComplete:()=>completed++});assert.ok(entry.start(car,planVehicleEntry(player,car,world)));
 const layout=entry.active.layout,point=name=>carLocal(car,g.scene.getObjectByName(name).getWorldPosition(new T.Vector3()));
 let rightFirst=null,leftFirst=null,planted=null,plantDrift=0,roofMargin=Infinity,sillMargin=Infinity,maxGripError=0,maxOuterGripError=0,contactSamples=0,holdSamples=0;
 for(let i=0;i<fps*8&&entry.active;i++){
  entry.update(1/fps);player.group.updateWorldMatrix(true,true);const a=entry.active;if(!a||a.stage==='approach')continue;
  const right=point('RightFoot'),left=point('LeftFoot'),head=point('Head');
  if(a.stage==='open'&&a.handContact)maxOuterGripError=Math.max(maxOuterGripError,g.scene.getObjectByName('LeftHand').getWorldPosition(new T.Vector3()).distanceTo(a.door.handleWorld()));
  if(a.stage==='enter'){
   assert.ok(Math.abs(a.door.pivot.rotation.y+1.12)<1e-6,'door stays fully open while legs pass');holdSamples++;
   if(right.x<layout.width&&rightFirst===null)rightFirst=a.time;
   if(left.x<layout.width&&leftFirst===null)leftFirst=a.time;
   if(a.time>.53&&a.time<VEHICLE_ENTRY_TIMING.enter*.70){if(!planted)planted=left.clone();plantDrift=Math.max(plantDrift,left.distanceTo(planted));}
   for(const foot of [left,right])if(Math.abs(foot.x-layout.width)<.045){sillMargin=Math.min(sillMargin,foot.y-.10-layout.bottom);}
  }
  if(a.stage==='enter'||a.stage==='close'){
   if(head.x<layout.width-.03)roofMargin=Math.min(roofMargin,layout.roof-head.y-.23);
  }
  if(a.stage==='close'){
   assert.ok(left.x<layout.width-.1&&right.x<layout.width-.1,'both feet inside before closing');
   if(a.time<.48){maxGripError=Math.max(maxGripError,g.scene.getObjectByName('LeftHand').getWorldPosition(new T.Vector3()).distanceTo(a.door.pullWorld()));contactSamples++;}
  }
 }
 const metrics={rightFirst,leftFirst,plantDrift,roofMargin,sillMargin,maxGripError,maxOuterGripError,contactSamples};t.diagnostic(JSON.stringify(metrics));
 assert.equal(completed,1);assert.ok(holdSamples>fps);assert.ok(rightFirst!==null&&leftFirst>rightFirst+.3);
 assert.ok(plantDrift<.055,`outside foot slides: ${plantDrift}`);assert.ok(sillMargin>.025,`shoe clips sill: ${sillMargin}`);
 assert.ok(roofMargin>.015,`head clips roof: ${roofMargin}`);assert.ok(maxOuterGripError<.10,`outer door grip unreachable: ${maxOuterGripError}`);assert.ok(contactSamples>5&&maxGripError<.09,`inner door grip unreachable: ${maxGripError}`);
});
