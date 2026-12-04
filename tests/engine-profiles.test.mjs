import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {engineProfile,ENGINE_PROFILES,soundProfileForUrl,soundRpm} from '../src/engineProfiles.js';
import {EngineSynth,engineControls} from '../src/engineSoundDSP.js';
import {recordingMix,RecordedEngine} from '../src/recordedEngine.js';
import {trafficSound} from '../src/trafficAudio.js';
import * as T from 'three';
import {cpuModule} from './helpers/cpu-modules.mjs';
const {Traffic}=await cpuModule('src/traffic.js',{imports:{'./carGltf.js':'export const loadCarModel=()=>{};','./props.js':'export const trafficLightState=()=>"green";'}});

test('all active model URLs select the intended sound and survive theft into a physics car',()=>{
 for(const [url,id]of [['car_lite',0],['bmw_m8',1],['aventador',2],['petit_taxi',3],['grand_taxi',4],['mercedes_s600',5],['tesla_model_s',6],['ferrari_ff',7],['lamborghini_gallardo',8]]){
  const profile=soundProfileForUrl('assets/cars/'+url+'_lite.glb');assert.equal(profile.id,id);
  assert.equal(soundRpm(profile,800),profile.idle);assert.equal(soundRpm(profile,6200),profile.redline);
  const traffic=new Traffic(new T.Scene(),{},null),model={soundProfile:profile,bodyMeshes:[],wheelMeshes:[],farMeshes:[],halfWidth:1,halfLength:2,wheelBase:2.7,wheelRadius:.3};
  const physical=traffic.physicsModel(model);assert.equal(physical.soundProfile,profile);
  // Constructor propagation can also be checked without changing any real asset.
  const complete={...physical,frontPivots:[],spinners:[]};
  assert.equal(complete.soundProfile,profile);
 }
});

test('per-model synthesis is finite and distinct; the electric car is quiet at rest',()=>{
 const outputs=[];
 for(const profile of ENGINE_PROFILES){
  const synth=new EngineSynth(24000),output=new Float32Array(24000),controls=engineControls({profile,on:true,rpm:3000,load:.8,speed:10,driving:true});
  for(let i=0;i<output.length;i+=128)synth.render(output.subarray(i,i+128),null,controls);
  assert.ok(output.every(Number.isFinite));assert.ok(Math.max(...output)<.55);outputs.push(output);
 }
 for(let i=1;i<outputs.length;i++)assert.ok(outputs[i].some((v,j)=>Math.abs(v-outputs[0][j])>.001));
 const synth=new EngineSynth(24000),out=new Float32Array(24000);
 synth.render(out,null,engineControls({profile:6,on:true,rpm:800,speed:0}));
 assert.ok(Math.max(...out.map(Math.abs))<.003);
 const p=trafficSound({model:{soundProfile:ENGINE_PROFILES[6]},pos:new T.Vector3(),yaw:0,speed:0},{position:new T.Vector3(0,0,5),yaw:0});
 assert.equal(p.profile,6);
});

test('recorded layer gains have continuous equal-power weights through the RPM range',()=>{
 const layers=[{rpm:1000},{rpm:3000},{rpm:5000}];let previous=null;
 for(let rpm=650;rpm<8500;rpm+=10){
  const mix=recordingMix(rpm,.7,layers);assert.ok(Math.abs(mix.reduce((s,v)=>s+v.gain**2,0)-1)<1e-8);
  for(const p of mix)assert.ok(p.rate>=.35&&p.rate<=3);
  if(previous)assert.ok(mix.every((v,i)=>Math.abs(v.gain-previous[i].gain)<.025));previous=mix;
 }
});

test('engine recordings have a small bounded budget and valid mono WAV headers',async()=>{
 const manifest=JSON.parse(await readFile(new URL('../assets/audio/engines/recordings.json',import.meta.url)));
 assert.equal(Object.keys(manifest).length,3);let bytes=0; // diesel, essence, sport (2026-11-11, LaSonotheque.org)
 for(const entry of Object.values(manifest))for(const layer of entry.layers){
  const file=await readFile(new URL('../'+layer.url,import.meta.url));bytes+=file.length;
  assert.equal(file.subarray(0,4).toString(),'RIFF');assert.equal(file.readUInt16LE(22),1);assert.equal(file.readUInt32LE(24),44100);
  const samples=new Int16Array(file.buffer.slice(file.byteOffset+44,file.byteOffset+file.length));assert.ok(samples.length>30000); // loops of 0.9-6 s (0.4-0.8 s before)
  assert.ok(Math.abs(samples[0]-samples.at(-1))<1500,'loop boundary must not click');
 }
 assert.ok(bytes<2600000);
});

test('recorded voices reuse layers on every frame and release sources on model changes',()=>{
 let created=0,stopped=0;
 const parameter=()=>({value:0,setTargetAtTime(value){assert.ok(Number.isFinite(value));this.value=value;}});
 const node=()=>({gain:parameter(),frequency:parameter(),playbackRate:parameter(),connect(target){return target;},disconnect(){},start(){},stop(){stopped++;this.onended?.();}});
 const ctx={currentTime:0,createBiquadFilter:node,createGain:node,createBufferSource:()=>{created++;return node();}};
 const layers=[1000,3000,5000].map(rpm=>({rpm,buffer:{duration:.7}})),bank={sounds:{sport:layers,diesel:layers}};
 const voice=new RecordedEngine(ctx,node(),bank);
 for(let i=0;i<120;i++)assert.ok(voice.update({profile:1,rpm:3000,load:.8,on:1,gain:1,cabin:1,shift:0}));
 assert.equal(created,3);assert.equal(stopped,0);
 voice.update({profile:3,rpm:4000,load:1,on:1,gain:1,cabin:0,shift:0});assert.equal(created,6);assert.equal(stopped,3);
 voice.update({profile:6,rpm:1000,load:0,on:1,gain:1,cabin:0,shift:0});assert.equal(stopped,6);assert.equal(voice.layers.length,0);
});
