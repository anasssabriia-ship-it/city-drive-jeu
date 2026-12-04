import {readFile,writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
globalThis.ProgressEvent??=class ProgressEvent{};
const file=process.argv[2]??'tools/morocco_character/refinement/motion.glb';
const b=await readFile(file),n=b.readUInt32LE(12),json=JSON.parse(b.subarray(20,20+n));
json.buffers[0].uri='data:application/octet-stream;base64,'+b.subarray(28+n).toString('base64');
json.materials=json.materials.map(()=>({}));delete json.images;delete json.textures;
const g=await new GLTFLoader().parseAsync(JSON.stringify(json),'');
const report={};
for(const name of ['Walk','Run']){
 const clip=g.animations.find(a=>a.name===name),m=new THREE.AnimationMixer(g.scene);m.clipAction(clip).play();
 const frames=[];
 for(let i=0;i<16;i++){
  m.setTime(i/16*clip.duration);g.scene.updateMatrixWorld(true);
  const p=k=>g.scene.getObjectByName(k).getWorldPosition(new THREE.Vector3());
  const h=p('Hips'),lf=p('LeftFoot'),rf=p('RightFoot');
  frames.push([i,...[h.y,lf.y,rf.y,lf.z-h.z,rf.z-h.z].map(n=>+n.toFixed(3))]);
 }
 report[name]={duration:clip.duration,columns:['phase/16','hipY','leftY','rightY','leftZ','rightZ'],frames};m.stopAllAction();
}
await writeFile('tools/morocco_character/refinement/kinematics.json',JSON.stringify(report,null,2));
console.log(report);
