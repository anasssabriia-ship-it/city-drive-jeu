import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';
import * as THREE from 'three';
import { Player } from '../src/player.js';
import { KEYS } from '../src/input.js';
import { VehicleEntry } from '../src/vehicleEntry.js';
import { planVehicleEntry } from '../src/vehicleEntryPath.js';
import { makeCar,controls,simulate,flatWorld } from './helpers/driving-fixture.mjs';

const keys=(f=0,s=0,run=false,jump=false)=>({
  axis:(_,positive)=>positive===KEYS.forward?f:positive===KEYS.right?s:0,
  down:()=>run,justPressed:key=>key==='Space'&&jump,
});
const parked={position:new THREE.Vector3(1000,0,1000),yaw:0,halfWidth:1,halfLength:2};
const makePlayer=()=>new Player(new THREE.Scene());
function move(p,seconds,input) {
  for(let i=0;i<seconds*120;i++)p.update(1/120,input,0,flatWorld,parked);
}

test('original walking/running speeds return, including the original speed while aiming',()=>{
  const p=makePlayer();move(p,2,keys(1));assert.ok(Math.abs(p.speed-3)<1e-6);
  p.aiming=true;move(p,2,keys(1,0,true));assert.ok(Math.abs(p.speed-7.5)<1e-6);
  const diagonal=makePlayer();move(diagonal,2,keys(1,1,true));
  assert.ok(Math.abs(diagonal.speed-7.5)<1e-6);
});

test('the original jump regains its height and lands without a second jump in mid-air',()=>{
  const p=makePlayer();p.update(1/120,keys(0,0,false,true),0,flatWorld,parked);
  const first=p.velY;p.update(1/120,keys(0,0,false,true),0,flatWorld,parked);assert.ok(p.velY<first);
  let apex=p.position.y;
  for(let i=0;i<160;i++){p.update(1/120,keys(),0,flatWorld,parked);apex=Math.max(apex,p.position.y);}
  assert.ok(apex>1.2&&apex<1.3,apex);assert.ok(p.onGround);assert.equal(p.position.y,0);
});

test('REDRIVER2-inspired controls retain throttle response and four physics substeps per frame',()=>{
  const car=makeCar();car.readInputs(.01,controls(1,1),true);
  assert.ok(Math.abs(car.throttle-(1-Math.exp(-.1)))<1e-9);
  assert.ok(Math.abs(car.steer-.015)<1e-9);
  car.speed=.5;car.readInputs(1/60,controls(-1),true);assert.equal(car.gear,1);
  car.speed=0;car.readInputs(1/60,controls(-1),true);assert.equal(car.gear,-1);
  let steps=0;const original=car.substep;
  car.substep=function(dt){steps++;return original.call(this,dt);};
  car.update(1/30,controls(),true,flatWorld);assert.equal(steps,4);
  simulate(car,2,controls(1));assert.ok([...car.position.toArray(),...car.vel.toArray()].every(Number.isFinite));
});

const main=await readFile(new URL('../src/main.js',import.meta.url),'utf8');
const access=main.slice(main.indexOf('// Distance from a point to a car\'s footprint'),main.indexOf('// Invisible walls at the edge of the city.'));
function interaction() {
  const player=makePlayer(),car=makeCar(),events=[];
  player.position.set(2.3,0,0);car.position.set(0,0,0);
  const context={THREE,player,car,homeCar:car,vehicles:[car],traffic:{cars:[]},world:{...flatWorld},
    mode:'foot',ENTER_DISTANCE:3.5,MAX_EXIT_SPEED:5,ABANDONED_MAX:3,
    weapons:{holster:()=>events.push('holster')},audio:{ignition:()=>events.push('ignition'),doorClose:()=>events.push('door')},
    police:{cruisers:[],addHeat:n=>events.push(['heat',n])},felony:{note(){}},FELONY:{COP_CAR:1},
    crowd:{spawn:point=>{events.push(['driver',point.clone()]);return {};},scare(){}},
    game:{groundAt:()=>0},gameHud:{toast:t=>events.push(['toast',t])},planVehicleEntry,removeCar(){},takeFromTraffic:()=>{throw new Error('Unexpected traffic conversion');}};
  context.vehicleEntry=new VehicleEntry({player,world:context.world,audio:context.audio,onComplete:v=>context.finishCarEntry(v)});
  vm.createContext(context);vm.runInContext(access,context);
  return {context,player,car,events};
}

const finishEntry=c=>{for(let i=0;i<600&&c.vehicleEntry.active;i++)c.vehicleEntry.update(1/60);assert.equal(c.vehicleEntry.active,null);};

