import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {VehicleEntry} from '../src/vehicleEntry.js';
import {planVehicleEntry,carPoint,carLocal,vehicleEntryLayout} from '../src/vehicleEntryPath.js';
import {createVehicleDoor} from '../src/vehicleDoor.js';
import {Player} from '../src/player.js';
import {buildEmbeddedCharacter} from '../src/embeddedCharacter.js';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';
import {makeCar,controls} from './helpers/driving-fixture.mjs';
import {realCar} from '../tools/vehicle_entry/model.mjs';

const flat={groundHeight:()=>0,pushSphere:()=>false};
function vehicle(){
 const group=new T.Group(),body=new T.Group();group.add(body);
 const material=new T.MeshStandardMaterial({color:'#153d43'}),geometry=new T.BoxGeometry(1.96,1.4,4.8);
 const shell=new T.Mesh(geometry,material);shell.position.y=.7;body.add(shell);
 return {group,body,position:group.position,yaw:0,halfWidth:.98,halfLength:2.4,speed:0,wrecked:false,get left(){return new T.Vector3(Math.cos(this.yaw),0,-Math.sin(this.yaw));}};
}
function basic(){const player=new Player(new T.Scene());player.position.set(2.4,0,-.3);return {player,car:vehicle()};}
const area=geometry=>{
 const p=geometry.attributes.position,idx=geometry.index,a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3();let total=0;
 for(let i=0;i<(idx?idx.count:p.count);i+=3){a.fromBufferAttribute(p,idx?idx.getX(i):i);b.fromBufferAttribute(p,idx?idx.getX(i+1):i+1);c.fromBufferAttribute(p,idx?idx.getX(i+2):i+2);total+=b.sub(a).cross(c.sub(a)).length()/2;}return total;
};

test('approach routes around the footprint from either side, at different headings',()=>{
 for(const yaw of [0,.7,Math.PI/2])for(const side of [1,-1]){
  const {player,car}=basic();car.yaw=yaw;car.group.rotation.y=yaw;car.position.set(10,0,-7);player.position.copy(carPoint(car,new T.Vector3(side*2,0,-.3)));
  const route=planVehicleEntry(player,car,flat,[]);assert.ok(route);
  for(let i=1;i<route.points.length;i++)for(let k=0;k<40;k++){
   const p=carLocal(car,route.points[i-1].clone().lerp(route.points[i],k/40));assert.ok(Math.abs(p.x)>=car.halfWidth+.01||Math.abs(p.z)>=car.halfLength+.01,'path crosses the body');
  }
  if(side<0)assert.ok(route.points.length>=4,'walk around the front or back');
 }
});

test('unsafe moving, airborne, reserved or blocked targets are rejected',()=>{
 const {player,car}=basic();car.speed=3;assert.equal(planVehicleEntry(player,car,flat),null);car.speed=0;
 player.onGround=false;assert.equal(planVehicleEntry(player,car,flat),null);player.onGround=true;
 car.entryReserved=true;assert.equal(planVehicleEntry(player,car,flat),null);delete car.entryReserved;
 assert.equal(planVehicleEntry(player,car,{...flat,pushSphere:()=>true}),null);
});

test('a vehicle moving onto the approach path cancels the entry',()=>{
 const {player,car}=basic(),other=vehicle();other.position.set(30,0,30);
 const plan=planVehicleEntry(player,car,flat,[other]),entry=new VehicleEntry({player,world:flat});assert.ok(entry.start(car,plan));
 other.position.copy(player.position);entry.update(1/60);assert.equal(entry.active,null);assert.equal(car.entryReserved,undefined);assert.ok(player.group.visible);
});

test('temporary driver door preserves closed surface, material, and original geometry on cleanup',()=>{
 const {car}=basic(),mesh=car.body.children[0],source=mesh.geometry,material=mesh.material,total=area(source);
 const door=createVehicleDoor(car,vehicleEntryLayout(car));assert.ok(door.available);
 let sum=0;car.body.traverse(o=>{if(o.isMesh&&!o.userData.entryInterior)sum+=area(o.geometry);});assert.ok(Math.abs(sum-total)<1e-5,`${sum} vs ${total}`);
 for(const m of door.pivot.children)if(!m.userData.entryInterior)assert.equal(m.material,material);
 const before=door.handleWorld();door.setOpen(1);const after=door.handleWorld();assert.ok(after.x>before.x+.4);
 door.dispose();door.dispose();assert.equal(mesh.geometry,source);assert.equal(car.body.children.length,1);assert.equal(mesh.material,material);
});

test('entry remains visible until complete, opens/closes once, and restores reservations',()=>{
 const {player,car}=basic(),plan=planVehicleEntry(player,car,flat),events=[];
 const entry=new VehicleEntry({player,world:flat,onComplete:v=>{assert.equal(v,car);events.push('complete');player.group.visible=false;},audio:{doorClose:()=>events.push('close')}});
 assert.ok(entry.start(car,plan,{onDoorOpen:()=>events.push('open')}));assert.ok(car.entryReserved);assert.ok(player.group.visible);
 assert.equal(entry.start(car,plan),false);
 for(let i=0;i<400&&entry.active;i++){entry.update(1/60);if(entry.active)assert.ok(player.group.visible);}
 assert.equal(entry.active,null);assert.equal(car.entryReserved,undefined);assert.deepEqual(events,['open','close','complete']);
});

