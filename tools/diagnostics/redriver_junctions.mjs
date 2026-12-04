import {mkdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {launchGame} from './gameSession.mjs';
const out=resolve('render-backups/redriver2_behavior_20261110/junctions');await mkdir(out,{recursive:true});let session,report={};
try{
 session=await launchGame(out,{port:9265,spawnPoint:'-596,60'});const {page}=session;
 report.result=await page.eval(`(async()=>{
  const traffic=game.traffic;
  const {junctionPath,laneSpeedLimit}=await import('app://game/src/trafficLanes.js');
  game.police.setEnabled(false);game.car.position.set(-630,1,90);game.player.position.set(-580,0,100);
  for(const car of [...traffic.cars])traffic.discardCar(car);traffic.cars=[];
  traffic.spawn=traffic.spawnParked=()=>null;traffic.nodeLight=()=>false;
  const actors=[];
  for(const [from,to,dir,nextDir] of [[25820,25821,-1,1],[25850,25848,-1,-1]]){
   const edge=traffic.edges.find(e=>e.id===from),next=traffic.edges.find(e=>e.id===to);
   const car=traffic.spawnAt({edge,dir,s:edge.length*.35});car.next={edge:next,dir:nextDir,turn:1};
   car.next.path=junctionPath(edge,dir,car.next,car.s);
   car.speed=Math.min(6,car.next.path.speed,laneSpeedLimit(edge,dir,car.s,6))*.9;
   actors.push({car,target:to,initialSpeed:car.speed,complete:false,maxHeading:0,maxStep:0,maxVisualError:0,previous:car.pos.clone(),yaw:car.yaw});
  }
  const began=performance.now();
  await new Promise(resolve=>{const frame=()=>{
   for(const a of actors){
    const car=a.car;
    a.maxHeading=Math.max(a.maxHeading,Math.abs(Math.atan2(Math.sin(car.yaw-a.yaw),Math.cos(car.yaw-a.yaw))));
    a.maxStep=Math.max(a.maxStep,car.pos.distanceTo(a.previous));a.maxVisualError=Math.max(a.maxVisualError,car.visual.position.distanceTo(car.pos));
    a.previous.copy(car.pos);a.yaw=car.yaw;
    if(car.edge?.id===a.target){a.complete=true;car.parked=true}
   }
   if(actors.every(a=>a.complete)||performance.now()-began>30000)resolve();else requestAnimationFrame(frame);
  };requestAnimationFrame(frame)});
  return actors.map(a=>({target:a.target,initialSpeed:a.initialSpeed,complete:a.complete,maxHeading:a.maxHeading,maxStep:a.maxStep,maxVisualError:a.maxVisualError}));
 })()`,60000);
 report.runtimeErrors=page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Inspector.targetCrashed');
 await session.screenshot('junctions.png');
 if(report.runtimeErrors.length||report.result.some(r=>!r.complete||r.maxHeading>.3||r.maxVisualError>1e-6))throw Error('Junction audit failed');
 console.log(JSON.stringify(report));
}catch(error){report.error=String(error);console.log('ERROR',String(error),JSON.stringify(report));process.exitCode=1}
finally{await writeFile(join(out,'report.json'),JSON.stringify(report,null,2));await session?.close()}
