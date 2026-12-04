import assert from 'node:assert/strict';
import { test } from 'node:test';
import { EngineSynth,engineControls,ENGINE_PARAMETERS } from '../src/engineSoundDSP.js';
import { EngineAudio } from '../src/engineAudio.js';
import { AudioSys } from '../src/audio.js';
const sr=48000;
function sound(state,seconds=1) {
  const synth=new EngineSynth(sr),out=new Float32Array(sr*seconds),right=new Float32Array(out.length),c=engineControls(state);
  for(let i=0;i<out.length;i+=128)synth.render(out.subarray(i,i+128),right.subarray(i,i+128),c);
  return {out,right};
}
const energy=a=>a.reduce((s,v)=>s+v*v,0)/a.length;
function power(a,f) {
  let re=0,im=0;
  for(let i=sr/2;i<a.length;i++) {const phase=i/sr*f*Math.PI*2;re+=a[i]*Math.cos(phase);im+=a[i]*Math.sin(phase);}
  return re*re+im*im;
}
function parameter(){
  const p={value:0};
  for(const method of ['setTargetAtTime','setValueAtTime','exponentialRampToValueAtTime','linearRampToValueAtTime'])
    p[method]=function(value){assert.ok(Number.isFinite(value));this.value=value;};
  return p;
}
function node(){return {gain:parameter(),frequency:parameter(),playbackRate:parameter(),connect(target){return target;},disconnect(){this.disconnected=true;},start(){},stop(){},setPeriodicWave(){}};}
function context(){return {sampleRate:sr,currentTime:0,state:'running',destination:node(),
  createGain:node,createOscillator:node,createBiquadFilter:node,createBufferSource:node,
  createPeriodicWave:()=>({}),createBuffer:(channels,length)=>({getChannelData:()=>new Float32Array(length)}),resume:async()=>{},
  createDynamicsCompressor:()=>({...node(),threshold:parameter(),knee:parameter(),ratio:parameter(),attack:parameter(),release:parameter()})};}

test('engine controls clamp invalid inputs and attenuate the exterior sound with distance',()=>{
  const a=engineControls({rpm:Infinity,load:NaN,speed:-20,distance:0}),b=engineControls({distance:30});
  assert.ok(ENGINE_PARAMETERS.every(name=>Number.isFinite(a[name])));
  assert.equal(a.speed,20);assert.ok(b.gain<a.gain*.1);
  assert.equal(engineControls({on:true,driving:true}).cabin,1);
});

test('DSP is silent while stationary/off and outputs finite unclipped stereo under load and slip',()=>{
  const silence=sound({on:false});assert.equal(energy(silence.out),0);
  const {out,right}=sound({on:true,rpm:6000,load:1,speed:60,slip:1,driving:true});
  assert.ok(energy(out)>.0001);
  assert.ok(out.every(v=>Number.isFinite(v)&&Math.abs(v)<.55));
  assert.ok(out.some((v,i)=>v!==right[i]));
});

test('firing harmonics follow the actual four-stroke V8 RPM, not half its firing frequency',()=>{
  const a=sound({on:true,rpm:900,load:.7},2).out,b=sound({on:true,rpm:3000,load:.7},2).out;
  assert.ok(power(a,60)>power(a,30)*2);
  assert.ok(power(b,200)>power(b,60)*5);
  assert.ok(energy(sound({on:true,rpm:3000,load:1}).out)>energy(sound({on:true,rpm:3000,load:0}).out));
});

test('actual worklet processor delegates stereo blocks to the same DSP with k-rate parameters',async()=>{
  const old={base:globalThis.AudioWorkletProcessor,rate:globalThis.sampleRate,register:globalThis.registerProcessor};
  let Processor;
  globalThis.AudioWorkletProcessor=class {};globalThis.sampleRate=sr;
  globalThis.registerProcessor=(name,p)=>{assert.equal(name,'city-drive-engine');Processor=p;};
  try {
    await import('../src/engineSoundWorklet.js?unit');
    assert.equal(Processor.parameterDescriptors.length,ENGINE_PARAMETERS.length);
    const instance=new Processor(),out=[new Float32Array(128),new Float32Array(128)];
    const c=engineControls({on:true,rpm:2200,load:.8,driving:true});
    const parameters=Object.fromEntries(ENGINE_PARAMETERS.map(name=>[name,new Float32Array([c[name]])]));
    assert.equal(instance.process([], [out],parameters),true);assert.ok(out[0].some(v=>v!==0));
  } finally {globalThis.AudioWorkletProcessor=old.base;globalThis.sampleRate=old.rate;globalThis.registerProcessor=old.register;}
});

test('missing or rejected worklets leave a playable native engine with correct RPM and load',async()=>{
  const ctx=context(),voice=new EngineAudio(ctx,ctx.destination,{});await voice.ready;
  voice.update({on:true,rpm:3000,load:.8,driving:true});
  assert.equal(voice.backend,'native');assert.equal(voice.osc.frequency.value,200);assert.ok(voice.gain.gain.value>0);
  const old=globalThis.AudioWorkletNode;globalThis.AudioWorkletNode=class {};
  try {
    const failed=new EngineAudio({...ctx,audioWorklet:{addModule:async()=>{throw new Error('module blocked');}}},ctx.destination,{});
    await failed.ready;failed.update({on:true,rpm:1200,load:.5});
    assert.equal(failed.backend,'native');assert.match(failed.error,/blocked/);assert.ok(failed.gain.gain.value>0);
  } finally {globalThis.AudioWorkletNode=old;}
});

test('a worklet failure restores native sound; the AudioSys integration initializes once and can mute',async()=>{
  const oldNode=globalThis.AudioWorkletNode,oldContext=globalThis.AudioContext;
  globalThis.AudioWorkletNode=class {
    constructor(){this.parameters=new Map(ENGINE_PARAMETERS.map(n=>[n,parameter()]));}
    connect(){} disconnect(){}
  };
  try {
    const ctx=context();ctx.audioWorklet={addModule:async()=>{}};
    const voice=new EngineAudio(ctx,ctx.destination,{});await voice.ready;
    voice.update({on:true,rpm:2400,load:.9,driving:true});assert.equal(voice.backend,'worklet');
    assert.equal(voice.node.parameters.get('rpm').value,2400);voice.node.onprocessorerror();
    assert.equal(voice.backend,'native');assert.ok(voice.gain.gain.value>0);
    let created=0;globalThis.AudioContext=class {constructor(){created++;return context();}};
    const audio=new AudioSys();audio.init();audio.init();assert.equal(created,1);
    assert.equal(audio.limiter.threshold.value,-4);assert.equal(audio.limiter.ratio.value,12);
    audio.engine(1800,.8,true,{driving:true,speed:10});
    assert.ok(audio.engineVoice.gain.gain.value>0);audio.toggleMute();assert.equal(audio.master.gain.value,0);
  } finally {globalThis.AudioWorkletNode=oldNode;globalThis.AudioContext=oldContext;}
});

test('short shots and footsteps release their source/filter/gain chain when the sound ends',()=>{
  const ctx=context(),nodes=[];
  for(const method of ['createBufferSource','createBiquadFilter','createGain'])ctx[method]=()=>{const n=node();nodes.push(n);return n;};
  const audio=new AudioSys();audio.ctx=ctx;audio.master=node();audio.noiseBuf={};
  audio.noise(.1,300,.05);assert.equal(nodes.length,3);
  nodes[0].onended();assert.ok(nodes.every(n=>n.disconnected));
});
