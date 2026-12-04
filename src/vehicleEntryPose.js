import * as THREE from 'three';
import {createLimbPose} from './limbPose.js';

export function createVehicleEntryPose(model){
 const names=['Hips','Spine','Chest','Neck','Head','LeftShoulder','RightShoulder','LeftArm','RightArm','LeftForeArm','RightForeArm','LeftHand','RightHand','LeftUpLeg','RightUpLeg','LeftLeg','RightLeg','LeftFoot','RightFoot'];
 const bones=Object.fromEntries(names.map(n=>[n,model.getObjectByName(n)]));
 if(Object.values(bones).some(b=>!b))return null;
 const rest=new Map(Object.values(bones).map(b=>[b,{p:b.position.clone(),q:b.quaternion.clone()}]));
 const solvers=Object.fromEntries(['Left','Right'].map(side=>[side,{leg:createLimbPose(bones[side+'UpLeg'],bones[side+'Leg'],bones[side+'Foot']),arm:createLimbPose(bones[side+'Arm'],bones[side+'ForeArm'],bones[side+'Hand'],new THREE.Vector3(0,0,-1))}]));
 let first=null,initialRoot=null,initialFeet=null,previous=null,lastElapsed=0;
 const q=new THREE.Quaternion(),rotation=new THREE.Quaternion(),point=new THREE.Vector3(),pole=new THREE.Vector3(),direction=new THREE.Vector3();
 const reset=()=>{for(const [b,r]of rest){b.position.copy(r.p);b.quaternion.copy(r.q);}};
 const begin=()=>{for(const s of Object.values(solvers)){s.leg.reset();s.arm.reset();}first=new Map([...rest.keys()].map(b=>[b,{p:b.position.clone(),q:b.quaternion.clone()}]));previous=new Map([...first].map(([b,r])=>[b,r.q.clone()]));lastElapsed=0;model.updateWorldMatrix(true,true);initialRoot=model.getWorldQuaternion(new THREE.Quaternion());initialFeet=Object.fromEntries(['Left','Right'].map(s=>[s,bones[s+'Foot'].getWorldQuaternion(new THREE.Quaternion())]));};
 function apply(dt,p){
  const step=Math.max(0,Math.min(.05,p.elapsed-lastElapsed));lastElapsed=p.elapsed;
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
  // Duck before the head enters the roof edge. Compute clearance from this
  // skeleton, so a low sports car cannot inherit a sedan's head trajectory.
  if(p.roof){
   const head=bones.Head.getWorldPosition(new THREE.Vector3()),inside=THREE.MathUtils.smoothstep(p.roof.edge.clone().sub(head).dot(p.roof.side),0,.15);
   const down=Math.max(0,head.y+.23+.025-p.roof.height)*inside;
   if(down>0){const hips=bones.Hips.getWorldPosition(new THREE.Vector3());hips.y-=down;bones.Hips.position.copy(bones.Hips.parent.worldToLocal(hips));model.updateWorldMatrix(true,true);}
  }
  model.getWorldQuaternion(q);pole.set(0,1,1).normalize().applyQuaternion(q);
  for(const side of ['Left','Right']){
   const upper=bones[side+'UpLeg'],lower=bones[side+'Leg'],foot=bones[side+'Foot'],goal=p.feet[side];
   const footWorld=initialFeet?model.getWorldQuaternion(new THREE.Quaternion()).multiply(initialRoot.clone().invert()).multiply(initialFeet[side]):foot.getWorldQuaternion(new THREE.Quaternion());
   if(p.footYawOffsets)footWorld.premultiply(rotation.setFromAxisAngle(point.set(0,1,0),p.footYawOffsets[side]));
   model.getWorldQuaternion(q);pole.set(side==='Left'?.18:-.18,.35,1).normalize().applyQuaternion(q);
   solvers[side].leg(goal,pole,7*step);
   foot.quaternion.copy(lower.getWorldQuaternion(q).invert().multiply(footWorld));foot.updateWorldMatrix(false,true);
   const arm=bones[side+'Arm'],fore=bones[side+'ForeArm'],hand=bones[side+'Hand'],target=p.hands[side];
   // Elbows stay outside the torso while the hands follow the handle/frame.
   model.getWorldQuaternion(q);direction.set(side==='Left'?.10:-.10,-.4,-1).normalize().applyQuaternion(q);
   solvers[side].arm(target,direction);
   hand.quaternion.copy(rest.get(hand).q);hand.updateWorldMatrix(false,true);
  }
  // Blend the final approach stride into the first contact with the handle.
  // slerpQuaternions copies its first argument into this: the target must not
  // alias this, otherwise every blended rotation stays at the approach pose.
  const blend=THREE.MathUtils.smoothstep(p.elapsed,0,.16);
  if(first&&blend<1)for(const [b,r]of first){b.position.lerpVectors(r.p,b.position,blend);b.quaternion.slerpQuaternions(r.q,b.quaternion.clone(),blend);}
  // Contact targets can pass close to a shoulder during the handover to the
  // inner armrest. Bound angular speed instead of snapping through a full fold.
  if(previous)for(const [b,last]of previous){if(/(?:UpLeg|Leg)$/.test(b.name)){last.copy(b.quaternion);continue;}last.rotateTowards(b.quaternion,10*step);b.quaternion.copy(last);}
  model.updateWorldMatrix(true,true);
 }
 return {begin,apply,reset};
}
