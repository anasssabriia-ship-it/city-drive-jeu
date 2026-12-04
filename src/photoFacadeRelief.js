import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {triangleIndices} from './meshUtils.js';
import {pointAt} from './facadeProjection.js';

// A finite set of pixel-measured openings, with the SAME photograph mapped
// continuously over their extruded surrounds. No inferred dark-pixel windows.
const pool=new WeakMap();
export const facadeFrame=()=>new Promise(resolve=>globalThis.document?.hidden||typeof requestAnimationFrame!=='function'
 ?(globalThis.scheduler?.yield?globalThis.scheduler.yield().then(resolve):setTimeout(resolve,0))
 :requestAnimationFrame(()=>setTimeout(resolve,0)));
function surround(material,layout,rect,flipU=false) {
 let cache=pool.get(material);if(!cache){const shared=material.clone();shared.userData={shared:true};cache={models:new Map(),material:shared};pool.set(material,cache);}
 const models=cache.models;
 const key=rect.join(',')+':'+flipU;if(models.has(key))return models.get(key);
 const [su,sv]=layout.size,[u0,v0,u1,v1]=rect;
 const w=(u1-u0)*su,h=(v1-v0)*sv,b=.065,depth=.10;
 const box=(x,y,z,a,c,d)=>new THREE.BoxGeometry(a,c,d).translate(x,y,z);
 const geometry=mergeGeometries([
  box(-w/2-b/2,0,depth/2,b,h+2*b,depth),box(w/2+b/2,0,depth/2,b,h+2*b,depth),
  box(0,h/2+b/2,depth/2,w,b,depth),box(0,-h/2-b/2,.07,w+2*b,b,.14),
 ]);
 const p=geometry.attributes.position,uv=geometry.attributes.uv;
 for(let i=0;i<p.count;i++)uv.setXY(i,(u0+u1)/2+(flipU?-1:1)*p.getX(i)/su,(v0+v1)/2+p.getY(i)/sv);
 const mat=cache.material;
 // Cloning retains the authored maps/factors; world weather hooks expect
 // uninstanced fxSeed data, so surrounds use the authored material directly.
 const result={photo:true,geometry,material:mat,w,h,b,centerU:(u0+u1)/2,centerV:(v0+v1)/2,su,sv};models.set(key,result);return result;
}
function* steps(meshes,{max=192,maxHeight=16}={}) {
 const groups=new Map();let visited=0;
 for(const mesh of meshes){
  if(!mesh.visible)continue;
  const g=mesh.geometry,p=g.attributes.position,uv=g.attributes.uv,seed=g.attributes.fxSeed;if(!p||!uv)continue;
  const idx=triangleIndices(g),materials=[].concat(mesh.material);
  for(const slot of g.groups.length?g.groups:[{start:0,count:idx.length,materialIndex:0}]){
   const mat=materials[slot.materialIndex],layout=mat?.userData.photoRelief;if(!layout)continue;
   for(let i=slot.start;i<slot.start+slot.count;i+=3){
    if(visited++%64===0)yield;
    const ids=[idx[i],idx[i+1],idx[i+2]],pts=ids.map(j=>new THREE.Vector3().fromBufferAttribute(p,j).applyMatrix4(mesh.matrixWorld));
    const n=new THREE.Vector3().crossVectors(pts[1].clone().sub(pts[0]),pts[2].clone().sub(pts[0])).normalize();
    if(Math.abs(n.y)>.02||n.lengthSq()<.9||Math.min(...pts.map(v=>v.y))>maxHeight)continue;
    const key=[mat.uuid,...n.toArray().map(v=>v.toFixed(3)),n.dot(pts[0]).toFixed(2),seed?.getX(ids[0])??0].join(':');
    if(!groups.has(key))groups.set(key,{mat,layout,n,triangles:[]});
    groups.get(key).triangles.push({p:pts,uv:ids.map(j=>new THREE.Vector2().fromBufferAttribute(uv,j))});
   }
  }
 }
 const batches=new Map();let count=0,attempts=0;
 for(const {mat,layout,n,triangles} of groups.values()){
  yield;
  const coords=triangles.flatMap(t=>t.uv),u0=Math.floor(Math.min(...coords.map(v=>v.x))),u1=Math.ceil(Math.max(...coords.map(v=>v.x))),v0=Math.floor(Math.min(...coords.map(v=>v.y))),v1=Math.ceil(Math.max(...coords.map(v=>v.y)));
  if((u1-u0)*(v1-v0)>1024)continue;
  for(const rect of layout.rects){
   let m=surround(mat,layout,rect);
   for(let j=v0;j<v1&&count<max;j++)for(let i=u0;i<u1&&count<max;i++){
    if(attempts++%16===0)yield;
    const u=i+m.centerU,v=j+m.centerV,center=pointAt(new THREE.Vector2(u,v),triangles);
    if(!center||center.y-m.h/2<.10||center.y+m.h/2+m.b>maxHeight)continue;
    const dx=(m.w/2+m.b)/m.su,dy=(m.h/2+m.b)/m.sv;
    if(![-1,1].every(x=>[-1,1].every(y=>pointAt(new THREE.Vector2(u+x*dx,v+y*dy),triangles))))continue;
    // Local +X must follow increasing U (the generic quaternion may mirror
    // a facade facing -Z). Derive the wall basis from the actual UV field.
    const right=pointAt(new THREE.Vector2(u+.0001,v),triangles);if(!right)continue;
    const x=right.sub(center).normalize(),up=new THREE.Vector3(0,1,0);
    const basis=new THREE.Matrix4().makeBasis(x,up,n);
    if(basis.determinant()<0){m=surround(mat,layout,rect,true);x.negate();basis.makeBasis(x,up,n);}
    const rot=new THREE.Quaternion().setFromRotationMatrix(basis);
    const matrix=new THREE.Matrix4().compose(center.addScaledVector(n,.008),rot,new THREE.Vector3(1,1,1));
    if(!batches.has(m))batches.set(m,[]);batches.get(m).push(matrix);count++;
   }
  }
 }
 return {batches,count};
}
export function photoPlacements(meshes,options={}){const s=steps(meshes,options);let n;do{n=s.next()}while(!n.done);return n.value;}
export async function photoPlacementsAsync(meshes,options={}){
 const s=steps(meshes,options);let n,t=performance.now();
 do{n=s.next();if(!n.done&&performance.now()-t>=(options.sliceMs??4)){await facadeFrame();t=performance.now()}}while(!n.done);
 return n.value;
}
