import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {VehicleEntry,planVehicleExit} from '../src/vehicleEntry.js';
import {carLocal} from '../src/vehicleEntryPath.js';
import {Player} from '../src/player.js';
import {buildEmbeddedCharacter} from '../src/embeddedCharacter.js';
import {realCar} from '../tools/vehicle_entry/model.mjs';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';
const flat={groundHeight:()=>0,pushSphere:()=>false};

test('exit rejects both blocked sides, supports passenger side and checks the door sweep',async()=>{
 const {car}=await realCar(),player=new Player(new T.Scene());
 assert.equal(planVehicleExit(player,car,{...flat,pushSphere:()=>true}),null);
 assert.equal(planVehicleExit(player,car,{...flat,pushSphere:p=>p.x>0}).side,-1);
 const obstacle={position:new T.Vector3(1.9,0,-.2),yaw:0,halfWidth:.55,halfLength:1};
 assert.equal(planVehicleExit(player,car,flat,[obstacle]).side,-1);
});

for(const [name,path,length,side,fps]of [
 ['S600','assets/cars/mercedes_s600_lite.glb',5.11,1,60],
 ['S600 passenger','assets/cars/mercedes_s600_lite.glb',5.11,-1,30],
 ['Aventador','assets/traffic/aventador_lite.glb',4.78,1,60],
 ['Logan','assets/traffic/petit_taxi_lite.glb',4.29,1,30],
 ['Lodgy','assets/traffic/grand_taxi_lite.glb',4.5,1,60]
])test(`animated exit keeps original geometry and a finite grounded pose — ${name}`,async(t)=>{
 const {car}=await realCar({path:new URL('../'+path,import.meta.url),length});
 const g=(await loadCharacter(new URL('../assets/characters/morocco/morocco.glb',import.meta.url))).gltf;
 const player=new Player(new T.Scene(),buildEmbeddedCharacter(g));player.position.copy(car.position);player.group.visible=false;
 const world={...flat,pushSphere:p=>side<0&&p.x>0};let completed=0,opened=0,closed=0;
 const original=new Map();car.body.traverse(o=>{if(o.isMesh)original.set(o,o.geometry);});
 const entry=new VehicleEntry({player,world,audio:{doorOpen:()=>opened++,doorClose:()=>closed++}});
 assert.ok(entry.startExit(car,{onComplete:()=>completed++}));let frames=0,roofMargin=Infinity,maxRootStep=0,last=null,closedWithFeet=false;
 for(let i=0;i<fps*9&&entry.active;i++){
  entry.update(1/fps);const a=entry.active;player.group.updateWorldMatrix(true,true);
  if(!a)continue;
  if(a.stage==='exitBrake')continue;frames++;
  assert.ok(player.group.visible&&car.entryReserved);
  if(last)maxRootStep=Math.max(maxRootStep,last.distanceTo(player.position));last=player.position.clone();
  g.scene.traverse(o=>{if(o.isBone)assert.ok(o.quaternion.toArray().every(Number.isFinite));});
  const head=carLocal(car,g.scene.getObjectByName('Head').getWorldPosition(new T.Vector3()));
  if(side*head.x<a.layout.width-.03)roofMargin=Math.min(roofMargin,a.layout.roof-head.y-.23);
  if(a.stage==='exitClose'){
   assert.ok(side*player.position.x>car.halfWidth+.6);closedWithFeet=true;
  }
 }
 t.diagnostic(JSON.stringify({frames,roofMargin,maxRootStep}));
 assert.equal(completed,1);assert.equal(opened,1);assert.equal(closed,1);assert.ok(closedWithFeet);
 assert.ok(frames>fps*2.5);assert.ok(maxRootStep<.12);assert.ok(roofMargin>-.03);
 assert.equal(car.entryReserved,undefined);assert.equal(player.position.y,0);assert.ok(player.group.visible);
 for(const [mesh,geometry]of original)assert.equal(mesh.geometry,geometry);
 player.rig.apply(1/fps,1,{speed:0,onGround:true});
 assert.ok(g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3()).y>.85);
});

test('exit waits for a slow moving car to stop and cancellation restores the seat',async()=>{
 const {car}=await realCar(),player=new Player(new T.Scene()),entry=new VehicleEntry({player,world:flat});
 player.group.visible=false;car.speed=6;assert.equal(entry.startExit(car),false);
 car.speed=4;assert.ok(entry.startExit(car));for(let i=0;i<30;i++)entry.update(1/60);
 assert.equal(entry.active.stage,'exitBrake');assert.equal(player.group.visible,false);
 car.speed=0;for(let i=0;i<5;i++)entry.update(1/60);
 assert.ok(entry.cancel());assert.equal(player.group.visible,false);assert.equal(car.entryReserved,undefined);
});
