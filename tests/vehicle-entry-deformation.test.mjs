import {test} from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';
import {realCar} from '../tools/vehicle_entry/model.mjs';
import {createSkinProbe,percentiles} from '../tools/vehicle_entry/skin_probe.mjs';
import {buildEmbeddedCharacter} from '../src/embeddedCharacter.js';
import {Player} from '../src/player.js';
import {VehicleEntry} from '../src/vehicleEntry.js';
import {planVehicleEntry,carPoint} from '../src/vehicleEntryPath.js';
const flat={groundHeight:()=>0,pushSphere:()=>false};

for(const [fps,yaw,options,name]of [[60,0,{},'BMW'],[30,1.1,{},'BMW'],[60,-.8,{path:new URL('../assets/traffic/aventador.glb',import.meta.url),length:4.78},'Aventador']])test(`actual skinned body stays intact throughout ${name} entry at ${fps}fps, yaw ${yaw}`,async(t)=>{
 const {gltf:g}=await loadCharacter(process.env.MOROCCO_GLB??new URL('../assets/characters/morocco/morocco.glb',import.meta.url));
 const character=buildEmbeddedCharacter(g),player=new Player(new T.Scene(),character),{car}=await realCar(options);
 car.yaw=yaw;car.group.rotation.y=yaw;car.position.set(3,0,-2);player.position.copy(carPoint(car,new T.Vector3(2.7,0,-.65)));
 for(let i=0;i<60;i++)player.rig.apply(1/60,1,{speed:0,onGround:true});player.group.updateWorldMatrix(true,true);
 let mesh;g.scene.traverse(o=>{if(o.isSkinnedMesh)mesh=o});const probe=createSkinProbe(mesh);
 const lengths=g.scene.children.length,previous=new Map(),byRegion={},stages=new Set();let completed=false,samples=0,maxAngularStep=0,worstTurn=null;
 const entry=new VehicleEntry({player,world:flat,onComplete:()=>completed=true});assert.ok(entry.start(car,planVehicleEntry(player,car,flat)));
 for(let i=0;i<fps*8&&entry.active;i++){
  entry.update(1/fps);player.group.updateWorldMatrix(true,true);const a=entry.active;if(!a||a.stage==='approach')continue;
  stages.add(a.stage);samples++;
  const sample=probe();assert.equal(sample.spikes.length,0,`skin spike during ${a.stage} at ${a.time}: ${JSON.stringify(sample.spikes[0])}`);
  for(const [region,ratios]of Object.entries(sample.regions)){const values=byRegion[region]??=[];for(const r of ratios)values.push(r);}
  g.scene.traverse(b=>{if(!b.isBone)return;const last=previous.get(b.name);if(last&&last.angleTo(b.quaternion)>maxAngularStep){maxAngularStep=last.angleTo(b.quaternion);worstTurn={bone:b.name,time:a.time,stage:a.stage,frame:i};}previous.set(b.name,b.quaternion.clone());});
  if(a.stage==='close'&&a.time<.50){assert.ok(a.leftHandTarget.distanceTo(a.door.pullWorld())<1e-5,'use the interior armrest to pull the door');}
 }
 assert.ok(completed&&samples>fps*1.7);assert.deepEqual([...stages],['open','enter','close']);
 const regions=Object.fromEntries(Object.entries(byRegion).map(([name,v])=>[name,percentiles(v)]));
 t.diagnostic(JSON.stringify({samples,maxAngularStep,worstTurn,regions}));
 assert.ok(regions.shoulders.p99<2.1,`jersey stretched at shoulders: ${regions.shoulders.p99}`);
 assert.ok(regions.arms.p99<1.6,`arm skin twisted: ${regions.arms.p99}`);
 assert.ok(regions.pelvis.p99<1.9,`jeans stretched at hips: ${regions.pelvis.p99}`);
 assert.ok(maxAngularStep*fps<20,`abrupt joint rotation: ${maxAngularStep} radians at ${fps}fps ${JSON.stringify(worstTurn)}`);
 assert.equal(g.scene.children.length,lengths);assert.equal(car.entryReserved,undefined);assert.ok(player.group.visible);
 player.rig.apply(1/fps,1,{speed:0,onGround:true});player.group.updateWorldMatrix(true,true);assert.ok(g.scene.getObjectByName('Hips').getWorldPosition(new T.Vector3()).y>.8);

});

test('skin refinement keeps all appearance and motion data byte-identical',async()=>{
 const before=await loadCharacter(new URL('../tools/vehicle_entry/deformation_fix/before.glb',import.meta.url)),after=await loadCharacter(process.env.MOROCCO_GLB??new URL('../assets/characters/morocco/morocco.glb',import.meta.url));
 assert.equal(after.data.length,before.data.length);assert.deepEqual(after.json,before.json);
 const allowed=new Set();for(const mesh of after.json.meshes)for(const p of mesh.primitives)for(const semantic of ['JOINTS_0','WEIGHTS_0']){
  const a=after.json.accessors[p.attributes[semantic]],v=after.json.bufferViews[a.bufferView];for(let i=v.byteOffset??0;i<(v.byteOffset??0)+v.byteLength;i++)allowed.add(i);
 }
 let edits=0;for(let i=0;i<after.binary.length;i++)if(after.binary[i]!==before.binary[i]){assert.ok(allowed.has(i),`unexpected geometry/texture/animation change at ${i}`);edits++;}assert.ok(edits>0);
});
