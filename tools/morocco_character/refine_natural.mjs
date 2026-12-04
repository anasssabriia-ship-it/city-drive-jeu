// Rebind the measured pelvis, repair sneakers and bake grounded full-body cycles.
import {readFile,writeFile} from 'node:fs/promises';
import * as T from 'three';
import {loadCharacter,saveCharacter} from './shoulder_io.mjs';
import {findRigBones} from '../../src/retarget.js';
import {solveTwoBone} from '../../src/twoBoneIK.js';
const work=new URL('./natural/',import.meta.url);
const {json,binary,gltf:g}=await loadCharacter(new URL('before.glb',work));
const colors=JSON.parse(await readFile(new URL('colors.json',work),'utf8'));
const model=g.scene,B=findRigBones(model),bones=[];model.traverse(o=>{if(o.isBone)bones.push(o);});model.updateMatrixWorld(true);
const pos=b=>b.getWorldPosition(new T.Vector3()),worldQ=b=>b.getWorldQuaternion(new T.Quaternion());
const oldRest=new Map(bones.map(b=>[b,{p:b.position.clone(),q:b.quaternion.clone(),world:pos(b),w:worldQ(b)}]));
const original=new Map(g.animations.map(c=>[c.name,c]));
const captured={};
for(const name of ['Idle','Walk','Run','Jump']){
 const clip=original.get(name),m=new T.AnimationMixer(model);m.clipAction(clip).play();
 captured[name]=Array.from({length:120},(_,i)=>{m.setTime(i/120*clip.duration);model.updateMatrixWorld(true);return new Map(bones.map(b=>[b,{q:b.quaternion.clone(),w:worldQ(b),p:b.position.clone()}]));});
 m.stopAllAction();
}
for(const name of ['Walk','Run']){
 const frames=captured[name];captured[name]=frames.map((frame,i)=>new Map([...frame].map(([b,v])=>{
  const average=key=>{const first=v[key],sum=new T.Vector4(0,0,0,0);for(const k of [-2,-1,0,1,2]){const q=frames[(i+k+120)%120].get(b)[key],s=q.dot(first)<0?-1:1;sum.add(new T.Vector4(q.x*s,q.y*s,q.z*s,q.w*s));}sum.normalize();return new T.Quaternion(sum.x,sum.y,sum.z,sum.w);};
  return [b,{...v,q:average('q'),w:average('w')}];
 })));
}
for(const[b,r]of oldRest){b.position.copy(r.p);b.quaternion.copy(r.q);}model.updateMatrixWorld(true);
const meshes=[];model.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o);});
const report={hands:{},shoeVertices:0,pelvisRaiseM:.075,clips:{}};
const footIndices={l:[],r:[]};
// Real hand shape is retained. Reduce it about the wrist with a soft forearm blend.
for(const mesh of meshes){
 const p=mesh.geometry.attributes.position,ids=mesh.geometry.attributes.skinIndex,weights=mesh.geometry.attributes.skinWeight;
 for(const side of ['l','r']){
  const hand=B[side+'Hand'],id=mesh.skeleton.bones.indexOf(hand),wrist=pos(hand),axis=new T.Vector3(0,1,0).applyQuaternion(worldQ(hand));
  let count=0,before=0,after=0;
  for(let i=0;i<p.count;i++){
   const v=mesh.localToWorld(new T.Vector3().fromBufferAttribute(p,i)),rgb=colors[i];let w=0;
   for(let k=0;k<4;k++)if(ids.getComponent(i,k)===id)w+=weights.getComponent(i,k);
   if(w<.25||v.y>1.01||v.y<.67||rgb[2]>rgb[0]*1.04)continue;
   const offset=v.clone().sub(wrist),along=offset.dot(axis),blend=T.MathUtils.smoothstep(along,-.015,.04)*w;
   if(blend<.001)continue;
   before=Math.max(before,offset.length());v.addScaledVector(offset,-.13*blend);after=Math.max(after,v.distanceTo(wrist));
   mesh.worldToLocal(v);p.setXYZ(i,v.x,v.y,v.z);count++;
  }
  report.hands[side]={vertices:count,beforeExtentM:before,afterExtentM:after,scale:.87};
 }
 for(let i=0;i<p.count;i++){
  const v=mesh.localToWorld(new T.Vector3().fromBufferAttribute(p,i));
  if(v.y>.24)continue;
  const side=v.x>0?'l':'r',id=mesh.skeleton.bones.indexOf(B[side+'Foot']);
  const amount=1-T.MathUtils.smoothstep(v.y,.145,.24),sums=new Map([[id,amount]]);
  for(let k=0;k<4;k++){const j=ids.getComponent(i,k);sums.set(j,(sums.get(j)??0)+weights.getComponent(i,k)*(1-amount));}
  const sorted=[...sums].sort((a,b)=>b[1]-a[1]).slice(0,4),total=sorted.reduce((s,[,w])=>s+w,0);
  for(let k=0;k<4;k++){ids.setComponent(i,k,sorted[k]?.[0]??0);weights.setComponent(i,k,(sorted[k]?.[1]??0)/total);}
  if(v.y<.145)footIndices[side].push(i);report.shoeVertices++;
 }
 p.needsUpdate=true;
 mesh.geometry.computeVertexNormals();
 const normals=mesh.geometry.attributes.normal,groups=new Map();
 for(let i=0;i<p.count;i++){const key=[p.getX(i),p.getY(i),p.getZ(i)].map(v=>Math.round(v*1e5)).join(',');if(!groups.has(key))groups.set(key,[new T.Vector3(),[]]);const [sum,indices]=groups.get(key);sum.add(new T.Vector3().fromBufferAttribute(normals,i));indices.push(i);}
 for(const [n,indices]of groups.values()){n.normalize();for(const i of indices)normals.setXYZ(i,n.x,n.y,n.z);}
}
// Raise femoral heads to the trouser pelvis, retaining every other rest joint.
const desired=new Map([...oldRest].map(([b,r])=>[b,r.world.clone()]));
for(const key of ['hips','lUpLeg','rUpLeg'])desired.get(B[key]).y+=.075;
// The original rig also put both ankles at Z=0 although the mesh's lower
// legs lean back. Measure their actual centres instead of hinging the shoe
// around its toe. The knees use the same measured sagittal alignment.
for(const side of ['l','r'])for(const [key,y]of [[side+'Foot',.20],[side+'Leg',.50]]){
 const attr=meshes[0].geometry.attributes.position,points=[];
 for(let i=0;i<attr.count;i++){const p=meshes[0].localToWorld(new T.Vector3().fromBufferAttribute(attr,i));if((p.x>0)===(side==='l')&&Math.abs(p.y-y)<.012)points.push(p);}
 const z=points.reduce((n,p)=>n+p.z,0)/points.length;desired.get(B[key]).z=z;
 if(key.endsWith('Foot'))desired.get(B[side+'Toes']).z+=z-oldRest.get(B[key]).world.z;
}
for(const b of bones){b.position.copy(b.parent.worldToLocal(desired.get(b).clone()));b.updateWorldMatrix(true,true);}
model.updateMatrixWorld(true);
const rest=new Map(bones.map(b=>[b,{p:b.position.clone(),q:b.quaternion.clone(),w:worldQ(b)}]));
for(const mesh of meshes)mesh.skeleton.calculateInverses();
const nodeIndex=b=>json.nodes.findIndex(n=>n.name===b.name);
for(const b of bones)json.nodes[nodeIndex(b)].translation=b.position.toArray();
const writeAttribute=(accessor,values)=>{
 const a=json.accessors[accessor],v=json.bufferViews[a.bufferView],size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}[a.type],bytes={5121:1,5123:2,5125:4,5126:4}[a.componentType];
 for(let i=0;i<a.count;i++)for(let k=0;k<size;k++){
  const at=(v.byteOffset??0)+(a.byteOffset??0)+i*(v.byteStride??bytes*size)+k*bytes,n=values[i*size+k];
  if(a.componentType===5126)binary.writeFloatLE(n,at);else if(a.componentType===5121)binary.writeUInt8(n,at);else if(a.componentType===5123)binary.writeUInt16LE(n,at);else binary.writeUInt32LE(n,at);
 }
};
for(const mesh of meshes){
 const p=json.meshes[0].primitives[0];
 for(const [semantic,key]of [['POSITION','position'],['NORMAL','normal'],['JOINTS_0','skinIndex'],['WEIGHTS_0','skinWeight']])writeAttribute(p.attributes[semantic],mesh.geometry.attributes[key].array);
 writeAttribute(json.skins[0].inverseBindMatrices,mesh.skeleton.boneInverses.flatMap(m=>m.toArray()));
}
// Retain the reference timeline, adapting its constant offsets to the new bind.
const reference=json.animations.find(a=>a.name==='GIFReference');
for(const c of reference.channels)if(c.target.path==='translation'){
 const bone=model.getObjectByName(json.nodes[c.target.node].name),delta=rest.get(bone).p.clone().sub(oldRest.get(bone).p);
 if(delta.lengthSq()<1e-12)continue;
 const a=json.accessors[reference.samplers[c.sampler].output],v=json.bufferViews[a.bufferView],values=[];
 for(let i=0;i<a.count;i++)for(let k=0;k<3;k++)values.push(binary.readFloatLE((v.byteOffset??0)+(a.byteOffset??0)+i*12+k*4)+delta.getComponent(k));
 writeAttribute(reference.samplers[c.sampler].output,values);
}
const footData={};
for(const side of ['l','r']){
 const foot=B[side+'Foot'],mesh=meshes[0],p=mesh.geometry.attributes.position;
 const points=footIndices[side].map(i=>mesh.localToWorld(new T.Vector3().fromBufferAttribute(p,i)));
 const center=points.reduce((a,b)=>a.add(b),new T.Vector3()).multiplyScalar(1/points.length);
 let xx=0,zz=0,xz=0;for(const p of points){const x=p.x-center.x,z=p.z-center.z;xx+=x*x;zz+=z*z;xz+=x*z;}
 const angle=.5*Math.atan2(2*xz,zz-xx),yaw=(side==='l'?1:-1)*.045-angle;
 const baseQ=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),yaw).multiply(rest.get(foot).w);
 footData[side]={points:points.map(p=>foot.worldToLocal(p.clone())),baseQ,yaw};
}
const inverseChest=rest.get(B.chest).w.clone().invert(),armRest={};
for(const side of ['l','r'])armRest[side]={direction:pos(B[side+'Fore']).sub(pos(B[side+'Arm'])).normalize().applyQuaternion(inverseChest),q:inverseChest.clone().multiply(rest.get(B[side+'Arm']).w),foreAxis:B[side+'Hand'].position.clone().normalize()};
const smooth=u=>u*u*(3-2*u),hermite=(u,a,b,va,vb)=>(2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*va+(-2*u**3+3*u*u)*b+(u**3-u*u)*vb;
function footGoal(side,phase,name){
 const run=name==='Run',stance=run?.24:.56,distance=run?3.6:1.6,front=run?.34:.40;
 const f=(phase+(side==='r'?.5:0))%1;let z,pitch,clearance=0;
 if(f<stance){z=front-distance*f;pitch=T.MathUtils.lerp(-.11,0,smooth(Math.min(1,f/.075)))+(run?.62:.38)*smooth(T.MathUtils.clamp((f-(stance-.13))/.13,0,1));}
 else{
  const u=(f-stance)/(1-stance);z=hermite(u,front-distance*stance,front,-distance*(1-stance),-distance*(1-stance));
  pitch=T.MathUtils.lerp(run?.62:.38,-.11,smooth(u));
  clearance=(run?.30:.075)*Math.pow(Math.sin(Math.PI*u),1.3)*(run?1+.3*Math.cos(Math.PI*u):1);
 }
 const data=footData[side],q=new T.Quaternion().setFromAxisAngle(new T.Vector3(1,0,0),pitch).multiply(data.baseQ);
 const min=Math.min(...data.points.map(p=>p.clone().applyQuaternion(q).y));
 return {point:new T.Vector3((side==='l'?1:-1)*(run?.105:.11),-min+clearance,z),q,contact:f<stance,phase:f};
}
function armPose(side,swing,lateral,flex){
 const a=armRest[side],s=side==='l'?1:-1,chest=worldQ(B.chest),r=Math.sqrt(1-lateral*lateral);
 const direction=new T.Vector3(s*lateral,-Math.cos(swing)*r,Math.sin(swing)*r);
 const q=new T.Quaternion().setFromUnitVectors(a.direction,direction).multiply(a.q),w=chest.clone().multiply(q);
 const upper=B[side+'Arm'],fore=B[side+'Fore'];upper.quaternion.copy(worldQ(upper.parent).invert().multiply(w));upper.updateWorldMatrix(false,true);
 const pole=new T.Vector3(-s*.06,0,1);pole.addScaledVector(direction,-pole.dot(direction)).normalize();
 const lower=direction.clone().multiplyScalar(Math.cos(flex)).addScaledVector(pole,Math.sin(flex));
 const fq=q.clone().multiply(rest.get(fore).q),axis=a.foreAxis.clone().applyQuaternion(fq);
 fq.premultiply(new T.Quaternion().setFromUnitVectors(axis,lower));
 fore.quaternion.copy(w.clone().invert().multiply(chest.multiply(fq)));fore.updateWorldMatrix(false,true);
 B[side+'Hand'].quaternion.copy(rest.get(B[side+'Hand']).q);
}
const parts=[binary];let offset=binary.length;
function append(values,type){
 const pad=(4-offset%4)%4;if(pad){parts.push(Buffer.alloc(pad));offset+=pad;}
 const data=Buffer.from(new Float32Array(values).buffer),view=json.bufferViews.push({buffer:0,byteOffset:offset,byteLength:data.length})-1;parts.push(data);offset+=data.length;
 const a={bufferView:view,componentType:5126,count:values.length/{SCALAR:1,VEC3:3,VEC4:4}[type],type};
 if(type==='SCALAR'){a.min=[Math.min(...values)];a.max=[Math.max(...values)];}
 return json.accessors.push(a)-1;
}
const durations={Idle:2.8,Walk:.60,Run:.54,Jump:.64};
for(const name of ['Idle','Walk','Run','Jump']){
 const duration=durations[name],count=Math.ceil(duration*60),times=Array.from({length:count+1},(_,i)=>i/count*duration),rot=new Map(bones.map(b=>[b,[]])),hips=[];
 const run=name==='Run',moving=run||name==='Walk',jump=name==='Jump';
 const hipHeights=[];
 for(let frame=0;frame<=count;frame++){
  const u=frame/count,phase=moving?u%1:u,cap=captured[name][Math.min(119,Math.floor(phase*120))];
  for(const [b,r]of rest){b.position.copy(r.p);b.quaternion.copy(cap.get(b).q);}model.updateMatrixWorld(true);
  const goals={};
  if(moving)for(const side of ['l','r'])goals[side]=footGoal(side,phase,name);
  else for(const side of ['l','r']){
   const q=footData[side].baseQ.clone(),min=Math.min(...footData[side].points.map(p=>p.clone().applyQuaternion(q).y));
   const tuck=jump?.30*Math.pow(Math.sin(Math.PI*phase),1.6):0;
   goals[side]={point:new T.Vector3((side==='l'?1:-1)*.115,-min+tuck,jump?-.10*Math.sin(Math.PI*phase):.01),q,contact:!jump};
  }
  let height=moving?(run?.867-.032*Math.cos(4*Math.PI*(phase-.04)):.845-.018*Math.cos(4*Math.PI*phase)):(jump?.925-.035*Math.pow(Math.sin(Math.PI*phase),2):.933+.0015*Math.sin(2*Math.PI*phase));
  for(const side of ['l','r'])if(goals[side].contact){
   const h=pos(B[side+'UpLeg']),k=pos(B[side+'Leg']),f=pos(B[side+'Foot']),length=h.distanceTo(k)+k.distanceTo(f);
   const dx=goals[side].point.x-h.x,dz=goals[side].point.z;
   height=Math.min(height,goals[side].point.y+Math.sqrt(Math.max(.01,(length*.992)**2-dx*dx-dz*dz)));
  }
  B.hips.position.copy(rest.get(B.hips).p);B.hips.position.y=height;hipHeights.push(height);
  const oldHip=new T.Euler().setFromQuaternion(cap.get(B.hips).q,'YXZ');
  B.hips.quaternion.setFromEuler(new T.Euler(run?.045:moving?.018:0,oldHip.y*(moving?.65:.25),oldHip.z*(moving?.4:.15),'YXZ'));
  const lean=run?.17:moving?.035:jump?.06:.005*Math.sin(2*Math.PI*phase);
  for(const [key,fraction]of [['spine',.55],['chest',.45]]){
   const b=B[key],e=new T.Euler().setFromQuaternion(cap.get(b).q,'YXZ');b.quaternion.copy(rest.get(b).q).multiply(new T.Quaternion().setFromEuler(new T.Euler(lean*fraction,e.y*(moving?.65:.15),e.z*.25,'YXZ')));
  }
  model.updateMatrixWorld(true);
  const headEuler=new T.Euler().setFromQuaternion(cap.get(B.head).w,'YXZ');
  const neckWorld=new T.Quaternion().setFromEuler(new T.Euler(.015,headEuler.y*.25,headEuler.z*.15,'YXZ'));
  B.neck.quaternion.copy(worldQ(B.neck.parent).invert().multiply(neckWorld));B.neck.updateWorldMatrix(false,true);
  const headWorld=new T.Quaternion().setFromEuler(new T.Euler(headEuler.x*.15,headEuler.y,headEuler.z*.25,'YXZ'));
  B.head.quaternion.copy(neckWorld.invert().multiply(headWorld));
  for(const side of ['l','r']){
   if(!run){
    B[side+'Shoulder'].quaternion.copy(rest.get(B[side+'Shoulder']).q);B[side+'Shoulder'].updateWorldMatrix(false,true);
    const opposite=side==='l'?-1:1;
    if(moving){
     const upper=oldRest.get(B[side+'Fore']).p.clone().normalize().applyQuaternion(cap.get(B[side+'Arm']).w);
     const fore=oldRest.get(B[side+'Hand']).p.clone().normalize().applyQuaternion(cap.get(B[side+'Fore']).w);
     const flex=Math.acos(T.MathUtils.clamp(upper.dot(fore),-1,1));upper.applyQuaternion(cap.get(B.chest).w.clone().invert());
     const a=Math.atan2(upper.z,-upper.y),swing=.42*Math.tanh(a/.42);
     armPose(side,swing,.105+.04*Math.abs(upper.x),T.MathUtils.clamp(.30+(flex-.30)*.4,.20,.55));
    }else if(jump)armPose(side,.22+.25*Math.sin(Math.PI*phase),.18+.12*Math.sin(Math.PI*phase),.6+.35*Math.sin(Math.PI*phase));
    else armPose(side,.02,.12,.23);
   }else B[side+'Hand'].quaternion.copy(rest.get(B[side+'Hand']).q);
   B[side+'UpLeg'].quaternion.copy(rest.get(B[side+'UpLeg']).q);B[side+'Leg'].quaternion.copy(rest.get(B[side+'Leg']).q);
   const goal=goals[side];solveTwoBone(B[side+'UpLeg'],B[side+'Leg'],B[side+'Foot'],goal.point,new T.Vector3(0,0,1));
   B[side+'Foot'].quaternion.copy(worldQ(B[side+'Leg']).invert().multiply(goal.q));
   B[side+'Toes'].quaternion.copy(rest.get(B[side+'Toes']).q);
  }
  model.updateMatrixWorld(true);
  for(const b of bones)rot.get(b).push(...b.quaternion.toArray());hips.push(...B.hips.position.toArray());
 }
 if(!jump){for(const values of rot.values())values.splice(-4,4,...values.slice(0,4));hips.splice(-3,3,...hips.slice(0,3));}
 const input=append(times,'SCALAR'),animation={name,samplers:[],channels:[],extras:{...json.animations.find(a=>a.name===name)?.extras,naturalMotion:1}};
 const add=(b,path,values,type)=>{animation.channels.push({sampler:animation.samplers.length,target:{node:nodeIndex(b),path}});animation.samplers.push({input,output:append(values,type),interpolation:'LINEAR'});};
 for(const b of bones)add(b,'rotation',rot.get(b),'VEC4');add(B.hips,'translation',hips,'VEC3');
 json.animations[json.animations.findIndex(a=>a.name===name)]=animation;
 report.clips[name]={duration,frames:count+1,hipRange:[Math.min(...hipHeights),Math.max(...hipHeights)]};
}
const supports={};
for(const side of ['l','r']){
 // All sole vertices at load are unnecessary: a small convex support set is enough.
 const pts=footData[side].points,samples=new Map();
 for(let i=0;i<32;i++){const dir=new T.Vector3(Math.sin(i/32*Math.PI*2),-1,Math.cos(i/32*Math.PI*2));const p=pts.reduce((a,b)=>a.dot(dir)>b.dot(dir)?a:b);samples.set(p.toArray().map(x=>x.toFixed(5)).join(','),p.toArray());}
 supports[side]=[...samples.values()];
}
json.scenes[json.scene??0].extras={...json.scenes[json.scene??0].extras,naturalLocomotion:{version:1,walk:{distance:1.6,stance:.56},run:{distance:3.6,stance:.24},soleSupports:supports}};
json.buffers[0].byteLength=offset;
await saveCharacter(new URL('candidate.glb',work),json,Buffer.concat(parts));
await writeFile(new URL('build-info.json',work),JSON.stringify(report,null,2)+'\n');console.log(report);
