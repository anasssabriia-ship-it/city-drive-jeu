import * as THREE from 'three';

// Smooth triangulation within curved body panels, retaining hard creases.
// Positions/UVs/triangle order are unchanged; exact-position neighbours only
// (no welding across panel gaps). Run once for explicitly identified paint.
export function smoothBodyNormals(geometry,crease=Math.PI/4){
 const g=geometry.index?geometry.toNonIndexed():geometry.clone(),p=g.attributes.position;
 const neighbours=new Map(),faces=[],key=i=>`${Math.round(p.getX(i)*1e5)},${Math.round(p.getY(i)*1e5)},${Math.round(p.getZ(i)*1e5)}`;
 for(let i=0;i<p.count;i+=3){
  const a=new THREE.Vector3().fromBufferAttribute(p,i),b=new THREE.Vector3().fromBufferAttribute(p,i+1),c=new THREE.Vector3().fromBufferAttribute(p,i+2);
  const area=new THREE.Vector3().crossVectors(b.sub(a),c.sub(a)),normal=area.clone().normalize();faces.push(normal);
  for(let j=i;j<i+3;j++){const k=key(j);if(!neighbours.has(k))neighbours.set(k,[]);neighbours.get(k).push({normal,area});}
 }
 const normals=new Float32Array(p.count*3),threshold=Math.cos(crease);
 for(let i=0;i<p.count;i++){
  const normal=new THREE.Vector3(),face=faces[Math.floor(i/3)];
  for(const f of neighbours.get(key(i)))if(face.dot(f.normal)>=threshold)normal.add(f.area);
  if(normal.lengthSq()<1e-20)normal.copy(face);
  normal.normalize().toArray(normals,i*3);
 }
 g.setAttribute('normal',new THREE.Float32BufferAttribute(normals,3));
 // Sequential indices retain the loader's indexed-island contract without
 // quantizing/welding any original position or UV value.
 g.setIndex(Array.from({length:p.count},(_,i)=>i));return g;
}
