// Offline correction of the supplied running take for this character's anatomy.
// Bake Run arm rotations and upper-torso weights into the existing asset.
import {writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {findRigBones} from '../../src/retarget.js';
import {loadCharacter,saveCharacter} from './shoulder_io.mjs';

const work=new URL('./shoulders/',import.meta.url);
const {json,binary,gltf:g}=await loadCharacter(new URL('before.glb',work));
const bones=findRigBones(g.scene),clip=g.animations.find(a=>a.name==='Run');
g.scene.updateMatrixWorld(true);
const rest=new Map();g.scene.traverse(o=>{if(o.isBone)rest.set(o,{q:o.quaternion.clone(),p:o.position.clone(),w:o.getWorldQuaternion(new THREE.Quaternion())});});
// Heat weights used to pull the inner chest with the arm. Anchor that fabric
// to the ribcage, tapering continuously towards the deltoid and sleeve.
let repaintedVertices=0;
if(!process.argv.includes('--no-weights'))g.scene.traverse(mesh=>{
 if(!mesh.isSkinnedMesh)return;
 const p=mesh.geometry.attributes.position,indices=mesh.geometry.attributes.skinIndex,weights=mesh.geometry.attributes.skinWeight;
 const chest=mesh.skeleton.bones.indexOf(bones.chest),limbs=new Set(['lArm','rArm'].map(k=>mesh.skeleton.bones.indexOf(bones[k]))),clavicles=new Set(['lShoulder','rShoulder'].map(k=>mesh.skeleton.bones.indexOf(bones[k])));
 for(let i=0;i<p.count;i++){
  const v=mesh.localToWorld(new THREE.Vector3().fromBufferAttribute(p,i)),x=Math.abs(v.x);
  if(v.y<1.20||v.y>1.505||x>.21)continue;
  const mask=THREE.MathUtils.smoothstep(v.y,1.20,1.28)*(1-THREE.MathUtils.smoothstep(v.y,1.465,1.505))*(1-THREE.MathUtils.smoothstep(x,.105,.21));
  if(mask<1e-4)continue;
  const sums=new Map();let transferred=0;
  for(let k=0;k<4;k++){
   const id=indices.getComponent(i,k),w=weights.getComponent(i,k);
   const move=w*mask*(limbs.has(id)?.82:clavicles.has(id)?.68:0);
   sums.set(id,(sums.get(id)??0)+w-move);transferred+=move;
  }
  if(transferred<1e-5)continue;
  sums.set(chest,(sums.get(chest)??0)+transferred);
  const sorted=[...sums].filter(([,w])=>w>1e-8).sort((a,b)=>b[1]-a[1]).slice(0,4),total=sorted.reduce((s,[,w])=>s+w,0);
  for(let k=0;k<4;k++){indices.setComponent(i,k,sorted[k]?.[0]??0);weights.setComponent(i,k,(sorted[k]?.[1]??0)/total);}
  repaintedVertices++;
 }
 const primitive=json.meshes[0].primitives[0];
 for(const [key,attribute]of [['JOINTS_0',indices],['WEIGHTS_0',weights]]){
  const a=json.accessors[primitive.attributes[key]],view=json.bufferViews[a.bufferView],bytes=attribute.array.BYTES_PER_ELEMENT;
  for(let i=0;i<attribute.count;i++)for(let c=0;c<4;c++){
   const offset=(view.byteOffset??0)+(a.byteOffset??0)+i*(view.byteStride??bytes*4)+c*bytes,value=attribute.array[i*4+c];
   if(a.componentType===5121)binary.writeUInt8(value,offset);
   else if(a.componentType===5123)binary.writeUInt16LE(value,offset);
   else if(a.componentType===5126)binary.writeFloatLE(value,offset);
   else throw Error('Unexpected skin component type '+a.componentType);
  }
 }
});
const pos=b=>b.getWorldPosition(new THREE.Vector3());
const chestRestInverse=rest.get(bones.chest).w.clone().invert();
const anatomy={};
for(const side of ['l','r'])anatomy[side]={
 upperDirection:pos(bones[side+'Fore']).sub(pos(bones[side+'Arm'])).normalize().applyQuaternion(chestRestInverse),
 upperOrientation:chestRestInverse.clone().multiply(rest.get(bones[side+'Arm']).w),
 foreAxis:bones[side+'Hand'].position.clone().normalize(),
};
const times=clip.tracks[0].times,count=times.length-1;
const mixer=new THREE.AnimationMixer(g.scene);mixer.clipAction(clip).play();
const frames=[];
for(let i=0;i<count;i++){
 mixer.setTime(times[i]);g.scene.updateMatrixWorld(true);
 const pose=new Map([...rest.keys()].map(o=>[o,{q:o.quaternion.clone(),p:o.position.clone()}]));
 const chestInv=bones.chest.getWorldQuaternion(new THREE.Quaternion()).invert(),arms={};
 for(const side of ['l','r']){
  const upper=pos(bones[side+'Fore']).sub(pos(bones[side+'Arm'])).normalize().applyQuaternion(chestInv);
  const fore=pos(bones[side+'Hand']).sub(pos(bones[side+'Fore'])).normalize().applyQuaternion(chestInv);
  arms[side]={upper,flex:Math.acos(THREE.MathUtils.clamp(upper.dot(fore),-1,1))};
 }
 frames.push({pose,arms});
}
mixer.stopAllAction();
function meanQuaternion(quaternions){
 const first=quaternions[0],v=new THREE.Vector4(0,0,0,0);
 for(const q of quaternions){const s=q.dot(first)<0?-1:1;v.add(new THREE.Vector4(q.x*s,q.y*s,q.z*s,q.w*s));}
 v.normalize();return new THREE.Quaternion(v.x,v.y,v.z,v.w);
}
const shoulderMeans=Object.fromEntries(['l','r'].map(side=>[side,meanQuaternion(frames.map(f=>f.pose.get(bones[side+'Shoulder']).q))]));
const values=new Map(clip.tracks.filter(t=>t.name.endsWith('.quaternion')).map(t=>[t.name,[]]));
const report={method:'Own clavicle rest, reduced capture variation, sagittal arm swing, stable elbow pole',frames:count,changedBones:[],repaintedVertices};
for(let i=0;i<count;i++){
 for(const[o,pose]of frames[i].pose){o.position.copy(pose.p);o.quaternion.copy(pose.q);}
 g.scene.updateMatrixWorld(true);
 const chestQ=bones.chest.getWorldQuaternion(new THREE.Quaternion());
 for(const side of ['l','r']){
  const shoulder=bones[side+'Shoulder'],arm=bones[side+'Arm'],fore=bones[side+'Fore'],hand=bones[side+'Hand'];
  // Keep this rig's clavicle attachment rather than the donor's steep drop.
  // Average neighbouring samples circularly, retaining modest captured motion.
  const smooth=meanQuaternion([-2,-1,0,1,2].map(k=>frames[(i+k+count)%count].pose.get(shoulder).q));
  const delta=shoulderMeans[side].clone().invert().multiply(smooth);
  shoulder.quaternion.copy(rest.get(shoulder).q).multiply(new THREE.Quaternion().slerp(delta,.23)).normalize();
  shoulder.updateWorldMatrix(true,true);
  const s=side==='l'?1:-1,original=frames[i].arms[side];
  const swing=Math.atan2(original.upper.z,-original.upper.y),limit=swing>=0?.74:.65;
  const angle=limit*Math.tanh(swing/limit);
  // Natural outward clearance without the donor's 60–70 degree abduction.
  const lateral=.105+.095*THREE.MathUtils.clamp((original.upper.x*s-.06)/.76,0,1);
  const vertical=Math.sqrt(1-lateral*lateral);
  const direction=new THREE.Vector3(s*lateral,-Math.cos(angle)*vertical,Math.sin(angle)*vertical);
  const upperQ=new THREE.Quaternion().setFromUnitVectors(anatomy[side].upperDirection,direction).multiply(anatomy[side].upperOrientation);
  const upperWorld=chestQ.clone().multiply(upperQ);
  arm.quaternion.copy(shoulder.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(upperWorld));
  arm.updateWorldMatrix(true,true);
  const flex=THREE.MathUtils.clamp(Math.PI/2+(original.flex-THREE.MathUtils.degToRad(80))*.24,THREE.MathUtils.degToRad(72),THREE.MathUtils.degToRad(102));
  const pole=new THREE.Vector3(-s*.06,0,1).addScaledVector(direction,-new THREE.Vector3(-s*.06,0,1).dot(direction)).normalize();
  const foreDirection=direction.clone().multiplyScalar(Math.cos(flex)).addScaledVector(pole,Math.sin(flex)).normalize();
  // Transport the character's own forearm roll through the elbow. This avoids
  // importing axial twists from an incompatible bind pose into the sleeve.
  const foreQ=upperQ.clone().multiply(rest.get(fore).q);
  const foreAxis=anatomy[side].foreAxis.clone().applyQuaternion(foreQ);
  foreQ.premultiply(new THREE.Quaternion().setFromUnitVectors(foreAxis,foreDirection));
  fore.quaternion.copy(upperWorld.clone().invert().multiply(chestQ.clone().multiply(foreQ)));
  fore.updateWorldMatrix(true,true);
  // Neutral wrist with a small amount of the captured local movement.
  const wristDelta=rest.get(hand).q.clone().invert().multiply(frames[i].pose.get(hand).q);
  hand.quaternion.copy(rest.get(hand).q).multiply(new THREE.Quaternion().slerp(wristDelta,.15)).normalize();
 }
 for(const [name,v]of values){const bone=g.scene.getObjectByName(name.split('.')[0]);v.push(...bone.quaternion.toArray());}
}
for(const v of values.values())v.push(...v.slice(0,4));
const animation=json.animations.find(a=>a.name==='Run');
for(const channel of animation.channels){
 if(channel.target.path!=='rotation')continue;
 const name=json.nodes[channel.target.node].name,v=values.get(name+'.quaternion');
 if(!['LeftShoulder','RightShoulder','LeftArm','RightArm','LeftForeArm','RightForeArm','LeftHand','RightHand'].includes(name))continue;
 if(!v)throw Error('Missing rotation '+name);
 const a=json.accessors[animation.samplers[channel.sampler].output],view=json.bufferViews[a.bufferView];
 if(v.length!==a.count*4)throw Error('Sample count '+name);
 for(let i=0;i<a.count;i++)for(let c=0;c<4;c++)binary.writeFloatLE(v[i*4+c],(view.byteOffset??0)+(a.byteOffset??0)+i*(view.byteStride??16)+c*4);
}
report.changedBones=['LeftShoulder','RightShoulder','LeftArm','RightArm','LeftForeArm','RightForeArm','LeftHand','RightHand'];
animation.extras={...animation.extras,shoulderRefinement:{version:1,clavicleVariation:.23,elbowDegrees:[72,102],wristCapture:.15,repaintedVertices}};
await saveCharacter(new URL('candidate.glb',work),json,binary);
await writeFile(new URL('build-info.json',work),JSON.stringify(report,null,2)+'\n');
console.log(report);
