import * as THREE from 'three';
import {solveTwoBone} from './twoBoneIK.js';

// Ground contacts for the baked character. Two short analytic solves; no raycast.
export function createFootPlant(model,root,metadata){
 const entries=['l','r'].map((side,i)=>{
  const prefix=i?'Right':'Left';
  return {side,upper:model.getObjectByName(prefix+'UpLeg'),lower:model.getObjectByName(prefix+'Leg'),foot:model.getObjectByName(prefix+'Foot'),points:metadata.soleSupports[side].map(p=>new THREE.Vector3(...p)),anchor:new THREE.Vector3(),weight:0,contact:false};
 });
 const p=new THREE.Vector3(),goal=new THREE.Vector3(),hip=new THREE.Vector3(),knee=new THREE.Vector3(),footPos=new THREE.Vector3(),pole=new THREE.Vector3(),origin=new THREE.Vector3(),lastOrigin=new THREE.Vector3(),footQ=new THREE.Quaternion(),rootQ=new THREE.Quaternion();
 let initialized=false,lean=0,lastHeading=0;
 function reset(){for(const e of entries){e.contact=false;e.weight=0;}initialized=false;lean=0;}
 function apply(dt,{phase,running,speed,onGround,moving,groundWorld}){
  root.updateWorldMatrix(true,true);root.getWorldPosition(origin);root.getWorldQuaternion(rootQ);
  const forward=pole.set(0,0,1).applyQuaternion(rootQ),heading=Math.atan2(forward.x,forward.z);
  if(!initialized||origin.distanceToSquared(lastOrigin)>2.25){for(const e of entries){e.contact=false;e.weight=0;}lastHeading=heading;initialized=true;}
  if(Math.abs(origin.y-lastOrigin.y)>.15)for(const e of entries){e.contact=false;e.weight=0;}
  const turn=Math.atan2(Math.sin(heading-lastHeading),Math.cos(heading-lastHeading))/Math.max(dt,.001);
  const targetLean=onGround?THREE.MathUtils.clamp(-turn*speed*.012,-.065,.065):0;
  lean+=(targetLean-lean)*(1-Math.exp(-10*dt));
  const roll=(name,amount)=>{const bone=model.getObjectByName(name);if(bone)bone.quaternion.multiply(footQ.setFromAxisAngle(p.set(0,0,1),amount));};
  roll('Hips',lean*.35);roll('Chest',lean*.65);roll('Head',-lean*.6);
  model.updateWorldMatrix(true,true);
  const stance=THREE.MathUtils.lerp(metadata.walk.stance,metadata.run.stance,running);
  for(const e of entries){
   const f=(phase+(e.side==='r'?.5:0))%1,contact=onGround&&moving>.8&&speed>.2&&f<stance;
   e.foot.getWorldPosition(footPos);e.foot.getWorldQuaternion(footQ);
   let min=Infinity;for(const support of e.points)min=Math.min(min,p.copy(support).applyMatrix4(e.foot.matrixWorld).y);
   if(contact&&!e.contact){
    e.anchor.copy(footPos);e.weight=1;e.ground=origin.y;
    // Sample at touchdown, not every frame; preserve the existing ground API
    // and its bridge/step handling. Standalone previews use the root plane.
    if(groundWorld){const sampled=groundWorld.groundHeight(footPos.x,origin.y,footPos.z,.4);if(Number.isFinite(sampled)&&Math.abs(sampled-origin.y)<.45)e.ground=sampled;}
   }
   e.contact=contact;
   if(!contact)e.weight*=Math.exp(-42*dt);
   if(!onGround){e.weight=0;continue;}
   goal.copy(footPos);
   if(e.weight>.001){goal.x=THREE.MathUtils.lerp(goal.x,e.anchor.x,e.weight);goal.z=THREE.MathUtils.lerp(goal.z,e.anchor.z,e.weight);goal.y+=((e.ground??origin.y)+.002-min)*e.weight;}
   else if(min<origin.y)goal.y+=origin.y-min;
   e.upper.getWorldPosition(hip);e.lower.getWorldPosition(knee);
   const reach=hip.distanceTo(knee)+knee.distanceTo(footPos);
   if(goal.distanceTo(hip)>reach*.998){e.weight=0;e.contact=false;goal.copy(footPos);if(min<origin.y)goal.y+=origin.y-min;}
   solveTwoBone(e.upper,e.lower,e.foot,goal,pole);
   e.foot.quaternion.copy(e.lower.getWorldQuaternion(rootQ).invert().multiply(footQ));
   e.foot.updateWorldMatrix(false,true);
  }
  lastHeading=heading;lastOrigin.copy(origin);
 }
 return {apply,reset,state:()=>({leftLocked:entries[0].contact,rightLocked:entries[1].contact,lean})};
}
