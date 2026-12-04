import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
import { Weapons,rayBox,raySphere } from '../src/weapons.js';
import { WorldCollider } from '../src/collision.js';

function fixture(world={raycast:()=>null}) {
  const hits=[],events=[];
  const camera=new THREE.PerspectiveCamera();camera.position.set(0,1.25,-3);camera.lookAt(0,1.25,10);
  const player={position:new THREE.Vector3(),yaw:0,speed:0,running:false};
  const game={camera,player,world,vehicles:[],crowd:{people:[],panic(){}},effects:{tracer(){events.push('tracer');},muzzle(){},sparks(){}},
    audio:{click(){},shot(){events.push('shot');},reload(){}},police:{addHeat(){}},
    onPersonHit:(person,damage,point)=>hits.push({person,damage,point}),damageCar:car=>hits.push({car}),damageTraffic:car=>hits.push({traffic:car}),recoil(){}};
  const weapons=new Weapons(game);weapons.select(1);weapons.random=()=>0;
  return {game,weapons,hits,events};
}
const person=(z=10)=>({pos:new THREE.Vector3(0,0,z),state:'walk',height:1,width:1});
function wallAt(x,z,width=.3) {
  const g=new THREE.BoxGeometry(width,3,.05).translate(x,1.5,z).toNonIndexed();return new WorldCollider(g);
}

test('ray queries use the front surface and handle inside, misses and parallel box slabs',()=>{
  const o=new THREE.Vector3(),d=new THREE.Vector3(0,0,1);
  assert.equal(raySphere(o,d,new THREE.Vector3(0,0,5),1),4);
  assert.equal(raySphere(o,d,new THREE.Vector3(0,0,-5),1),null);
  assert.equal(raySphere(o,d,new THREE.Vector3(),1),0);
  assert.equal(rayBox(o,d,new THREE.Vector3(0,0,5),0,1,2,1),4);
  assert.equal(rayBox(new THREE.Vector3(3,0,0),d,new THREE.Vector3(0,0,5),0,1,2,1),null);
});

test('a single pistol press consumes one round, holding does not turn it automatic',()=>{
  const {weapons,events}=fixture();
  weapons.update(1/60,{pressed:true,held:true},true);
  for(let i=0;i<100;i++)weapons.update(1/60,{pressed:false,held:true},true);
  assert.equal(weapons.ammo.clip,14);assert.equal(events.filter(e=>e==='shot').length,1);
});

test('automatic cadence stays close at 20, 60 and 120 FPS rather than resetting the interval each frame',()=>{
  const shots=[20,60,120].map(fps=>{
    const f=fixture();f.weapons.select(2);
    for(let i=0;i<fps;i++)f.weapons.update(1/fps,{pressed:i===0,held:true},true);
    return f.events.filter(e=>e==='shot').length;
  });
  assert.ok(Math.max(...shots)-Math.min(...shots)<=1,shots.join(','));
  assert.ok(shots.every(n=>n>=11&&n<=13));
});

test('reload is timed, transfers only available rounds and cancellation/switching cannot duplicate ammo',()=>{
  const {weapons}=fixture();weapons.ammo.clip=8;weapons.ammo.reserve=4;
  assert.ok(weapons.reload());weapons.update(.5,{pressed:true,held:true},true);
  assert.equal(weapons.ammo.clip,8);
  weapons.select(2);weapons.select(1);assert.equal(weapons.reloading,false);assert.equal(weapons.ammo.clip,8);
  weapons.reload();weapons.update(2,{pressed:false,held:false},true);
  assert.equal(weapons.ammo.clip,12);assert.equal(weapons.ammo.reserve,0);
  assert.equal(weapons.reload(),false);
});

test('empty magazines initiate reload; sprinting, interaction/vehicle and reloading suppress shots',()=>{
  const f=fixture();f.weapons.ammo.clip=0;
  f.weapons.update(.016,{pressed:true,held:true},true);assert.equal(f.weapons.reloading,true);
  assert.equal(f.events.filter(e=>e==='shot').length,0);
  f.weapons.update(.016,{pressed:true,held:true},false);assert.equal(f.weapons.reloading,false);
  f.weapons.refill();f.game.player.running=true;f.game.player.speed=4.8;
  f.weapons.update(.016,{pressed:true,held:true},true);assert.equal(f.weapons.ammo.clip,15);
});

test('muzzle trajectory is blocked by a wall the third-person camera can see around',()=>{
  const f=fixture(wallAt(-.25,2));f.game.crowd.people.push(person());
  f.weapons.update(.016,{pressed:true,held:true},true);
  assert.equal(f.hits.length,0);assert.equal(f.events.filter(e=>e==='tracer').length,1);
});

test('a barrel poking through a wall does not bypass the obstruction behind the muzzle',()=>{
  const f=fixture(wallAt(-.1,.28,.3));f.game.crowd.people.push(person());
  f.weapons.update(.016,{pressed:true,held:true},true);assert.equal(f.hits.length,0);
});

test('the nearest visible person or vehicle is hit, while walls stop both targeting and damage',()=>{
  const f=fixture(),near=person(5),far=person(10);f.game.crowd.people.push(far,near);
  f.weapons.update(.016,{pressed:true,held:true},true);assert.equal(f.hits[0].person,near);
  const blocked=fixture(wallAt(0,3,3));blocked.game.crowd.people.push(person(5));
  blocked.weapons.update(.016,{pressed:true,held:true},true);assert.equal(blocked.hits.length,0);
  const covered=fixture();covered.game.crowd.people.push(person(10));
  const car={position:new THREE.Vector3(0,0,5),yaw:0,halfWidth:1,halfLength:2};covered.game.vehicles.push(car);
  covered.weapons.update(.016,{pressed:true,held:true},true);assert.equal(covered.hits[0].car,car);
});

test('aiming at the rendered head height distinguishes head, torso and leg damage',()=>{
  const damage=[1.7,1.25,.35].map(y=>{
    const f=fixture();f.game.camera.position.y=y;f.game.camera.lookAt(0,y,10);f.game.crowd.people.push(person());
    f.weapons.update(.016,{pressed:true,held:true},true);
    assert.equal(f.hits.length,1);return f.hits[0].damage;
  });
  assert.equal(damage[0],26*1.8);assert.equal(damage[1],26);assert.equal(damage[2],26*.75);
});

test('melee requires a nearby forward target and cannot hit through a wall or behind the player',()=>{
  const f=fixture();f.weapons.select(0);const ahead=person(1);f.game.crowd.people.push(person(-1),ahead);
  f.weapons.update(.016,{pressed:true,held:true},true);assert.equal(f.hits[0].person,ahead);
  const blocked=fixture(wallAt(0,.5,3));blocked.weapons.select(0);blocked.game.crowd.people.push(person(1));
  blocked.weapons.update(.016,{pressed:true,held:true},true);assert.equal(blocked.hits.length,0);
});
