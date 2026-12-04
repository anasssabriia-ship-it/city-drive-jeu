import * as T from 'three';

// Inspect the actual deformed surface, including seam-adjacent triangles.
// Ignore sub-3mm rest edges when measuring ratios to avoid numerical noise.
export function createSkinProbe(mesh){
 const p=mesh.geometry.attributes.position,index=mesh.geometry.index,edges=new Map();
 for(let t=0;t<index.count;t+=3)for(let k=0;k<3;k++){
  const a=index.getX(t+k),b=index.getX(t+(k+1)%3),pa=new T.Vector3().fromBufferAttribute(p,a),pb=new T.Vector3().fromBufferAttribute(p,b),length=pa.distanceTo(pb);
  if(length<.003)continue;const mid=pa.clone().add(pb).multiplyScalar(.5);
  const region=mid.y<.25?'feet':mid.y<.65?'knees':mid.y<1.02&&Math.abs(mid.x)<.20?'pelvis':mid.y>1.27&&Math.abs(mid.x)>.13?'shoulders':Math.abs(mid.x)<.16?'torso':'arms';
  edges.set([Math.min(a,b),Math.max(a,b)].join(','),{a,b,length,region,at:mid.toArray()});
 }
 const posed=Array.from({length:p.count},()=>new T.Vector3());
 return ()=>{
  mesh.skeleton.update();for(let i=0;i<p.count;i++)mesh.getVertexPosition(i,posed[i]);
  const regions={},spikes=[];let maxStretch=0;
  for(const e of edges.values()){
   const length=posed[e.a].distanceTo(posed[e.b]),ratio=length/e.length;
   (regions[e.region]??=[]).push(ratio);maxStretch=Math.max(maxStretch,ratio);
   if(length>.08&&ratio>5)spikes.push({...e,ratio,posedLength:length});
  }
  return {regions,spikes,maxStretch};
 };
}
export function percentiles(values){values.sort((a,b)=>a-b);return {p01:values[Math.floor(values.length*.01)],p99:values[Math.floor(values.length*.99)],max:values.at(-1)};}