test('entry waits for the doorway gesture before activating driving',()=>{
  const {context,player,car,events}=interaction();
  context.tryEnterCar();assert.equal(context.mode,'foot');assert.ok(player.group.visible);assert.ok(car.entryReserved);
  assert.ok(!events.includes('ignition'));finishEntry(context);
  assert.equal(context.mode,'car');assert.equal(player.group.visible,false);
  assert.equal(car.entryReserved,undefined);assert.equal(car.engineOn,true);assert.equal(player.speed,0);
  assert.ok(events.includes('ignition'));assert.ok(events.includes('holster'));
});

test('entry rejects airborne/far players and moving cars; theft occurs when the door opens',()=>{
  const f=interaction(),c=f.context;
  f.player.onGround=false;c.tryEnterCar();assert.equal(c.mode,'foot');
  f.player.onGround=true;f.player.position.set(20,0,0);c.tryEnterCar();assert.equal(c.mode,'foot');
  f.player.position.set(2.3,0,0);f.car.speed=8;c.tryEnterCar();assert.equal(c.vehicleEntry.active,null);f.car.speed=0;
  f.player.position.set(2.3,0,0);c.vehicles=[];
  const traffic={visual:new THREE.Group(),halfWidth:1,halfLength:2.4,speed:0};c.traffic.cars=[traffic];
  c.takeFromTraffic=t=>{assert.equal(t,traffic);return f.car;};
  c.tryEnterCar();assert.equal(c.mode,'foot');assert.equal(traffic.speed,0);
  assert.ok(!f.events.some(e=>Array.isArray(e)&&e[0]==='heat'));finishEntry(c);assert.equal(c.mode,'car');
  assert.ok(f.events.some(e=>Array.isArray(e)&&e[0]==='driver'));
  assert.ok(f.events.some(e=>Array.isArray(e)&&e[0]==='heat'&&e[1]===8));
});

test('cancelling before a traffic door opens restores that vehicle without a theft',()=>{
 const f=interaction(),c=f.context;c.vehicles=[];
 const traffic={visual:new THREE.Group(),halfWidth:1,halfLength:2.4,speed:.4};c.traffic.cars=[traffic];
 c.takeFromTraffic=tc=>{assert.equal(tc,traffic);return f.car;};
 let restored=0,removed=0;c.traffic.restoreDetached=(tc,speed)=>{assert.equal(tc,traffic);assert.equal(speed,.4);restored++;};c.removeCar=()=>removed++;
 c.tryEnterCar();assert.ok(c.vehicleEntry.active);c.vehicleEntry.cancel();
 assert.equal(restored,1);assert.equal(removed,1);assert.equal(c.mode,'foot');assert.ok(!f.events.some(e=>Array.isArray(e)&&e[0]==='heat'));
});

test('exit keeps the speed threshold and animates through the unobstructed side',()=>{
  const {context:c,player,car}=interaction();c.tryEnterCar();
  finishEntry(c);
  car.speed=6;c.tryExitCar();assert.equal(c.mode,'car');
  car.speed=4;c.world.pushSphere=p=>p.x>0;c.tryExitCar();
  assert.equal(c.mode,'car');assert.ok(c.vehicleEntry.active);car.speed=0;
  finishEntry(c);
  assert.equal(c.mode,'foot');assert.ok(player.group.visible);assert.ok(player.position.x<0);
  assert.equal(player.position.y,0);assert.ok(player.onGround);
});

test('respawn uses the restored car API and still resets placement and the audio state',()=>{
  const {context:c,player,car}=interaction();c.tryEnterCar();assert.ok(c.vehicleEntry.active);car.speed=12;
  c.CAR_SPAWN_YAW=.8;c.PLAYER_SPAWN=new THREE.Vector3(10,0,12);c.CAR_SPAWN=new THREE.Vector3(15,0,16);
  c.placeOnGround=(position,spawn)=>position.copy(spawn);
  const code=main.slice(main.indexOf('function placeAtSpawn()'),main.indexOf('// Handy from the developer console'));
  vm.runInContext(code,c);c.placeAtSpawn();
  assert.equal(c.mode,'foot');assert.equal(car.speed,0);assert.equal(car.engineOn,false);
  assert.deepEqual(player.position.toArray(),[10,0,12]);assert.deepEqual(car.position.toArray(),[15,0,16]);
  assert.equal(car.yaw,.8);assert.equal(car.resetDynamics,undefined);assert.ok(player.group.visible);
  assert.equal(c.vehicleEntry.active,null);assert.equal(car.entryReserved,undefined);
});
