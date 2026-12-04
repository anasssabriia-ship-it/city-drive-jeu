import {engineProfile} from './engineProfiles.js';
const banks=new WeakMap();
export function engineRecordingBank(context){
 if(banks.has(context))return banks.get(context);
 const bank={sounds:{},error:null,ready:null};banks.set(context,bank);
 // Native fallback/test contexts may not decode files; synthesized audio
 // remains available throughout asynchronous loading and on decode failures.
 bank.ready=typeof context.decodeAudioData!=='function'?Promise.resolve(bank):
  fetch(new URL('../assets/audio/engines/recordings.json',import.meta.url)).then(r=>{if(!r.ok)throw Error('Engine recording manifest '+r.status);return r.json();})
   .then(async manifest=>{
    await Promise.all(Object.entries(manifest).map(async([key,recording])=>{
     try{
      const layers=await Promise.all(recording.layers.map(async layer=>{
       const r=await fetch(new URL('../'+layer.url,import.meta.url));if(!r.ok)throw Error('Engine recording '+r.status);
       return {...layer,buffer:await context.decodeAudioData(await r.arrayBuffer())};
      }));bank.sounds[key]=layers;
     }catch(error){bank.error=String(error);}
    }));return bank;
   }).catch(error=>{bank.error=String(error);return bank;});
 return bank;
}

export function recordingMix(rpm,load,layers){
 const weights=layers.map(layer=>Math.exp(-(Math.log(Math.max(100,rpm)/layer.rpm)**2)/0.40));
 // A loaded bank gains presence under acceleration without idle revs simply
 // becoming louder versions of the high-speed loop.
 weights[0]*=1-load*.35;
 const total=Math.sqrt(weights.reduce((s,v)=>s+v*v,0))||1;
 return weights.map((v,i)=>({gain:v/total,rate:Math.max(.35,Math.min(3,rpm/layers[i].rpm))}));
}

export class RecordedEngine {
 constructor(ctx,destination,bank=engineRecordingBank(ctx)){
  this.ctx=ctx;this.bank=bank;this.layers=[];this.key=null;this.retiring=0;
  this.filter=ctx.createBiquadFilter();this.filter.type='lowpass';
  this.gain=ctx.createGain();this.gain.gain.value=0;this.filter.connect(this.gain).connect(destination);
 }
 clear(){
  const t=this.ctx.currentTime;
  for(const layer of this.layers){layer.gain.gain.setTargetAtTime(0,t,.025);this.retiring++;
   layer.source.onended=()=>{layer.source.disconnect();layer.gain.disconnect();this.retiring--;};layer.source.stop(t+.15);}
  this.layers=[];this.key=null;
 }
 update(controls,{gain=controls.gain??1,doppler=1}={}){
  const p=engineProfile(controls.profile),layers=this.bank.sounds[p.sample],t=this.ctx.currentTime;
  if(!layers){if(this.layers.length)this.clear();this.gain.gain.setTargetAtTime(0,t,.04);return false;}
  if(this.key!==p.sample){
   this.clear();this.key=p.sample;
   this.layers=layers.map(layer=>{
    const source=this.ctx.createBufferSource(),g=this.ctx.createGain();source.buffer=layer.buffer;source.loop=true;g.gain.value=0;
    source.connect(g).connect(this.filter);source.start(0,Math.random()*layer.buffer.duration);
    return {...layer,source,gain:g};
   });
  }
  const mix=recordingMix(controls.rpm,controls.load,this.layers);
  this.layers.forEach((layer,i)=>{layer.source.playbackRate.setTargetAtTime(mix[i].rate*doppler,t,.08);layer.gain.gain.setTargetAtTime(mix[i].gain,t,.09);});
  this.filter.frequency.setTargetAtTime((controls.cabin?1900:4000)+controls.load*1100,t,.08);
  this.gain.gain.setTargetAtTime((controls.on?1:0)*gain*p.volume*(.12+controls.load*.25)*(1-controls.shift*.35),t,.06);
  return true;
 }
}
