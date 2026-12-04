// Bake the two supplied animations into the existing lightweight mesh.
// Original geometry, texture bytes and the other clips remain in the GLB.
import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { retargetClips, findRigBones } from '../../src/retarget.js';

const work = new URL('./refinement/', import.meta.url);
globalThis.ProgressEvent ??= class ProgressEvent {};
function unpack(data) {
  const n = data.readUInt32LE(12), start = 28 + n;
  return { json: JSON.parse(data.subarray(20, 20+n)), bin: data.subarray(start, start + data.readUInt32LE(20+n)) };
}
async function load(path) {
  const doc = unpack(await readFile(path)), json = structuredClone(doc.json);
  json.buffers[0].uri = `data:application/octet-stream;base64,${doc.bin.toString('base64')}`;
  json.materials = (json.materials ?? []).map(() => ({ pbrMetallicRoughness: { metallicFactor: 0 } }));
  delete json.textures; delete json.images;
  return { ...doc, gltf: await new GLTFLoader().parseAsync(JSON.stringify(json), '') };
}
const base = await load(new URL('before.glb', work));
const target = base.gltf.scene;
target.updateMatrixWorld(true);
const chunks = [base.bin]; let offset = base.bin.length;
const { json } = base;
function accessor(values, type) {
  const pad = (4-offset%4)%4;
  if (pad) { chunks.push(Buffer.alloc(pad)); offset += pad; }
  const data = Buffer.from(new Float32Array(values).buffer);
  const view = json.bufferViews.push({ buffer: 0, byteOffset: offset, byteLength: data.length })-1;
  chunks.push(data); offset += data.length;
  const size = { SCALAR:1,VEC3:3,VEC4:4 }[type];
  const a = { bufferView: view, componentType: 5126, count:values.length/size, type };
  if (type === 'SCALAR') { a.min=[Math.min(...values)]; a.max=[Math.max(...values)]; }
  return json.accessors.push(a)-1;
}
const report = {};
// Shape correction in the mesh's bind pose. Keep the atlas and skin weights;
// narrow the jeans around each measured leg axis instead of scaling the body.
const bindBones=findRigBones(target);
const joint=(key)=>bindBones[key].getWorldPosition(new THREE.Vector3());
const denim=new Set(JSON.parse(await readFile(new URL('denim-vertices.json',work),'utf8')));
let editedVertices=0,waistVertices=0;
target.traverse(mesh=>{
  if(!mesh.isSkinnedMesh)return;
  const geometry=mesh.geometry, attr=geometry.attributes.position;
  const ji=geometry.attributes.skinIndex,wt=geometry.attributes.skinWeight;
  const inverse=mesh.matrixWorld.clone().invert(), p=new THREE.Vector3();
  const sideIndices={};
  for(const side of ['l','r'])sideIndices[side]=new Set([side+'UpLeg',side+'Leg'].map(k=>mesh.skeleton.bones.indexOf(bindBones[k])));
  for(let i=0;i<attr.count;i++){
    p.fromBufferAttribute(attr,i).applyMatrix4(mesh.matrixWorld);
    if(p.y>.93&&p.y<1.31&&Math.abs(p.x)<.185){
      const fit=.04*THREE.MathUtils.smoothstep(p.y,.93,1.03)*(1-THREE.MathUtils.smoothstep(p.y,1.08,1.31));
      p.x*=1-fit;p.z*=1-fit*.45;
      const local=p.clone().applyMatrix4(inverse);attr.setXYZ(i,local.x,local.y,local.z);waistVertices++;
    }
    if(p.y<.075||p.y>.88)continue;
    let side='l',influence=0;
    for(const s of ['l','r']){let sum=0;for(let k=0;k<4;k++)if(sideIndices[s].has(ji.getComponent(i,k)))sum+=wt.getComponent(i,k);if(sum>influence){side=s;influence=sum;}}
    if(influence<.75){
      if(p.y>.24||!denim.has(i))continue;
      side=Math.abs(p.x-joint('lFoot').x)<Math.abs(p.x-joint('rFoot').x)?'l':'r';influence=1;
    }
    const hip=joint(side+'UpLeg'),knee=joint(side+'Leg'),foot=joint(side+'Foot');
    const a=p.y>knee.y?knee:foot,b=p.y>knee.y?hip:knee;
    const axis=a.clone().lerp(b,THREE.MathUtils.clamp((p.y-a.y)/(b.y-a.y),0,1));
    const taper=THREE.MathUtils.lerp(.79,.97,THREE.MathUtils.smoothstep(p.y,.18,.87));
    const fade=THREE.MathUtils.smoothstep(p.y,.075,.115)*(1-THREE.MathUtils.smoothstep(p.y,.81,.88));
    const scale=1-(1-taper)*fade*influence;
    p.x=axis.x+(p.x-axis.x)*scale;
    p.z=axis.z+(p.z-axis.z)*(1-(1-scale)*.65);
    p.applyMatrix4(inverse);attr.setXYZ(i,p.x,p.y,p.z);editedVertices++;
  }
  attr.needsUpdate=true;
  // Position seams share the same normal, including the UV-split vertices.
  geometry.computeVertexNormals();
  const normals=geometry.attributes.normal, sums=new Map();
  for(let i=0;i<attr.count;i++){
    const key=[attr.getX(i),attr.getY(i),attr.getZ(i)].map(v=>Math.round(v*1e5)).join(',');
    let entry=sums.get(key);if(!entry)sums.set(key,entry=[new THREE.Vector3(),[]]);
    entry[0].add(new THREE.Vector3().fromBufferAttribute(normals,i));entry[1].push(i);
  }
  for(const [n,indices]of sums.values()){n.normalize();for(const i of indices)normals.setXYZ(i,n.x,n.y,n.z);}
  const primitive=json.meshes[0].primitives[0];
  for(const [semantic,attribute]of [['POSITION',attr],['NORMAL',normals]]){
    const a=json.accessors[primitive.attributes[semantic]],v=json.bufferViews[a.bufferView];
    for(let i=0;i<attribute.count;i++)for(let c=0;c<3;c++)base.bin.writeFloatLE(attribute.getComponent(i,c),(v.byteOffset??0)+(a.byteOffset??0)+i*(v.byteStride??12)+c*4);
    if(semantic==='POSITION'){
      a.min=[0,1,2].map(c=>Math.min(...Array.from({length:attr.count},(_,i)=>attr.getComponent(i,c))));
      a.max=[0,1,2].map(c=>Math.max(...Array.from({length:attr.count},(_,i)=>attr.getComponent(i,c))));
    }
  }
});
report.appearance={editedVertices,waistVertices,uvAndTextureBytesUnchanged:true,jeansRadialTaper:[.79,.97],waistFit:.04};
const originalPose = [];
target.traverse(o => { if(o.isBone) originalPose.push([o,o.position.clone(),o.quaternion.clone()]); });
function soles(root,includeLowerLeg=false) {
  const sets=[];
  root.traverse(mesh=>{
    if(!mesh.isSkinnedMesh) return;
    const ids=mesh.geometry.attributes.skinIndex, ws=mesh.geometry.attributes.skinWeight;
    const feet=new Set(mesh.skeleton.bones.map((b,i)=>/Foot|ToeBase/.test(b.name)?i:-1));
    const indices=[];
    for(let i=0;i<ids.count;i++) {
      let w=0;for(let j=0;j<4;j++)if(feet.has(ids.getComponent(i,j)))w+=ws.getComponent(i,j);
      const restY=mesh.localToWorld(new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position,i)).y;
      if(w>.6||(includeLowerLeg&&restY<.25))indices.push(i);
    }
    if(indices.length)sets.push([mesh,includeLowerLeg?indices:indices.filter((_,i)=>i%Math.max(1,Math.floor(indices.length/900))===0)]);
  });
  return ()=>{
    root.updateMatrixWorld(true);
    let min=Infinity;const p=new THREE.Vector3();
    for(const [mesh,indices]of sets){mesh.skeleton.update();for(const i of indices)min=Math.min(min,mesh.localToWorld(mesh.getVertexPosition(i,p)).y);}
    if(!Number.isFinite(min))throw Error('No sole samples');
    return min;
  };
}
const targetSole=soles(target,true);
function canonicalCycle(clip,name) {
  let period=clip.duration;
  const interpolants=clip.tracks.map(t=>t.createInterpolant());
  if(name==='Run'){
    // Neymar's 38-frame take contains nearly TWO strides. Find its period
    // before blending it with a single-stride walk.
    const rotations=clip.tracks.map((t,i)=>t.name.endsWith('.quaternion')?[t,interpolants[i]]:null).filter(Boolean);
    let best=Infinity;
    for(let d=.58;d<=.72;d+=.0005){
      let loss=0;
      for(const [,it]of rotations)for(let k=0;k<15;k++){
        const t=k/15*(clip.duration-.73),a=new THREE.Quaternion().fromArray(it.evaluate(t)),b=new THREE.Quaternion().fromArray(it.evaluate(t+d));
        loss+=a.angleTo(b)**2;
      }
      if(loss<best){best=loss;period=d;}
    }
  }
  // Start both clips at the same left-foot contact phase.
  const mixer=new THREE.AnimationMixer(target);mixer.clipAction(clip).play();
  const bones=findRigBones(target),p=new THREE.Vector3(),h=new THREE.Vector3();
  let start=0,furthest=-Infinity;
  for(let i=0;i<100;i++){
    const t=i/100*period;mixer.setTime(t);target.updateMatrixWorld(true);
    const z=bones.lFoot.getWorldPosition(p).z-bones.hips.getWorldPosition(h).z;
    if(z>furthest){furthest=z;start=t;}
  }
  mixer.stopAllAction();
  const duration=name==='Walk'?.8:period,frames=Math.ceil(duration*60),times=Array.from({length:frames+1},(_,i)=>i/frames*duration);
  const tracks=clip.tracks.map((track,index)=>{
    const it=interpolants[index],quaternion=track.name.endsWith('.quaternion'),size=quaternion?4:3,values=[];
    const first=Array.from(it.evaluate(start));
    const end=Array.from(it.evaluate((start+period)%clip.duration));
    const correction=quaternion?new THREE.Quaternion().fromArray(first).multiply(new THREE.Quaternion().fromArray(end).invert()):null;
    for(let i=0;i<=frames;i++){
      const u=i/frames,v=Array.from(it.evaluate((start+u*period)%clip.duration));
      if(quaternion){
        const q=new THREE.Quaternion().slerp(correction,u).multiply(new THREE.Quaternion().fromArray(v)).normalize();values.push(...q.toArray());
      }else for(let c=0;c<size;c++)values.push(v[c]+(first[c]-end[c])*u);
    }
    values.splice(values.length-size,size,...values.slice(0,size));
    return quaternion?new THREE.QuaternionKeyframeTrack(track.name,times,values):new THREE.VectorKeyframeTrack(track.name,times,values);
  });
  return {clip:new THREE.AnimationClip(name,duration,tracks),period,start};
}
for (const [name, file] of [['Walk','mr_man_walking.glb'],['Run','neymar_runing.glb']]) {
  for(const[o,p,q]of originalPose){o.position.copy(p);o.quaternion.copy(q);}target.updateMatrixWorld(true);
  const donor = await load('/home/videtics/Téléchargements/'+file);
  const retargeted = retargetClips(donor.gltf, target, [donor.gltf.animations[0].name], 60)[donor.gltf.animations[0].name];
  const {clip,period,start}=canonicalCycle(retargeted.clip,name),stride=retargeted.stride;
  // The running donor stores its bind hips near zero, then animates them at
  // standing height. Ground using the donor's animated soles, never bind Y.
  const sourceSole=soles(donor.gltf.scene), sourceMixer=new THREE.AnimationMixer(donor.gltf.scene);
  sourceMixer.clipAction(donor.gltf.animations[0]).play();
  const targetMixer=new THREE.AnimationMixer(target);targetMixer.clipAction(clip).play();
  const hips=findRigBones(target).hips;
  const hp=clip.tracks.find(t=>t.name===hips.uuid+'.position');
  const sampleCount=hp.times.length-1, sourceYs=[], targetYs=[];
  const S=findRigBones(donor.gltf.scene),T=findRigBones(target);
  const length=(b)=>b.lUpLeg.getWorldPosition(new THREE.Vector3()).distanceTo(b.lLeg.getWorldPosition(new THREE.Vector3()))+b.lLeg.getWorldPosition(new THREE.Vector3()).distanceTo(b.lFoot.getWorldPosition(new THREE.Vector3()));
  const ratio=length(T)/length(S);
  for(let i=0;i<sampleCount;i++){
    sourceMixer.setTime((start+hp.times[i]/clip.duration*period)%donor.gltf.animations[0].duration);targetMixer.setTime(hp.times[i]);
    sourceYs.push(sourceSole());targetYs.push(targetSole());
  }
  const floor=Math.min(...sourceYs), upLocal=new THREE.Vector3(0,1,0).transformDirection(hips.parent.matrixWorld.clone().invert());
  for(let i=0;i<sampleCount;i++){
    const clearance=Math.max(0,(sourceYs[i]-floor)*ratio-.012);
    const dy=clearance-targetYs[i];
    for(let c=0;c<3;c++)hp.values[i*3+c]+=upLocal.getComponent(c)*dy;
  }
  hp.values.set(hp.values.slice(0,3),sampleCount*3);
  sourceMixer.stopAllAction();targetMixer.stopAllAction();
  const animation = { name, samplers:[], channels:[], extras: { sourceFile:file, stride, retargeted:true } };
  for (const track of clip.tracks) {
    const [uuid, property] = track.name.split('.');
    const bone = target.getObjectByProperty('uuid', uuid);
    const node = json.nodes.findIndex(n => n.name === bone.name);
    if (node < 0) throw Error('Missing target node '+bone.name);
    const path = property === 'quaternion' ? 'rotation' : 'translation';
    animation.channels.push({ sampler: animation.samplers.length, target:{node,path} });
    animation.samplers.push({ input:accessor(track.times,'SCALAR'), output:accessor(track.values,path==='rotation'?'VEC4':'VEC3'), interpolation:'LINEAR' });
  }
  json.animations[json.animations.findIndex(a=>a.name===name)] = animation;
  report[name] = { source:file, duration:clip.duration, sourcePeriod:period, phaseOffset:start, stride, tracks:clip.tracks.length, ratio, sourceSoleRange:[floor,Math.max(...sourceYs)], initialTargetSoleRange:[Math.min(...targetYs),Math.max(...targetYs)] };
}
json.buffers[0].byteLength = offset;
json.asset.extras = { ...json.asset.extras, characterRefinement: 'Supplied Walk/Run retarget, 2026-11-09' };
const pad = (4-offset%4)%4;
if (pad) chunks.push(Buffer.alloc(pad));
const bin = Buffer.concat(chunks), raw = Buffer.from(JSON.stringify(json));
const doc = Buffer.concat([raw,Buffer.alloc((4-raw.length%4)%4,32)]);
const header=Buffer.alloc(20);header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+doc.length+bin.length,8);header.writeUInt32LE(doc.length,12);header.write('JSON',16);
const bh=Buffer.alloc(8);bh.writeUInt32LE(bin.length);bh.write('BIN\0',4);
await writeFile(new URL('motion.glb',work),Buffer.concat([header,doc,bh,bin]));
await writeFile(new URL('motion-report.json',work),JSON.stringify(report,null,2)+'\n');
console.log(report);
