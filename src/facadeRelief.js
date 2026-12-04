import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { triangleIndices, addChunkedInstances } from './meshUtils.js';
import { pointAt } from './facadeProjection.js';
import { photoPlacementsAsync, facadeFrame } from './photoFacadeRelief.js';

// Geometry follows the generated 512px / 12m facade atlas, including each
// building's UV phase. Photographed facades have no safe inferred layout.
const pool = new Map();
function model(style) {
  const key=JSON.stringify(style);
  if(pool.has(key))return pool.get(key);
  const tall=['paint','aged'].includes(style.family),wide=style.family==='concrete';
  const w=(wide?100:tall?54:60)*12/512,h=(tall?98:wide?62:80)*12/512;
  const border=5*12/512;
  const box=(x,y,z,a,b,c)=>new THREE.BoxGeometry(a,b,c).translate(x,y,z);
  const geometry=mergeGeometries([
    box(-w/2-border/2,0,.055,border,h+2*border,.11),
    box(w/2+border/2,0,.055,border,h+2*border,.11),
    box(0,h/2+border/2,.055,w,border,.11),
    box(0,-h/2-border/2,.055,w,border,.11),
    box(0,-h/2-7*12/512,.12,w+16*12/512,4*12/512,.25),
  ]);
  const material=new THREE.MeshStandardMaterial({color:style.trim,roughness:.78});
  material.userData.shared=true;
  const result={geometry,material,w,h,border,centerV:(128-(tall?14:24)-(tall?98:wide?62:80)/2)/512};
  pool.set(key,result);return result;
}
function* reliefSteps(meshes,{max=192,maxHeight=16}={}) {
  const groups=new Map();let visited=0;
  for(const mesh of meshes){
    if(!mesh.visible)continue;
    const g=mesh.geometry,p=g.attributes.position,uv=g.attributes.uv,seed=g.attributes.fxSeed;
    if(!p||!uv)continue;
    const idx=triangleIndices(g),materials=[].concat(mesh.material);
    for(const slot of g.groups.length?g.groups:[{start:0,count:idx.length,materialIndex:0}]){
      const mat=materials[slot.materialIndex],style=mat?.userData.facadeRelief;
      if(!style||style.family==='glass')continue;
      for(let i=slot.start;i<slot.start+slot.count;i+=3){
        if(visited++%64===0)yield;
        const ids=[idx[i],idx[i+1],idx[i+2]],pts=ids.map(j=>new THREE.Vector3().fromBufferAttribute(p,j).applyMatrix4(mesh.matrixWorld));
        const n=new THREE.Vector3().crossVectors(pts[1].clone().sub(pts[0]),pts[2].clone().sub(pts[0])).normalize();
        if(Math.abs(n.y)>.02||n.lengthSq()<.9||Math.min(...pts.map(v=>v.y))>maxHeight)continue;
        const key=[mat.uuid,...n.toArray().map(v=>v.toFixed(3)),n.dot(pts[0]).toFixed(2),seed?.getX(ids[0])??0].join(':');
        if(!groups.has(key))groups.set(key,{style,n,triangles:[]});
        groups.get(key).triangles.push({p:pts,uv:ids.map(j=>new THREE.Vector2().fromBufferAttribute(uv,j))});
      }
    }
  }
  const batches=new Map();let count=0,attempts=0;
  for(const {style,n,triangles} of groups.values()){
    yield;
    const m=model(style),coords=triangles.flatMap(t=>t.uv);
    const u0=Math.floor(Math.min(...coords.map(v=>v.x))*4),u1=Math.ceil(Math.max(...coords.map(v=>v.x))*4);
    const v0=Math.floor(Math.min(...coords.map(v=>v.y))*4),v1=Math.ceil(Math.max(...coords.map(v=>v.y))*4);
    // Bound malformed UVs as well as the total number of additions per tile.
    if((u1-u0)*(v1-v0)>4096)continue;
    for(let j=v0;j<v1&&count<max;j++)for(let i=u0;i<u1&&count<max;i++){
      if(attempts++%16===0)yield;
      const u=(i+.5)/4,v=j/4+m.centerV,center=pointAt(new THREE.Vector2(u,v),triangles);
      if(!center||center.y<4.3||center.y+m.h/2+.13>maxHeight)continue;
      const dx=(m.w/2+m.border)/12,dy=(m.h/2+m.border+.06)/12;
      // Entire surround must be supported by the original wall, including
      // across its triangulation diagonal; never bridge a roof/access gap.
      if(![-1,1].every(x=>[-1,1].every(y=>pointAt(new THREE.Vector2(u+x*dx,v+y*dy),triangles))))continue;
      const rot=new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,0,1),n);
      const matrix=new THREE.Matrix4().compose(center.addScaledVector(n,.012),rot,new THREE.Vector3(1,1,1));
      if(!batches.has(m))batches.set(m,[]);batches.get(m).push(matrix);count++;
    }
  }
  return {batches,count};
}
export function reliefPlacements(meshes,options={}) {
  const steps=reliefSteps(meshes,options);let next;
  do {next=steps.next();} while(!next.done);
  return next.value;
}
export async function reliefPlacementsAsync(meshes,options={}) {
  const steps=reliefSteps(meshes,options);let next,started=performance.now();
  do {
    next=steps.next();
    if(!next.done && performance.now()-started >= (options.sliceMs??4)) {
      await facadeFrame();
      started=performance.now();
    }
  } while(!next.done);
  return next.value;
}
export async function buildFacadeRelief(parent,meshes,options={}) {
  const photo=await photoPlacementsAsync(meshes,options);
  const procedural=await reliefPlacementsAsync(meshes,options);
  const batches=new Map([...photo.batches,...procedural.batches]);let draws=0,count=0,triangles=0;
  const cells=new Set(),maxBatches=options.maxBatches??8,photoCells=new Map();
  for(const [m,matrices] of batches){
    const selected=matrices.filter(matrix=>{
      if(count >= (options.max??192))return false;
      const key=`${m.material.uuid}:${Math.floor(matrix.elements[12]/96)},${Math.floor(matrix.elements[14]/96)}`;
      if(!cells.has(key)&&cells.size>=maxBatches)return false;
      cells.add(key);count++;return true;
    });
    triangles+=selected.length*(m.geometry.index?.count??m.geometry.attributes.position.count)/3;
    if(m.photo){
      for(const matrix of selected){
        const key=`${m.material.uuid}:${Math.floor(matrix.elements[12]/96)},${Math.floor(matrix.elements[14]/96)}`;
        if(!photoCells.has(key))photoCells.set(key,{material:m.material,geometries:[]});
        photoCells.get(key).geometries.push(m.geometry.clone().applyMatrix4(matrix));
      }
      continue;
    }
    const placed=addChunkedInstances(parent,m.geometry,m.material,selected,96,{castShadow:false,receiveShadow:true});
    const instances=new Set(placed.map(p=>p.inst));draws+=instances.size;
    for(const inst of instances){inst.name='facade_window_relief';inst.userData.detailDistance=95;inst.userData.detailShadow=false;}
    await new Promise(resolve=>setTimeout(resolve,0));
  }
  for(const {material,geometries} of photoCells.values()){
    const geometry=mergeGeometries(geometries);geometry.computeBoundingSphere();
    const mesh=new THREE.Mesh(geometry,material);mesh.name='photo_facade_relief';
    mesh.boundingSphere=geometry.boundingSphere.clone();mesh.castShadow=false;mesh.receiveShadow=true;
    Object.assign(mesh.userData,{chunk:true,noMerge:true,detailDistance:95,detailShadow:false});
    parent.add(mesh);draws++;
    for(const g of geometries)g.dispose();
    await new Promise(resolve=>setTimeout(resolve,0));
  }
  parent.userData.facadeRelief={windows:count,draws,triangles};
}
