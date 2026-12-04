import assert from 'node:assert/strict';
import { readFile,writeFile,mkdir } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadCarModel } from '../src/carGltf.js';
import { loadCharacterModel } from '../src/characterModel.js';
import { Player } from '../src/player.js';
import { KEYS } from '../src/input.js';
import { EngineSynth,engineControls } from '../src/engineSoundDSP.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';
import { Car,blinkersStub,controls,flatWorld } from '../tests/helpers/driving-fixture.mjs';
const out=process.argv[2]??'render-backups/gameplay_20261029';
const beforeFile=process.argv[3]??'render-backups/gameplay_20261029/src/car.js';
await mkdir(out,{recursive:true});
const {Car:Before}=await cpuModule(beforeFile,{imports:{'./blinkers.js':blinkersStub}});
const oldLoad=GLTFLoader.prototype.loadAsync;
GLTFLoader.prototype.loadAsync=async function(file) {
  // Real GLB geometry/skeleton/animations. Texture decoding is outside this
  // CPU physics/pose validation; it would require the browser image APIs.
  this.register(()=>({name:'cpu-validation-textures',loadTexture:()=>Promise.resolve(new THREE.Texture())}));
  const bytes=await readFile(file);
  return this.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
};
const report={scope:'CPU simulations on actual BMW GLB geometry and actual Cyberpunk GLB rig. Images not decoded, indicators stubbed. Not a full-game/GPU/FPS test.',driving:[],poses:[]};
try {
  const base=await loadCarModel('assets/cars/bmw_m8.glb',null,{length:5.08});
  assert.equal(base.spinners.length,4);
  report.car={wheelBase:base.wheelBase,wheelRadius:base.wheelRadius,halfWidth:base.halfWidth,halfLength:base.halfLength};
  function make(Type=Car) {
    const wheels=base.wheels.clone(true),body=base.body.clone(true);
    return new Type(new THREE.Scene(),{...base,body,wheels,spinners:wheels.children.map(p=>p.children[0]),
      frontPivots:wheels.children.filter(p=>p.position.z>0),lights:{brake:[],reverse:[]}});
  }
  for(const [version,Type] of [['before',Before],['after',Car]])for(const fps of [30,60,120]) {
    const car=make(Type);let zeroTo100=null;
    for(let i=0;i<12*fps;i++) {
      car.update(1/fps,controls(1),true,flatWorld);
      if(zeroTo100===null&&car.speed>=100/3.6)zeroTo100=(i+1)/fps;
      assert.ok([...car.vel.toArray(),...car.position.toArray(),car.rpm].every(Number.isFinite));
    }
    report.driving.push({version,fps,after12s:{kmh:car.speed*3.6,distance:car.position.z,rpm:car.rpm,gear:car.gear},zeroTo100});
  }
  report.braking=[];
  for(const wet of [false,true]) {
    const car=make();for(let i=0;i<120;i++)car.update(1/120,controls(),true,flatWorld);
    car.speed=100/3.6;car.gripScale=wet?.72:1;const start=car.position.z;let time=0;
    while(car.speed>1&&time<12){car.update(1/120,controls(-1),true,flatWorld);time+=1/120;}
    assert.ok(time<12);report.braking.push({wet,time,distance:car.position.z-start,toKmh:car.speed*3.6});
  }
  const model=await loadCharacterModel('assets/characters/cyberpunk.glb',{height:1.78,armsDown:8});
  const player=new Player(new THREE.Scene(),model),bones=[];
  const parkedForPlayer=make();parkedForPlayer.position.set(1000,0,1000);
  player.group.traverse(o=>{if(o.isBone)bones.push(o);});
  assert.ok(bones.length>10);report.characterBones=bones.length;
  for(const state of ['idle','walk','run','aim']) {
    let footMin=Infinity,footMax=-Infinity,maxGripDistance=0;
    for(let frame=0;frame<120;frame++) {
      player.aiming=state==='aim';player.armed=state==='aim'||state==='reload';player.reloading=state==='reload';
      player.update(1/60,{axis:(_,positive)=>positive===KEYS.forward&&['walk','run','aim'].includes(state)?1:0,
        down:()=>state==='run',justPressed:()=>false},0,flatWorld,parkedForPlayer);
      player.group.updateMatrixWorld(true);
      if(state!=='enter'&&model.rig.weaponHand) {
        const distance=model.rig.weaponHand.getWorldPosition(new THREE.Vector3()).distanceTo(player.gun.getWorldPosition(new THREE.Vector3()));
        maxGripDistance=Math.max(maxGripDistance,distance);assert.ok(distance<.15,'Weapon detached from hand');
      }
      for(const bone of bones) {
        assert.ok(bone.matrixWorld.elements.every(Number.isFinite),state+':'+bone.name);
        if(/Foot|Toe/i.test(bone.name)) {
          const y=bone.getWorldPosition(new THREE.Vector3()).y-player.position.y;
          footMin=Math.min(footMin,y);footMax=Math.max(footMax,y);
        }
      }
    }
    report.poses.push({state,footBoneMin:footMin,footBoneMax:footMax,maxGripDistance});
  }
  // Twenty seconds driven by the actual physics telemetry: idle, accelerate,
  // gear shifts, lift-off, braking, then listen beside the still-running car.
  const rate=48000,seconds=20,left=new Float32Array(rate*seconds),right=new Float32Array(left.length);
  const synth=new EngineSynth(rate),car=make(),telemetry=[];
  const start=performance.now();
  for(let frame=0;frame<seconds*60;frame++) {
    const time=frame/60,ahead=time<2?0:time<11?1:time<13?0:time<17?-1:0,driving=time<17;
    car.update(1/60,controls(ahead),driving,flatWorld);
    const state={rpm:car.rpm,load:car.throttle,on:true,speed:Math.abs(car.speed),
      slip:Math.min(1,Math.max(...car.wheels.map(w=>Math.abs(w.slipRatio)*.45))),
      driving,distance:driving?0:3+(time-17)*2,shift:car.shiftTimer>0};
    if(frame%6===0)telemetry.push({time,...state,gear:car.gear});
    const c=engineControls(state),offset=frame*800;
    for(let i=0;i<800;i+=128)synth.render(left.subarray(offset+i,offset+Math.min(i+128,800)),right.subarray(offset+i,offset+Math.min(i+128,800)),c);
  }
  const cpuMs=performance.now()-start;
  let peak=0,power=0;const wav=Buffer.alloc(44+left.length*4);
  wav.write('RIFF',0);wav.writeUInt32LE(wav.length-8,4);wav.write('WAVEfmt ',8);wav.writeUInt32LE(16,16);
  wav.writeUInt16LE(1,20);wav.writeUInt16LE(2,22);wav.writeUInt32LE(rate,24);wav.writeUInt32LE(rate*4,28);
  wav.writeUInt16LE(4,32);wav.writeUInt16LE(16,34);wav.write('data',36);wav.writeUInt32LE(left.length*4,40);
  for(let i=0;i<left.length;i++)for(const [channel,data] of [[0,left],[1,right]]) {
    const value=data[i];assert.ok(Number.isFinite(value)&&Math.abs(value)<1);
    peak=Math.max(peak,Math.abs(value));power+=value*value;
    wav.writeInt16LE(Math.round(value*32767),44+(i*2+channel)*2);
  }
  report.audio={seconds,sampleRate:rate,channels:2,peak,rms:Math.sqrt(power/(left.length*2)),
    simulationAndDSPMs:cpuMs,scope:'Original synthesized V8, not an authentic engine recording. Includes actual physical RPM/load/gear telemetry.'};
  await writeFile(out+'/moteur_v8_demo.wav',wav);
  await writeFile(out+'/engine-telemetry.json',JSON.stringify(telemetry,null,2)+'\n');
  await writeFile(out+'/validation.json',JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify(report,null,2));
} finally {GLTFLoader.prototype.loadAsync=oldLoad;}
