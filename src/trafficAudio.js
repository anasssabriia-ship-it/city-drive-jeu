import {engineProfile} from './engineProfiles.js';
import {RecordedEngine} from './recordedEngine.js';
// Fixed voice pool: REDRIVER2's nearby-car sound selection, adapted to the
// game's original synthesized audio. No original game recordings required.
export function trafficSound(car,listener) {
 const p=car.pos??car.position,dx=p.x-listener.position.x,dz=p.z-listener.position.z,d=Math.hypot(dx,dz);
 const v=Math.abs(car.speed??0),gear=Math.min(5,1+Math.floor(v/8.5));
 const radial=d>0?((Math.sin(car.yaw)*v-(listener.velocity?.x??0))*dx+(Math.cos(car.yaw)*v-(listener.velocity?.y??0))*dz)/d:0;
 const doppler=Math.max(.85,Math.min(1.15,343/(343+radial)));
 const profile=engineProfile(car.soundProfile??car.model?.soundProfile);
 const rpm=profile.electric?v*190:profile.idle+Math.min(profile.redline-profile.idle,v/(gear*.7+.6)*115);
 return {gain:d<80?(listener.driving?.65:1)*.038/(1+(d/12)**2):0,
  pitch:profile.electric?(120+v*29)*doppler:rpm/60*(profile.cylinders/2)*doppler,
  profile:profile.id,rpm,doppler,
  pan:Math.max(-1,Math.min(1,(-dx*Math.cos(listener.yaw)+dz*Math.sin(listener.yaw))/Math.max(3,d))),
  load:Math.max(.12,Math.min(1,.3+(car.acceleration??0)*.25)),rolling:Math.min(1,v/20),horn:(car.waiting??0)>6};
}
export class TrafficAudio {
 constructor(ctx,destination,noise,count=6){
  this.ctx=ctx;this.time=0;this.voices=Array.from({length:count},()=>{
   const engine=ctx.createOscillator(),sub=ctx.createOscillator(),filter=ctx.createBiquadFilter(),gain=ctx.createGain();
   engine.type='sawtooth';sub.type='triangle';filter.type='lowpass';gain.gain.value=0;
   const pan=ctx.createStereoPanner?.();engine.connect(filter);sub.connect(filter);filter.connect(gain);
   if(pan)gain.connect(pan).connect(destination);else gain.connect(destination);
   const road=ctx.createBufferSource(),roadFilter=ctx.createBiquadFilter(),roadGain=ctx.createGain();
   road.buffer=noise;road.loop=true;roadFilter.type='bandpass';roadFilter.frequency.value=650;roadGain.gain.value=0;
   road.connect(roadFilter).connect(roadGain).connect(pan??destination);
   const horn=ctx.createOscillator(),hornGain=ctx.createGain();horn.type='triangle';horn.frequency.value=390;hornGain.gain.value=0;
   horn.connect(hornGain).connect(pan??destination);
   engine.start();sub.start();road.start();horn.start();
   const recorded=new RecordedEngine(ctx,pan??destination);
   return {engine,sub,filter,gain,pan,road,roadGain,hornGain,recorded,car:null};
  });
 }
 update(cars,listener,dt){
  this.time+=dt;
  const selected=cars.filter(c=>!c.parked&&!c.wrecked&&(c.pos??c.position).distanceToSquared(listener.position)<80*80)
   .sort((a,b)=>(a.pos??a.position).distanceToSquared(listener.position)-(b.pos??b.position).distanceToSquared(listener.position)).slice(0,this.voices.length);
  for(const voice of this.voices)if(!selected.includes(voice.car))voice.car=null;
  for(const car of selected)if(!this.voices.some(v=>v.car===car)){const voice=this.voices.find(v=>!v.car);if(voice)voice.car=car}
  const t=this.ctx.currentTime;
  this.voices.forEach((voice,i)=>{
   const p=voice.car?trafficSound(voice.car,listener):{gain:0,rolling:0,horn:false};
   const recorded=voice.recorded.update({profile:p.profile,rpm:p.rpm??800,load:p.load??0,on:!!voice.car,cabin:0,shift:0},{gain:p.gain*7,doppler:p.doppler??1});
   const profile=engineProfile(p.profile);
   voice.gain.gain.setTargetAtTime(p.gain*(.65+(p.load??0)*.35)*(recorded?0:1)*profile.volume*(profile.electric?Math.min(1,p.rolling*5):1),t,.12);
   voice.roadGain.gain.setTargetAtTime(p.gain*p.rolling*.45,t,.12);
   voice.hornGain.gain.setTargetAtTime(p.horn&&(this.time+i*1.7)%9<.22?p.gain*.8:0,t,.02);
   if(voice.car){
    voice.engine.frequency.setTargetAtTime(p.pitch,t,.09);voice.sub.frequency.setTargetAtTime(p.pitch*.5,t,.09);
    voice.filter.frequency.setTargetAtTime(profile.cutoff*.5+p.load*700,t,.1);
    voice.pan?.pan.setTargetAtTime(p.pan,t,.1);
   }
  });
 }
}
