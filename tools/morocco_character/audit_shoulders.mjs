import {writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {findRigBones} from '../../src/retarget.js';
import {loadCharacter} from './shoulder_io.mjs';

export function armMetrics(bones,side){
 const pos=k=>bones[k].getWorldPosition(new THREE.Vector3());
 const inv=bones.chest.getWorldQuaternion(new THREE.Quaternion()).invert();
 const clavicle=pos(side+'Arm').sub(pos(side+'Shoulder')).applyQuaternion(inv);
 const upper=pos(side+'Fore').sub(pos(side+'Arm')).normalize().applyQuaternion(inv);
 const lower=pos(side+'Hand').sub(pos(side+'Fore')).normalize().applyQuaternion(inv);
 const deg=THREE.MathUtils.radToDeg,s=side==='l'?1:-1;
 return {elevation:deg(Math.atan2(clavicle.y,Math.abs(clavicle.x))),outward:deg(Math.atan2(s*upper.x,-upper.y)),swing:deg(Math.atan2(upper.z,-upper.y)),elbow:deg(Math.acos(THREE.MathUtils.clamp(upper.dot(lower),-1,1))),lateral:upper.x*s};
}
const report={};
for(const [label,path,clipName]of [
 [process.argv[2]?'candidate':'before',process.argv[2]??new URL('./shoulders/before.glb',import.meta.url),'Run'],
 ['donor','/home/videtics/Téléchargements/neymar_runing.glb','mixamo.com'],
]){
 const {gltf:g}=await loadCharacter(path),bones=findRigBones(g.scene),clip=g.animations.find(c=>c.name===clipName),m=new THREE.AnimationMixer(g.scene);
 g.scene.updateMatrixWorld(true);const rest={l:armMetrics(bones,'l'),r:armMetrics(bones,'r')};
 m.clipAction(clip).play();const frames=[];
 for(let i=0;i<32;i++){
  m.setTime(i/32*clip.duration);g.scene.updateMatrixWorld(true);
  frames.push({phase:i/32,l:armMetrics(bones,'l'),r:armMetrics(bones,'r')});
 }
 report[label]={duration:clip.duration,rest,frames};
 console.log(label,'rest',rest);
 for(const side of ['l','r'])for(const key of Object.keys(rest.l))console.log(side,key,Math.min(...frames.map(f=>f[side][key])).toFixed(2),Math.max(...frames.map(f=>f[side][key])).toFixed(2));
}
await writeFile(new URL('./shoulders/arm-audit'+(process.argv[2]?'-candidate':'-before')+'.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
