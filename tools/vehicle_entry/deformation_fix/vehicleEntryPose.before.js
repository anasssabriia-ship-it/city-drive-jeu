import * as THREE from 'three';
import {solveTwoBone} from './twoBoneIK.js';

export function createVehicleEntryPose(model){
 const names=['Hips','Spine','Chest','Neck','Head','LeftShoulder','RightShoulder','LeftArm','RightArm','LeftForeArm','RightForeArm','LeftHand','RightHand','LeftUpLeg','RightUpLeg','LeftLeg','RightLeg','LeftFoot','RightFoot'];
 const bones=Object.fromEntries(names.map(n=>[n,model.getObjectByName(n)]));
 if(Object.values(bones).some(b=>!b))return null;
 const rest=new Map(Object.values(bones).map(b=>[b,{p:b.position.clone(),q:b.quaternion.clone()}]));
 let first=null,initialRoot=null,initialFeet=null;
 const q=new THREE.Quaternion(),rotation=new THREE.Quaternion(),point=new THREE.Vector3(),pole=new THREE.Vector3(),direction=new THREE.Vector3();
 const reset=()=>{for(const [b,r]of rest){b.position.copy(r.p);b.quaternion.copy(r.q);}};
 const begin=()=>{first=new Map([...rest.keys()].map(b=>[b,{p:b.position.clone(),q:b.quaternion.clone()}]));model.updateWorldMatrix(true,true);initialRoot=model.getWorldQuaternion(new THREE.Quaternion());initialFeet=Object.fromEntries(['Left','Right'].map(s=>[s,bones[s+'Foot'].getWorldQuaternion(new THREE.Quaternion())]));};
 function apply(dt,p){
  reset();model.updateWorldMatrix(true,true);
  bones.Hips.position.copy(bones.Hips.parent.worldToLocal(p.hips.clone()));
  bones.Hips.quaternion.multiply(rotation.setFromAxisAngle(point.set(1,0,0),p.lean*.22));
  bones.Spine.quaternion.multiply(rotation.setFromAxisAngle(point.set(1,0,0),p.lean*.38));
  bones.Chest.quaternion.multiply(rotation.setFromAxisAngle(point.set(1,0,0),p.lean*.40));
  bones.Hips.quaternion.multiply(rotation.setFromAxisAngle(point.set(0,0,1),(p.sideLean??0)*.3));
  bones.Spine.quaternion.multiply(rotation.setFromAxisAngle(point.set(0,0,1),(p.sideLean??0)*.7));
  bones.Neck.quaternion.multiply(rotation.setFromAxisAngle(point.set(1,0,0),-p.lean*.35));
  bones.Head.quaternion.multiply(rotation.setFromAxisAngle(point.set(1,0,0),-p.lean*.15));
  model.updateWorldMatrix(true,true);
  model.getWorldQuaternion(q);pole.set(0,0,1).applyQuaternion(q);
  for(const side of ['Left','Right']){
   const upper=bones[side+'UpLeg'],lower=bones[side+'Leg'],foot=bones[side+'Foot'],goal=p.feet[side];
   const footWorld=initialFeet?model.getWorldQuaternion(new THREE.Quaternion()).multiply(initialRoot.clone().invert()).multiply(initialFeet[side]):foot.getWorldQuaternion(new THREE.Quaternion());
   solveTwoBone(upper,lower,foot,goal,pole);
   foot.quaternion.copy(lower.getWorldQuaternion(q).invert().multiply(footWorld));foot.updateWorldMatrix(false,true);
   const arm=bones[side+'Arm'],fore=bones[side+'ForeArm'],hand=bones[side+'Hand'],target=p.hands[side];
   // Elbows stay outside the torso while the hands follow the handle/frame.
   model.getWorldQuaternion(q);direction.set(side==='Left'?.45:-.45,-.1,1).normalize().applyQuaternion(q);
   solveTwoBone(arm,fore,hand,target,direction);
   hand.quaternion.copy(rest.get(hand).q);hand.updateWorldMatrix(false,true);
  }
  // Blend the final approach stride into the first contact with the handle.
  const blend=THREE.MathUtils.smoothstep(p.elapsed,0,.16);
  if(first&&blend<1)for(const [b,r]of first){b.position.lerpVectors(r.p,b.position,blend);b.quaternion.slerpQuaternions(r.q,b.quaternion,blend);}
  model.updateWorldMatrix(true,true);
 }
 return {begin,apply,reset};
}
