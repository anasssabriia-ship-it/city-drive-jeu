import {mkdir,writeFile,appendFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {launchGame} from './gameSession.mjs';
const label=process.argv[2]??'after';if(!/^[\w-]+$/.test(label))throw Error('Invalid label');
const out=resolve('render-backups/redriver2_behavior_20261110',label);await mkdir(out,{recursive:true});
let session;const report={label};
async function saveRecording(page,name){
 const info=await page.eval(`(async()=>{
  const stopped=new Promise(r=>demoRecorder.onstop=r);demoRecorder.stop();await stopped;
  const blob=new Blob(demoChunks,{type:demoRecorder.mimeType});
  window.demoVideoBytes=new Uint8Array(await blob.arrayBuffer());
  return {size:demoVideoBytes.length,type:blob.type};
 })()`,60000);
 const file=join(out,name);await writeFile(file,new Uint8Array());
 for(let offset=0;offset<info.size;offset+=262144){
  const chunk=await page.eval(`(()=>{const bytes=demoVideoBytes.subarray(${offset},${offset+262144});let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));return btoa(binary)})()`);
  await appendFile(file,Buffer.from(chunk,'base64'));
 }
 await page.eval('demoVideoBytes=null;demoChunks=[];0');return {...info,file:name};
}
try{
 session=await launchGame(out,{port:9264,spawnPoint:'-2850,710'});const {page}=session;
 await page.eval('window.demoPhysics=game.car.update;0');
 report.settings=await page.eval("import('app://game/tools/diagnostics/drivingPage.mjs').then(m=>m.install(game))");
 report.route=await page.eval("drivingAudit.routeLength=650;drivingAudit.plan({name:'corniche_redriver_demo',x:-2850,z:710,yaw:-1.5})");
 report.prepared=await page.eval(`drivingAudit.prepare(${JSON.stringify(report.route)})`,120000);
 await page.call('Runtime.evaluate',{expression:'game.audio.init();0',userGesture:true});
 await page.eval(`(()=>{
  const canvas=game.renderer.domElement,stream=canvas.captureStream(20),destination=game.audio.ctx.createMediaStreamDestination();
  game.audio.master.connect(destination);for(const t of destination.stream.getAudioTracks())stream.addTrack(t);
  const mimeType=MediaRecorder.isTypeSupported('video/webm;codecs=vp8,opus')?'video/webm;codecs=vp8,opus':'video/webm';
  window.demoRecorder=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:2400000});window.demoChunks=[];
  demoRecorder.ondataavailable=e=>{if(e.data.size)demoChunks.push(e.data)};demoRecorder.start(1000);
  window.demoAudit={frames:0,turnFrames:0,maxVisualDeviation:0,maxStep:0,maxHeadingStep:0,jumps:[],peopleEvading:0,parked:0,braking:0,steering:0,audioActiveFrames:0,maxAudioVoices:0};
  const previous=new WeakMap();window.demoSampling=true;
  let last=performance.now();const frame=now=>{
   if(!demoSampling)return;const dt=(now-last)/1000;last=now;demoAudit.frames++;
   const voices=game.audio.trafficVoice?.voices.filter(v=>v.car).length??0;
   demoAudit.audioActiveFrames+=Number(voices>0);demoAudit.maxAudioVoices=Math.max(demoAudit.maxAudioVoices,voices);
   for(const c of game.traffic.cars){
    demoAudit.turnFrames+=Number(!!c.turn);demoAudit.parked+=Number(!!c.parked);demoAudit.braking+=Number(!!c.braking);
    demoAudit.steering+=Number((c.frontPivots??[]).some(p=>Math.abs(p.rotation.y)>.05));
    demoAudit.maxVisualDeviation=Math.max(demoAudit.maxVisualDeviation,c.pos.distanceTo(c.visual.position));
    const old=previous.get(c);if(old){const d=c.pos.distanceTo(old.pos);demoAudit.maxStep=Math.max(demoAudit.maxStep,d);demoAudit.maxHeadingStep=Math.max(demoAudit.maxHeadingStep,Math.abs(Math.atan2(Math.sin(c.yaw-old.yaw),Math.cos(c.yaw-old.yaw))));if(d>Math.max(2,c.speed*dt*1.7+.4))demoAudit.jumps.push({d,dt,x:c.pos.x,z:c.pos.z})}
    previous.set(c,{pos:c.pos.clone(),yaw:c.yaw});
   }
   demoAudit.peopleEvading+=game.crowd.people.filter(h=>h.evadeT>0).length;
   requestAnimationFrame(frame);
  };requestAnimationFrame(frame);return true;
 })()`);
 const cruise=await page.eval("drivingAudit.sample('normal_physics',45000,{move:true})",90000);
 await writeFile(join(out,'cruise.json'),JSON.stringify(cruise));const {rows,...summary}=cruise;report.cruise=summary;
 console.log('CRUISE',JSON.stringify({distance:cruise.distance,valid:cruise.validDriving,worstMs:cruise.worstMs,fps:cruise.fps}));
 report.recording=await saveRecording(page,'demo.webm');
 await page.eval(`drivingAudit.prepare(${JSON.stringify(report.route)})`,120000);
 await page.eval('game.traffic.clearAround(game.car.position.x,game.car.position.z,70);demoRecorder.start(1000);0');
 report.braking=await page.eval(`(async()=>{
  const car=game.car,a=drivingAudit;let elapsed=0;const original=car.update;a.hold=false;
  const {KEYS}=await import('app://game/src/input.js');
  const {routeTarget,angleDifference}=await import('app://game/tools/diagnostics/drivingRoutes.mjs');
  car.repair();const start=car.position.clone(),samples=[];
  car.update=function(dt,input,driving,world){
   elapsed+=dt;
   const target=routeTarget(a.route,this.position.x,this.position.z,Math.max(8,Math.abs(this.speed)*.8));
   const error=angleDifference(Math.atan2(target.point[0]-this.position.x,target.point[1]-this.position.z),this.yaw);
   const ahead=elapsed<4||elapsed>=6.5&&elapsed<10?1:elapsed>=10&&elapsed<11.2?0:this.speed>1?-1:0;
   const handbrake=elapsed>=10&&elapsed<11.2;
   const steer=Math.max(-1,Math.min(1,error*1.05-this.yawRate*.7+(handbrake?.3:0)));
   const keys={axis:(_,positive)=>positive===KEYS.forward?ahead:positive===KEYS.left?steer:0,down:key=>key==='Space'&&handbrake};
   return demoPhysics.call(this,dt,keys,driving,world);
  };
  try{
   while(elapsed<13&&game.mode()==='car'){await new Promise(r=>setTimeout(r,100));samples.push({time:elapsed,speed:car.speed,yaw:car.yaw,tracks:game.effects.tracks.count})}
   return {distance:start.distanceTo(car.position),samples,tracks:game.effects.tracks.count,hp:car.hp};
  }finally{car.update=original;a.hold=true}
 })()`,30000);
 await session.screenshot('final.png');
 report.audit=await page.eval('demoSampling=false;demoAudit');
 report.audio=await page.eval('({state:game.audio.ctx.state,backend:game.audio.engineVoice.backend,voices:game.audio.trafficVoice.voices.length,assigned:game.audio.trafficVoice.voices.filter(v=>v.car).length,error:game.audio.engineVoice.error??null})');
 report.brakingRecording=await saveRecording(page,'braking.webm');
 report.runtimeErrors=page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Inspector.targetCrashed');
 console.log('AUDIT',JSON.stringify({audit:report.audit,audio:report.audio,tracks:report.braking.tracks,errors:report.runtimeErrors}));
}catch(error){report.error=String(error);process.exitCode=1;console.log('ERROR',String(error))}
finally{await writeFile(join(out,'report.json'),JSON.stringify(report,null,2));await session?.close()}
