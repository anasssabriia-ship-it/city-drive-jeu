import {launchGame,pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
const out='comparaisons/vehicle_refine_20261110/'+(process.argv[2]??'en_jeu');
const s=await launchGame(out,{port:9266,spawnPoint:'-30.5,-90'});
const report={loadMs:s.loadMs};
const visualOnly=process.argv.includes('--visual');
async function exportVideo(name){
 const size=await s.page.eval(`window.refineBlob.size`);let chunks=[];
 for(let offset=0;offset<size;offset+=262144){const text=await s.page.eval(`(async()=>{const b=new Uint8Array(await refineBlob.slice(${offset},${offset+262144}).arrayBuffer());let s='';for(const v of b)s+=String.fromCharCode(v);return btoa(s);})()`);chunks.push(Buffer.from(text,'base64'));}
 await writeFile(out+'/'+name,Buffer.concat(chunks));
}
try{
 await s.page.call('Runtime.evaluate',{expression:'game.audio.init();0',userGesture:true});
 await s.page.eval(`(async()=>{
  const T=await import('three');window.refineT=T;const c=game.car;
  game.setTime(15);game.police.disabled=true;
  for(const id of ['hud','controls','hint','credits','speed']){const e=document.getElementById(id);if(e)e.style.visibility='hidden';}
  game.player.position.copy(c.position).addScaledVector(c.left,2.5).addScaledVector(c.forward,-.4);
  game.player.position.y=game.state.groundAt(game.player.position.x,game.player.position.z,c.position.y);game.player.onGround=true;
  window.refineStart=c.position.clone();window.refineYaw=c.yaw;
  window.refineChunks=[];const stream=game.renderer.domElement.captureStream(24),destination=game.audio.ctx.createMediaStreamDestination();game.audio.master.connect(destination);
  for(const track of destination.stream.getAudioTracks())stream.addTrack(track);
  window.refineRecorder=new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp8,opus',videoBitsPerSecond:3500000});
  refineRecorder.ondataavailable=e=>{if(e.data.size)refineChunks.push(e.data);};refineRecorder.start();
 })();0`,30000);
 if(!visualOnly){
 report.entryStarted=await s.page.eval('game.enterCar()');
 await pause(800);
 await s.screenshot('entree_approche.png');await pause(1800);await s.screenshot('entree_pose.png');await pause(3500);
 report.entered=await s.page.eval('game.mode()');
 await s.page.call('Input.dispatchKeyEvent',{type:'keyDown',key:'e',code:'KeyE',windowsVirtualKeyCode:69});await pause(80);
 await s.page.call('Input.dispatchKeyEvent',{type:'keyUp',key:'e',code:'KeyE',windowsVirtualKeyCode:69});
 await pause(1500);await s.screenshot('sortie_pose.png');await pause(2800);
 report.exited=await s.page.eval('({mode:game.mode(),reserved:!!game.car.entryReserved,visible:game.player.group.visible})');
 await s.page.eval(`new Promise(resolve=>{refineRecorder.onstop=()=>{window.refineBlob=new Blob(refineChunks,{type:'video/webm'});resolve(0);};refineRecorder.stop();})`);await exportVideo('entree_sortie.webm');
 }else await s.page.eval('refineRecorder.stop();0');
 await s.page.eval(`(async()=>{
  const T=refineT,{Car}=await import('./src/car.js'),c=game.car;
  window.refineTaxis=[];
  for(const [id,offset]of [[3,5],[4,10]]){
   const model=game.traffic.families.flat().find(m=>m.soundProfile.id===id);if(!model)throw Error('Missing taxi '+id);
   const car=new Car(game.scene,game.traffic.physicsModel(model));car.position.copy(c.position).addScaledVector(c.forward,offset*1.4);
   car.position.y=game.state.groundAt(car.position.x,car.position.z,c.position.y);car.yaw=c.yaw;car.group.rotation.y=c.yaw;game.vehicles.push(car);refineTaxis.push(car);
   // Static appearance check: traffic may already overlap the test placement.
   // Suppress dents only on these two temporary showcase cars.
   car.dent=()=>{};car.crash=()=>0;
  }
  game.off={...(game.off??{}),traffic:true};
  window.refinePeople=[];
  for(let i=0;i<8;i++){
   const p=c.position.clone().addScaledVector(c.left,3+(i%4)*.9).addScaledVector(c.forward,4+Math.floor(i/4)*1.1);
   p.y=game.state.groundAt(p.x,p.z,c.position.y);const person=game.crowd.spawn(p,'civilian',c.yaw);if(!person)continue;
   person.appearance=i;person.robe=false;person.scarf=false;person.wait=999;refinePeople.push(person);
  }
  game.freeCamera={center:c.position.clone().addScaledVector(c.left,6).addScaledVector(c.forward,1).add(new T.Vector3(0,.9,0)).toArray(),eye:c.position.clone().addScaledVector(c.left,14).addScaledVector(c.forward,14).add(new T.Vector3(0,6,0)).toArray()};
 })();0`);
 await pause(1800);await s.screenshot('taxis_et_pietons.png');
 for(const [i,name]of [[0,'taxi_rouge'],[1,'taxi_blanc']]){
  await s.page.eval(`(()=>{const c=refineTaxis[${i}],T=refineT;game.freeCamera={center:c.position.clone().add(new T.Vector3(0,.8,0)).toArray(),eye:c.position.clone().addScaledVector(c.left,4.5).addScaledVector(c.forward,5).add(new T.Vector3(0,2.1,0)).toArray()};})()`);
  await pause(1000);await s.screenshot(name+'.png');
 }
 await s.page.eval(`(()=>{const c=game.car,T=refineT;game.freeCamera={center:c.position.clone().addScaledVector(c.left,4.5).addScaledVector(c.forward,4.5).add(new T.Vector3(0,1,0)).toArray(),eye:c.position.clone().addScaledVector(c.left,4.5).addScaledVector(c.forward,9).add(new T.Vector3(0,1.7,0)).toArray()};})()`);
 await pause(1200);await s.screenshot('pietons_textures.png');
 report.audio=await s.page.eval(`(async()=>{await game.audio.engineVoice.recordedVoice.bank.ready;return {backend:game.audio.engineVoice.backend,error:game.audio.engineVoice.error,bankError:game.audio.engineVoice.recordedVoice.bank.error,sounds:Object.keys(game.audio.engineVoice.recordedVoice.bank.sounds),pedestrianMaterials:Object.entries(game.crowd.meshes).filter(([k,m])=>m.material.userData.viceCity).map(([k])=>k)};})()`);
 if(!visualOnly){
 // Real-time engine showcase through the same player worklet/native mixer.
 await s.page.eval(`(()=>{window.refineAudioChunks=[];const dest=game.audio.ctx.createMediaStreamDestination();game.audio.master.connect(dest);window.refineAudioRecorder=new MediaRecorder(dest.stream,{mimeType:'audio/webm;codecs=opus'});refineAudioRecorder.ondataavailable=e=>{if(e.data.size)refineAudioChunks.push(e.data);};window.refineEngineUpdate=game.audio.engineVoice.update.bind(game.audio.engineVoice);game.audio.engineVoice.update=state=>refineEngineUpdate({...state,on:true,driving:true,profile:window.refineProfile??0,rpm:800+(Math.sin(performance.now()/850)*.5+.5)*4400,load:.7,speed:0,slip:0});refineAudioRecorder.start();})()`);
 for(const id of [5,1,2,8,7,3,4,6,0]){await s.page.eval(`window.refineProfile=${id};0`);await pause(2800);}
 await s.page.eval(`new Promise(resolve=>{game.audio.engineVoice.update=refineEngineUpdate;refineAudioRecorder.onstop=()=>{window.refineBlob=new Blob(refineAudioChunks,{type:'audio/webm'});resolve(0);};refineAudioRecorder.stop();})`);await exportVideo('sons_voitures.webm');
 }
 report.performance=await s.page.eval(`new Promise(resolve=>{const frames=[];let last=performance.now(),start=last;function step(now){frames.push(now-last);last=now;if(now-start<5000)requestAnimationFrame(step);else resolve({fps:1000*frames.length/(now-start),worst:Math.max(...frames),over100:frames.filter(v=>v>100).length});}requestAnimationFrame(step);})`);
 report.errors=s.page.events.filter(e=>e.method==='Runtime.exceptionThrown'||e.method==='Runtime.consoleAPICalled'&&e.params.type==='error').map(e=>JSON.stringify(e.params).slice(0,1600));
 await writeFile(out+'/report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
 if(report.errors.length||!visualOnly&&(report.entered!=='car'||report.exited.mode!=='foot')||report.audio.sounds.length!==5)throw Error('Vehicle refinement validation failed');
}finally{await s.close();}