test('cancellation during every stage leaves a visible grounded player outside the car',()=>{
 for(const stage of ['approach','open','enter','close']){
  const {player,car}=basic(),plan=planVehicleEntry(player,car,flat),source=car.body.children[0].geometry,events=[];
  const entry=new VehicleEntry({player,world:flat,onComplete:()=>events.push('complete')});entry.start(car,plan);
  for(let i=0;i<400&&entry.active.stage!==stage;i++)entry.update(1/60);
  assert.equal(entry.active.stage,stage);assert.ok(entry.cancel());assert.ok(player.group.visible&&player.onGround);
  assert.ok(carLocal(car,player.position).x>car.halfWidth+player.radius);assert.equal(car.entryReserved,undefined);assert.equal(car.body.children[0].geometry,source);assert.equal(events.length,0);
 }
});

test('real character uses a seated skeleton pose and resumes locomotion after cancellation',async()=>{
 const {gltf:g}=await loadCharacter(new URL('../assets/characters/morocco/morocco.glb',import.meta.url)),character=buildEmbeddedCharacter(g),player=new Player(new T.Scene(),character),car=vehicle();
 player.position.set(2.4,0,-.3);player.rig.apply(.1,1,{speed:0,onGround:true});const entry=new VehicleEntry({player,world:flat});entry.start(car,planVehicleEntry(player,car,flat));
 let seated=false;
 for(let i=0;i<400&&entry.active;i++){
  entry.update(1/60);player.group.updateWorldMatrix(true,true);
  g.scene.traverse(o=>{if(o.isBone)assert.ok(o.quaternion.toArray().every(Number.isFinite));});
  if(entry.active?.stage==='close'){
   const hips=g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3());assert.ok(hips.y<.65);assert.ok(Math.abs(hips.x-car.position.x)<car.halfWidth);seated=true;break;
  }
 }
 assert.ok(seated);entry.cancel();player.rig.apply(.05,1,{speed:0,onGround:true});
 assert.ok(g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3()).y>.85,'standing hips restored');
 assert.ok(player.group.visible);assert.ok(player.rig.clipState().Idle>.9);
});

test('deferred geometry preparation can be cancelled without modifying a shared model',()=>{
 const {car}=basic(),mesh=car.body.children[0],source=mesh.geometry;
 const door=createVehicleDoor(car,vehicleEntryLayout(car),{deferred:true});assert.equal(door.ready,false);
 door.prepare(0);door.dispose();assert.equal(mesh.geometry,source);assert.equal(car.body.children.length,1);
});

test('damage and repair cancel entry before touching temporary geometry',()=>{
 for(const operation of ['dent','wreck','repair']){
  const player=new Player(new T.Scene()),car=makeCar();player.position.set(2.4,0,-.3);
  const mesh=new T.Mesh(new T.BoxGeometry(1.96,1.4,4.8),new T.MeshStandardMaterial());mesh.position.y=.7;car.body.add(mesh);
  const entry=new VehicleEntry({player,world:flat});entry.start(car,planVehicleEntry(player,car,flat));
  for(let i=0;i<10&&entry.active;i++)entry.update(1/60);
  car[operation](1,0,.1);assert.equal(entry.active,null);assert.equal(car.entryReserved,undefined);assert.equal(car.entryCancel,undefined);
  assert.ok(mesh.geometry.attributes.position.array.every(Number.isFinite));
 }
});

test('holding the accelerator cannot drive the vehicle before installation finishes',()=>{
 const player=new Player(new T.Scene()),car=makeCar();player.position.set(2.4,0,-.3);let driving=false;
 const entry=new VehicleEntry({player,world:flat,onComplete:()=>{driving=true;}});entry.start(car,planVehicleEntry(player,car,flat));
 for(let i=0;i<500&&!driving;i++){car.update(1/60,controls(1),false,flat);entry.update(1/60);assert.ok(Math.abs(car.speed)<.05);}
 assert.ok(driving);for(let i=0;i<120;i++)car.update(1/60,controls(1),true,flat);assert.ok(car.speed>1);
});

test('actual BMW doorway prepares cooperatively and the character fits beneath the roof',async()=>{
 const {car}=await realCar(),{gltf:g}=await loadCharacter(new URL('../assets/characters/morocco/morocco.glb',import.meta.url)),character=buildEmbeddedCharacter(g),player=new Player(new T.Scene(),character);
 player.position.set(2.7,0,-.65);let completed=0;const entry=new VehicleEntry({player,world:flat,onComplete:()=>completed++}),plan=planVehicleEntry(player,car,flat);
 assert.ok(entry.start(car,plan));assert.equal(entry.active.door.ready,false);
 let triangles=0,samples=0,maxHead=0,gripSamples=0;
 for(let i=0;i<360&&entry.active;i++){
  entry.update(1/60);player.group.updateWorldMatrix(true,true);
  if(entry.active){triangles=Math.max(triangles,entry.active.door.triangles);
   if(entry.active.stage==='open'&&entry.active.handContact){const hand=g.scene.getObjectByName('LeftHand').getWorldPosition(new T.Vector3());assert.ok(hand.distanceTo(entry.active.door.handleWorld())<.10,'hand follows the opening handle');gripSamples++;}
   if(entry.active.stage==='enter'&&player.position.x<car.halfWidth){const head=g.scene.getObjectByName('Head').getWorldPosition(new T.Vector3());maxHead=Math.max(maxHead,head.y+.23);assert.ok(head.y+.23<entry.active.layout.roof+.005);samples++;}
  }
 }
 assert.equal(completed,1);assert.ok(triangles>100);assert.ok(samples>10);assert.ok(maxHead<1.40);assert.ok(gripSamples>10);
});
