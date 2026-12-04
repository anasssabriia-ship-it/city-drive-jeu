import * as THREE from 'three';

// A two-link solve with a hinge plane, not two independent shortest rotations.
// Keeping both bone frames in the same bend plane avoids forearm/thigh twists
// that can leave joint positions correct while tearing a linearly skinned mesh.
export function createLimbPose(upper,lower,end,restPole=new THREE.Vector3(0,0,1),maxBend=THREE.MathUtils.degToRad(145)){
 upper.updateWorldMatrix(true,true);
 const parent=upper.parent,parentRest=parent.getWorldQuaternion(new THREE.Quaternion()).invert();
 const a=upper.getWorldPosition(new THREE.Vector3()),b=lower.getWorldPosition(new THREE.Vector3()),c=end.getWorldPosition(new THREE.Vector3());
 const first=b.clone().sub(a).normalize().applyQuaternion(parentRest),second=c.clone().sub(b).normalize().applyQuaternion(parentRest);
 const normal=new THREE.Vector3().crossVectors(first,second);
 const anatomicalNormal=new THREE.Vector3().crossVectors(restPole.clone().applyQuaternion(parentRest),first);
 if(normal.lengthSq()<1e-6)normal.copy(anatomicalNormal);
 if(normal.dot(anatomicalNormal)<0)normal.negate();normal.normalize();
 const upperRest=parentRest.clone().multiply(upper.getWorldQuaternion(new THREE.Quaternion()));
 const lowerRest=parentRest.clone().multiply(lower.getWorldQuaternion(new THREE.Quaternion()));
 const frame=(direction,n)=>new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(direction,n.clone().cross(direction).normalize(),n));
 const firstFrame=frame(first,normal).invert(),secondFrame=frame(second,normal).invert();
 const l1=a.distanceTo(b),l2=b.distanceTo(c),parentQ=new THREE.Quaternion();
 const origin=new THREE.Vector3(),axis=new THREE.Vector3(),pole=new THREE.Vector3(),joint=new THREE.Vector3(),targetPoint=new THREE.Vector3(),previousNormal=normal.clone();
 const solve=(targetWorld,poleWorld,maxPlaneTurn=Infinity)=>{
  parent.updateWorldMatrix(true,true);parent.getWorldQuaternion(parentQ);const inverse=parentQ.clone().invert();
  upper.getWorldPosition(origin);axis.subVectors(targetWorld,origin).applyQuaternion(inverse);
  const raw=axis.length();if(raw<1e-6)return false;
  axis.multiplyScalar(1/raw);const d=THREE.MathUtils.clamp(raw,Math.max(Math.abs(l1-l2)+.003,Math.sqrt(l1*l1+l2*l2+2*l1*l2*Math.cos(maxBend))),l1+l2-.003);
  pole.copy(poleWorld).applyQuaternion(inverse).addScaledVector(axis,-poleWorld.clone().applyQuaternion(inverse).dot(axis));
  if(pole.lengthSq()<1e-5)pole.crossVectors(previousNormal,axis);
  const poleStrength=THREE.MathUtils.smoothstep(pole.length(),.2,.55);
  pole.normalize();
  // Parallel transport the previous hinge plane. A pole can cross the reach
  // axis when pulling the inner door; choosing its opposite hemisphere there
  // would otherwise roll the upper arm by 180 degrees in a single frame.
  const transported=previousNormal.clone().addScaledVector(axis,-previousNormal.dot(axis)).normalize();
  if(!Number.isFinite(maxPlaneTurn)&&new THREE.Vector3().crossVectors(pole,axis).dot(transported)<0)pole.negate();
  // Near collinearity the requested plane is ill-defined. Keep the transported
  // plane there rather than amplifying a tiny contact movement into a twist.
  pole.lerpVectors(new THREE.Vector3().crossVectors(axis,transported).normalize(),pole.clone(),poleStrength).normalize();
  // Limit rotation of the bend plane rather than the solved joint angles:
  // the foot keeps its exact contact while the knee turns smoothly.
  if(Number.isFinite(maxPlaneTurn)){
   const wanted=new THREE.Vector3().crossVectors(pole,axis).normalize();
   const angle=Math.atan2(axis.dot(new THREE.Vector3().crossVectors(transported,wanted)),THREE.MathUtils.clamp(transported.dot(wanted),-1,1));
   const n=transported.clone().applyAxisAngle(axis,THREE.MathUtils.clamp(angle,-maxPlaneTurn,maxPlaneTurn));pole.crossVectors(axis,n).normalize();
  }
  const along=(l1*l1+d*d-l2*l2)/(2*d),height=Math.sqrt(Math.max(0,l1*l1-along*along));
  joint.copy(axis).multiplyScalar(along).addScaledVector(pole,height);targetPoint.copy(axis).multiplyScalar(d);
  const up=joint.clone().normalize(),down=targetPoint.clone().sub(joint).normalize(),n=new THREE.Vector3().crossVectors(up,down).normalize();
  if(n.lengthSq()<.5)n.copy(previousNormal);previousNormal.copy(n);
  const uq=frame(up,n).multiply(firstFrame).multiply(upperRest),lq=frame(down,n).multiply(secondFrame).multiply(lowerRest);
  upper.quaternion.copy(uq);lower.quaternion.copy(uq.clone().invert().multiply(lq));upper.updateWorldMatrix(false,true);
  return true;
 };
 solve.reset=()=>previousNormal.copy(normal);
 return solve;
}
