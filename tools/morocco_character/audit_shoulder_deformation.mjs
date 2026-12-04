import {writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {loadCharacter} from './shoulder_io.mjs';

const report={};
const percentile=(values,p)=>values.slice().sort((a,b)=>a-b)[Math.floor((values.length-1)*p)];
for(const label of ['before','candidate']){
 const {gltf:g}=await loadCharacter(new URL('./shoulders/'+label+'.glb',import.meta.url));
 g.scene.updateMatrixWorld(true);
 const meshes=[];g.scene.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o);});
 const samples=meshes.map(mesh=>{
  const pos=mesh.geometry.attributes.position,index=mesh.geometry.index,vertices=new Set(),edges=new Map();
  for(let i=0;i<pos.count;i++){
   const p=mesh.localToWorld(new THREE.Vector3().fromBufferAttribute(pos,i));
   if(p.y>1.24&&p.y<1.53&&Math.abs(p.x)>.1&&Math.abs(p.x)<.30)vertices.add(i);
  }
  for(let i=0;i<index.count;i+=3)for(let j=0;j<3;j++){
   const a=index.getX(i+j),b=index.getX(i+(j+1)%3);
   if(!vertices.has(a)||!vertices.has(b))continue;
   const length=new THREE.Vector3().fromBufferAttribute(pos,a).distanceTo(new THREE.Vector3().fromBufferAttribute(pos,b));
   if(length>.005)edges.set([Math.min(a,b),Math.max(a,b)].join(','),[a,b,length]);
  }
  return {mesh,vertices,edges:[...edges.values()]};
 });
 const clip=g.animations.find(c=>c.name==='Run'),m=new THREE.AnimationMixer(g.scene);m.clipAction(clip).play();
 const strain=[];
 for(let i=0;i<48;i++){
  m.setTime(i/48*clip.duration);g.scene.updateMatrixWorld(true);
  for(const {mesh,vertices,edges}of samples){
   mesh.skeleton.update();const posed=new Map([...vertices].map(i=>[i,mesh.getVertexPosition(i,new THREE.Vector3())]));
   for(const [a,b,length]of edges){const ratio=posed.get(a).distanceTo(posed.get(b))/length;strain.push(Math.max(ratio,1/ratio));}
  }
 }
 report[label]={edges:samples.reduce((s,p)=>s+p.edges.length,0),samples:strain.length,p50:percentile(strain,.5),p95:percentile(strain,.95),p99:percentile(strain,.99),max:strain.reduce((a,b)=>Math.max(a,b),0)};
}
await writeFile(new URL('./shoulders/deformation.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log(report);
