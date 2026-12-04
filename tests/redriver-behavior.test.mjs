import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as THREE from 'three';
import {laneOffset,lanePoint,laneScale,laneSpeedLimit,junctionPath,junctionPoint} from '../src/trafficLanes.js';
import {readFile} from 'node:fs/promises';
import {steeringStep,pedalTargets} from '../src/driverControls.js';
import {vehicleThreat} from '../src/pedestrianTraffic.js';
import {TireTracks} from '../src/tireTracks.js';
import {trafficSound} from '../src/trafficAudio.js';
import {Crowd} from '../src/crowd.js';
import {makeCar,simulate,controls} from './helpers/driving-fixture.mjs';
import {cpuModule} from './helpers/cpu-modules.mjs';
const {Traffic}=await cpuModule('src/traffic.js',{imports:{'./carGltf.js':'export const loadCarModel=()=>{};',
 './props.js':'export const trafficLightState=()=>globalThis.testTrafficLight??"green";'}});
function edge(a,b,id=0,width=12){return {id,a:id,b:id+1,width,oneway:0,major:true,pts:new Float32Array([...a,...b]),cum:new Float32Array([0,Math.hypot(b[0]-a[0],b[1]-a[1])]),length:Math.hypot(b[0]-a[0],b[1]-a[1])}}
test('lane centres fit single one-way, two-way and multilane roads in both directions',()=>{
 for(const width of [4,6,8,12,14,20]){
  const e=edge([0,-100],[0,0],0,width),p=lanePoint(e,1,20),q=lanePoint(e,-1,80);
  assert.equal(p.x,-q.x);assert.ok(p.x<0);assert.ok(Math.abs(p.x)<width/2);
 }
 assert.equal(laneOffset({...edge([0,0],[0,10]),width:3.5,oneway:1}),0);
 assert.equal(laneOffset({...edge([0,0],[0,10]),width:12}),4.5);
 assert.equal(laneOffset({...edge([0,0],[0,10]),lane:0}),0);
});
test('left and right turns join exact lane endpoints with matching tangents and steady distance',()=>{
 for(const x of [-100,100]){
  const e=edge([0,-100],[0,0]),next={edge:edge([0,0],[x,0],1),dir:1},path=junctionPath(e,1,next);
  const a=lanePoint(e,1,path.startS),b=lanePoint(next.edge,1,path.endS),start=junctionPoint(path,0),end=junctionPoint(path,path.length);
  for(const k of ['x','z','fx','fz']){assert.ok(Math.abs(start[k]-a[k])<1e-6);assert.ok(Math.abs(end[k]-b[k])<1e-6)}
  let last=start;
  for(let s=.1;s<path.length;s+=.1){const p=junctionPoint(path,s);assert.ok(Math.hypot(p.x-last.x,p.z-last.z)<.105);last=p}
  assert.ok(path.speed>2&&path.speed<15);
 }
});
test('real staircase roads and the wide tight bend no longer flip vehicle headings',async()=>{
 const roads=JSON.parse(await readFile(new URL('../assets/roads.json',import.meta.url),'utf8'));
 for(const id of [25817,25834,29372,26267]){
  const [a,b,w,major,oneway,...raw]=roads.edges[id],pts=new Float32Array(raw.map(v=>v/10)),cum=[0];
  for(let i=2;i<pts.length;i+=2)cum.push(cum.at(-1)+Math.hypot(pts[i]-pts[i-2],pts[i+1]-pts[i-1]));
  const e={id,a,b,width:w/10,major:!!major,oneway,pts,cum,length:cum.at(-1)};
  if(id===26267)e.lane=11.5; // Actual configured surface lanes around the underpass.
  for(const dir of oneway?[oneway]:[1,-1]){
   const scale=laneScale(e,dir);let s=0,previous=lanePoint(e,dir,0),iterations=0;
   while(s<e.length&&iterations++<60000){
    const speed=Math.min(10,laneSpeedLimit(e,dir,s,10));s=Math.min(e.length,s+speed/60/scale);
    const p=lanePoint(e,dir,s),angle=Math.abs(Math.atan2(p.fx*previous.fz-p.fz*previous.fx,p.fx*previous.fx+p.fz*previous.fz));
    assert.ok(angle<.25,`road ${id}: heading step ${angle}`);assert.ok(Math.hypot(p.x-previous.x,p.z-previous.z)<.3);previous=p;
   }
   assert.ok(s>=e.length,`road ${id}: no progress`);
  }
 }
});
function trafficFixture(){
 const first=edge([0,-100],[0,0]),second=edge([0,0],[100,0],1),third=edge([100,0],[200,0],2);
 const traffic=new Traffic(new THREE.Scene(),{},null);traffic.nodes=[{edges:[first],light:false},{edges:[first,second],light:false},{edges:[second,third],light:false},{edges:[third],light:false}];
 traffic.edges=[first,second,third];traffic.chooseNext=c=>c.edge===first?{edge:second,dir:1,turn:Math.PI/2}:c.edge===second?{edge:third,dir:1,turn:0}:null;
 const car={edge:first,dir:1,s:60,speed:10,pos:new THREE.Vector3(),visual:new THREE.Group(),yaw:0,hit:0,next:{edge:second,dir:1,turn:Math.PI/2},halfWidth:1,halfLength:2.3,spinners:[],spin:0,wheelRadius:.35};traffic.place(car);car.visual.position.copy(car.pos);
 return {traffic,car,first,second};
}
test('traffic travels through a junction without jumps or visual/collision divergence',()=>{
 const {traffic,car,second}=trafficFixture();let maxJump=0,visited=false;
 for(let i=0;i<800;i++){const before=car.pos.clone();traffic.time+=1/60;traffic.drive(car,1/60,[]);maxJump=Math.max(maxJump,before.distanceTo(car.pos));assert.ok(car.pos.distanceTo(car.visual.position)<1e-9);if(car.edge===second)visited=true}
 assert.ok(visited);assert.ok(maxJump<.3,maxJump);
});
test('zero-length graph edges are excluded from both spawning and junction choices',async()=>{
 const oldFetch=globalThis.fetch;
 globalThis.fetch=async()=>({json:async()=>({nodes:[[0,0],[0,1000]],edges:[[0,1,120,1,0,0,0,0,1000],[1,1,120,1,0,0,1000,0,1000]]})});
 try{
  const traffic=await new Traffic(new THREE.Scene(),{},null).load('fixture',[]);
  assert.equal(traffic.edges.length,1);assert.ok(traffic.nodes.every(n=>n.edges.every(e=>e.length>1)));
  assert.ok(traffic.chooseNext({edge:traffic.edges[0],dir:1}).edge.length>1);
 }finally{globalThis.fetch=oldFetch}
});
test('short links give the turn enough entry distance without moving a car back after the previous junction',async()=>{
 const roads=JSON.parse(await readFile(new URL('../assets/roads.json',import.meta.url),'utf8'));
 const road=id=>{const[a,b,w,major,oneway,...raw]=roads.edges[id],pts=new Float32Array(raw.map(v=>v/10)),cum=[0];for(let i=2;i<pts.length;i+=2)cum.push(cum.at(-1)+Math.hypot(pts[i]-pts[i-2],pts[i+1]-pts[i-1]));return {id,a,b,width:w/10,major:!!major,oneway,pts,cum,length:cum.at(-1)}};
 for(const [from,to,dir,nextDir] of [[25820,25821,-1,1],[25850,25848,-1,-1]]){
  const e=road(from),n=road(to),start=e.length*.35,path=junctionPath(e,dir,{edge:n,dir:nextDir},start);
  assert.ok(path.startS>=start);let previous=junctionPoint(path,0);
  for(let distance=.01;distance<=path.length;distance+=.01){const p=junctionPoint(path,distance),angle=Math.abs(Math.atan2(p.fx*previous.fz-p.fz*previous.fx,p.fx*previous.fx+p.fz*previous.fz));assert.ok(angle<.15,`link ${from} -> ${to}: ${angle}`);previous=p}
 }
});
test('the real traffic speed controller negotiates the sampled roads and underpass lanes without heading flips',async()=>{
 const roads=JSON.parse(await readFile(new URL('../assets/roads.json',import.meta.url),'utf8'));let worst=0;
 for(const id of [25817,25834,29372,29370,26267,30177,26264]){
  const [a,b,w,major,oneway,...raw]=roads.edges[id],pts=new Float32Array(raw.map(v=>v/10)),cum=[0];
  for(let i=2;i<pts.length;i+=2)cum.push(cum.at(-1)+Math.hypot(pts[i]-pts[i-2],pts[i+1]-pts[i-1]));
  const e={id,a,b,width:w/10,major:!!major,oneway,pts,cum,length:cum.at(-1)};if(id===26267)e.lane=11.5;
  for(const dir of oneway?[oneway]:[1,-1]){
   const traffic=new Traffic(new THREE.Scene(),{},null);traffic.nodes=[];traffic.nodes[a]={x:0,z:0,light:false};traffic.nodes[b]={x:0,z:0,light:false};
   const car={edge:e,dir,s:0,speed:Math.min(9.5,laneSpeedLimit(e,dir,0,9.5))*.9,pos:new THREE.Vector3(),visual:new THREE.Group(),yaw:0,hit:0,next:null,keep:true,halfWidth:1,halfLength:2.3,spinners:[],spin:0,wheelRadius:.35};traffic.place(car);
   for(let i=0;i<6000&&car.s<e.length;i++){
    const before=car.yaw;traffic.time+=1/60;traffic.drive(car,1/60,[]);
    const angle=Math.abs(Math.atan2(Math.sin(car.yaw-before),Math.cos(car.yaw-before)));worst=Math.max(worst,angle);
    assert.ok(angle<.25,`edge ${id}, dir ${dir}, s ${car.s}, speed ${car.speed}, heading ${angle}`);
   }
  }
 }
 assert.ok(worst>0);
});
test('red lights stop cars before the turn and green releases their reservation',()=>{
 const {traffic,car,second}=trafficFixture();traffic.nodes[1].light=true;globalThis.testTrafficLight='red';
 try{
  for(let i=0;i<1200;i++){traffic.time+=1/60;traffic.drive(car,1/60,[])}
  assert.equal(car.turn,undefined);assert.ok(car.s<89);assert.ok(car.speed<.1);
  globalThis.testTrafficLight='green';
  for(let i=0;i<1200&&car.edge!==second;i++){traffic.time+=1/60;traffic.drive(car,1/60,[])}
  assert.equal(car.edge,second);assert.ok(traffic.junctions.get(1).until<Infinity);
 }finally{delete globalThis.testTrafficLight}
});
test('traffic uses the signal clock and retries lights whose tile was initially absent',()=>{
 const traffic=new Traffic(new THREE.Scene(),{trafficLightsNear:()=>[]},null);traffic.nodes=[{x:0,z:0}];
 traffic.spawn=traffic.spawnParked=()=>null;traffic.update(.016,new THREE.Vector3(),[],123.5);
 assert.equal(traffic.time,123.5);assert.equal(traffic.nodeLight(0),false);
 traffic.city.trafficLightsNear=()=>[{}];traffic.update(.016,new THREE.Vector3(),[],126);
 assert.equal(traffic.nodeLight(0),true);
});
test('a queue brakes behind a stopped vehicle without passing through it',()=>{
 const {traffic,car}=trafficFixture(),leader={pos:new THREE.Vector3(car.pos.x,0,-20),yaw:0,speed:0,halfWidth:1,halfLength:2.3};
 let closest=Infinity;
 for(let i=0;i<900;i++){
  traffic.time+=1/60;traffic.drive(car,1/60,[leader]);closest=Math.min(closest,leader.pos.z-car.pos.z);
 }
 assert.ok(closest>car.halfLength+leader.halfLength,closest);assert.ok(car.speed<.1);
});
test('digital steering is frame independent and opposing pedals brake before reversing',()=>{
 const values=[];for(const hz of [30,60,120]){let steer=0;for(let i=0;i<hz*.25;i++)steer=steeringStep(steer,1,12,1/hz);values.push(steer)}
 assert.ok(Math.max(...values)-Math.min(...values)<.03);
 assert.equal(steeringStep(.4,0,0,.2),0);
 assert.deepEqual(pedalTargets(-1,1,10),{gear:1,throttle:0,brake:1});assert.equal(pedalTargets(-1,1,0).gear,-1);
 assert.equal(pedalTargets(.3,1,5).throttle,.3);
});
test('the real four-wheel car accelerates, brakes and steers without instability at 30/60 Hz',()=>{
 for(const hz of [30,60]){
  const car=makeCar();simulate(car,4,controls(1),hz);assert.ok(car.speed>8,car.speed);const top=car.speed;
  simulate(car,1,controls(-1),hz);assert.ok(car.speed<top-3);
  simulate(car,2,controls(1,.35),hz);assert.ok(Math.abs(car.yaw)>.05);assert.ok([...car.vel.toArray(),car.yaw,car.position.y].every(Number.isFinite));
 }
});
test('pedestrians anticipate a collision from any car and evade perpendicular to its travel',()=>{
 const person={pos:new THREE.Vector3(0,0,12),yaw:0,speed:0},car={pos:new THREE.Vector3(),yaw:0,speed:15,halfWidth:1,halfLength:2};
 const threat=vehicleThreat(person,[car]);assert.ok(threat&&threat.time<1);assert.ok(Math.abs(Math.cos(threat.yaw))<1e-8);
 assert.equal(vehicleThreat({...person,pos:new THREE.Vector3(5,0,12)},[car]),null);
 assert.equal(vehicleThreat({...person,pos:new THREE.Vector3(0,0,-10)},[car]),null);
 assert.equal(vehicleThreat(person,[{...car,speed:0}]),null);
 assert.equal(vehicleThreat(person,[{...car,pos:new THREE.Vector3(0,5,0)}]),null);
});
test('the actual pedestrian controller moves out of an approaching traffic car corridor',()=>{
 const world={groundHeight:()=>0,pushSphere:()=>false},crowd=new Crowd(new THREE.Scene(),world,{count:0});
 const h=crowd.newPerson({p:new THREE.Vector3(0,0,12),yaw:0}),car={pos:new THREE.Vector3(),yaw:0,speed:15,halfWidth:1,halfLength:2.3};
 h.speed=0;const playerCar={position:new THREE.Vector3(100,0,100),speed:0};
 for(let i=0;i<50;i++){
  car.pos.z=i*15/60;crowd.step(h,1/60,{car:playerCar,player:playerCar.position,driving:true,vehicles:[car]});
  if(Math.abs(h.pos.z-car.pos.z)<car.halfLength+.3)assert.ok(Math.abs(h.pos.x)>car.halfWidth+.3);
 }
 assert.ok(Math.abs(h.pos.x)>2);assert.ok(h.fleeT>0);
});
test('tire strips stay bounded, expire, and break across flight or teleports',()=>{
 const scene=new THREE.Scene(),tracks=new TireTracks(scene,4,10),wheel={};
 for(let i=0;i<12;i++){tracks.track(wheel,i*.2,1,0);tracks.update(.02)}
 assert.equal(scene.children.length,1);assert.equal(tracks.count,4);assert.equal(tracks.mesh.geometry.drawRange.count,24);assert.ok(tracks.position.every(Number.isFinite));
 const head=tracks.head;tracks.track(wheel,100,1,0);assert.equal(tracks.head,head);
 tracks.track(wheel,100.2,1,0,.23,.7,false);tracks.track(wheel,101,1,0);assert.equal(tracks.head,head);
 tracks.update(12);for(let i=3;i<tracks.color.length;i+=4)assert.equal(tracks.color[i],0);
 tracks.dispose();assert.equal(scene.children.length,0);
});
test('traffic sound follows distance, stereo and relative approach with finite bounded controls',()=>{
 const listener={position:new THREE.Vector3(),yaw:0},near={pos:new THREE.Vector3(5,0,0),yaw:-Math.PI/2,speed:12};
 const a=trafficSound(near,listener),b=trafficSound({...near,pos:new THREE.Vector3(70,0,0)},listener),away=trafficSound({...near,yaw:Math.PI/2},listener);
 assert.ok(a.gain>b.gain);assert.ok(a.pan<0);assert.ok(a.pitch>away.pitch);assert.ok(Object.values(a).every(v=>typeof v==='boolean'||Number.isFinite(v)));
});
