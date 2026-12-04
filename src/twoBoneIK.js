import * as THREE from 'three';

// Analytic rigid two-link solve. The pole gives the knee/elbow bend direction.
// Bone lengths and scale are preserved; impossible targets are softly limited.
const A=new THREE.Vector3(),B=new THREE.Vector3(),C=new THREE.Vector3(),D=new THREE.Vector3();
const axis=new THREE.Vector3(),polePlane=new THREE.Vector3(),knee=new THREE.Vector3();
const q=new THREE.Quaternion(),parentQ=new THREE.Quaternion();
export function solveTwoBone(upper,lower,end,target,pole){
 upper.updateWorldMatrix(true,true);
 upper.getWorldPosition(A);lower.getWorldPosition(B);end.getWorldPosition(C);
 const l1=A.distanceTo(B),l2=B.distanceTo(C);
 if(l1<1e-6||l2<1e-6)return false;
 axis.subVectors(target,A);let d=axis.length();
 if(d<1e-6)return false;
 axis.multiplyScalar(1/d);d=THREE.MathUtils.clamp(d,Math.abs(l1-l2)+1e-5,l1+l2-1e-5);
 polePlane.copy(pole).addScaledVector(axis,-pole.dot(axis));
 if(polePlane.lengthSq()<1e-8){polePlane.set(Math.abs(axis.y)>.8?1:0,Math.abs(axis.y)>.8?0:1,0);polePlane.addScaledVector(axis,-polePlane.dot(axis));}
 polePlane.normalize();
 const along=(l1*l1+d*d-l2*l2)/(2*d),height=Math.sqrt(Math.max(0,l1*l1-along*along));
 knee.copy(A).addScaledVector(axis,along).addScaledVector(polePlane,height);
 const turn=(bone,from,to)=>{
  q.setFromUnitVectors(from.normalize(),to.normalize());
  bone.getWorldQuaternion(parentQ);q.multiply(parentQ);
  if(bone.parent)bone.parent.getWorldQuaternion(parentQ).invert();else parentQ.identity();
  bone.quaternion.copy(parentQ.multiply(q)).normalize();
  bone.updateWorldMatrix(false,true);
 };
 turn(upper,B.sub(A),D.copy(knee).sub(A));
 lower.getWorldPosition(B);end.getWorldPosition(C);
 const limited=D.copy(A).addScaledVector(axis,d);
 turn(lower,C.sub(B),limited.sub(B));
 return true;
}
