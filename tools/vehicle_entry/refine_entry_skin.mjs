import {loadCharacter,saveCharacter} from '../morocco_character/shoulder_io.mjs';
import * as T from 'three';
import {writeFile} from 'node:fs/promises';
const dir=new URL('./deformation_fix/',import.meta.url);
const {gltf:g,json,binary}=await loadCharacter(new URL('before.glb',dir));g.scene.updateMatrixWorld(true);
let mesh;g.scene.traverse(o=>{if(o.isSkinnedMesh)mesh=o});
const geometry=mesh.geometry,p=geometry.attributes.position,ids=geometry.attributes.skinIndex,w=geometry.attributes.skinWeight,indices=geometry.index;
// Weld UV seams for weight diffusion only. Surface positions, UVs and triangles
// stay byte-identical; no Euclidean bridge between an arm and the shirt.
const groups=[],lookup=new Map(),vertexGroup=[];
for(let i=0;i<p.count;i++){
 const point=new T.Vector3().fromBufferAttribute(p,i),key=point.toArray().map(v=>Math.round(v*100000)).join(',');let j=lookup.get(key);
 if(j===undefined){j=groups.length;lookup.set(key,j);groups.push({point,vertices:[],neighbors:new Set(),weights:new Float64Array(mesh.skeleton.bones.length)});}
 vertexGroup[i]=j;const group=groups[j];group.vertices.push(i);for(let k=0;k<4;k++)group.weights[ids.getComponent(i,k)]+=w.getComponent(i,k);
}
for(const group of groups)for(let k=0;k<group.weights.length;k++)group.weights[k]/=group.vertices.length;
for(let i=0;i<indices.count;i+=3)for(let k=0;k<3;k++){const a=vertexGroup[indices.getX(i+k)],b=vertexGroup[indices.getX(i+(k+1)%3)];if(a!==b){groups[a].neighbors.add(b);groups[b].neighbors.add(a);}}
const fade=(v,a,b,c,d)=>T.MathUtils.smoothstep(v,a,b)*(1-T.MathUtils.smoothstep(v,c,d));
function mask({point:{x,y}}){x=Math.abs(x);return Math.max(
 fade(y,.79,.87,1.01,1.08)*(1-T.MathUtils.smoothstep(x,.21,.25)),
 fade(y,1.20,1.29,1.46,1.51)*T.MathUtils.smoothstep(x,.10,.18),
 fade(y,1.03,1.08,1.19,1.23)*T.MathUtils.smoothstep(x,.18,.22),
 fade(y,.40,.46,.59,.66)
 );}
// Compact, topological diffusion: remove isolated weight jumps around joints,
// retain hands, face, footwear and the rigid centres of the body segments.
for(let pass=0;pass<10;pass++){
 const next=groups.map(group=>{
  const amount=.55*mask(group);if(!amount)return group.weights;
  const average=new Float64Array(group.weights.length);let sum=0;
  for(const neighbor of group.neighbors){const other=groups[neighbor],distance=group.point.distanceTo(other.point),factor=Math.exp(-distance*distance/(2*.025*.025));sum+=factor;for(let k=0;k<average.length;k++)average[k]+=other.weights[k]*factor;}
  if(!sum)return group.weights;for(let k=0;k<average.length;k++)average[k]=group.weights[k]*(1-amount)+average[k]/sum*amount;return average;
 });groups.forEach((group,i)=>group.weights=next[i]);
}
let changed=0;
for(const group of groups){if(!mask(group))continue;const top=Array.from(group.weights,(value,id)=>({value,id})).sort((a,b)=>b.value-a.value).slice(0,4),sum=top.reduce((n,e)=>n+e.value,0);
 for(const i of group.vertices){for(let k=0;k<4;k++){ids.setComponent(i,k,top[k].id);w.setComponent(i,k,top[k].value/sum);}changed++;}
}
function writeAttribute(accessorId,array){const a=json.accessors[accessorId],view=json.bufferViews[a.bufferView],offset=(view.byteOffset??0)+(a.byteOffset??0);Buffer.from(array.buffer,array.byteOffset,array.byteLength).copy(binary,offset);}
const primitive=json.meshes.find(m=>m.primitives[0].attributes.JOINTS_0!==undefined).primitives[0];writeAttribute(primitive.attributes.JOINTS_0,ids.array);writeAttribute(primitive.attributes.WEIGHTS_0,w.array);
await saveCharacter(new URL('candidate.glb',dir),json,binary);await writeFile(new URL('skin.json',dir),JSON.stringify({changedVertices:changed,totalVertices:p.count,passes:10,sourceBytes:(await loadCharacter(new URL('before.glb',dir))).data.length},null,2)+'\n');console.log({changed,total:p.count});
