import * as THREE from 'three';
import { triangleIndices } from './meshUtils.js';

// Temporary XZ index built during tile preparation, not a second collision BVH.
// Interpolate the actual roadway height; the bottom of a curb is below it.
function* roadHeightSteps(meshes, cellSize = 32) {
  const cells = new Map();
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3(), normal = new THREE.Vector3();
  let triangles = 0, references = 0;
  for (const mesh of meshes) {
    if (!mesh.visible) continue;
    const pos = mesh.geometry.attributes.position, idx = triangleIndices(mesh.geometry);
    for (let i = 0; i < idx.length; i += 3) {
      if (i % 384 === 0) yield;
      a.fromBufferAttribute(pos, idx[i]).applyMatrix4(mesh.matrixWorld);
      b.fromBufferAttribute(pos, idx[i+1]).applyMatrix4(mesh.matrixWorld);
      c.fromBufferAttribute(pos, idx[i+2]).applyMatrix4(mesh.matrixWorld);
      normal.crossVectors(ab.subVectors(b,a), ac.subVectors(c,a));
      const det = ab.x*ac.z-ac.x*ab.z;
      if (Math.abs(det) < 1e-9 || Math.abs(normal.y) < normal.length()*.7) continue;
      const t = [a.x,a.z,a.y,ab.x,ab.z,ab.y,ac.x,ac.z,ac.y,1/det];
      triangles++;
      for (let x = Math.floor(Math.min(a.x,b.x,c.x)/cellSize); x <= Math.floor(Math.max(a.x,b.x,c.x)/cellSize); x++) {
        for (let z = Math.floor(Math.min(a.z,b.z,c.z)/cellSize); z <= Math.floor(Math.max(a.z,b.z,c.z)/cellSize); z++) {
          const key = `${x},${z}`;
          if (!cells.has(key)) cells.set(key, []);
          cells.get(key).push(t);
          if (++references % 512 === 0) yield;
        }
      }
    }
  }
  return {
    triangles,
    height(x, z, ceiling = Infinity) {
      let height = null;
      for (const t of cells.get(`${Math.floor(x/cellSize)},${Math.floor(z/cellSize)}`) ?? []) {
        const dx=x-t[0], dz=z-t[1];
        const u=(dx*t[7]-t[6]*dz)*t[9], v=(t[3]*dz-dx*t[4])*t[9];
        if (u < -1e-6 || v < -1e-6 || u+v > 1+1e-6) continue;
        const y=t[2]+u*t[5]+v*t[8];
        if (y <= ceiling && (height === null || y > height)) height=y;
      }
      return height;
    },
  };
}

function finish(steps) {
  let result;
  do { result=steps.next(); } while (!result.done);
  return result.value;
}

export function roadHeightSampler(meshes, cellSize = 32) { return finish(roadHeightSteps(meshes,cellSize)); }

// Geometry only: canvas textures and permanent instancing pools stay in props.
function* curbSteps(meshes, roadMeshes, random) {
  const dust = [], grates = [];
  const stats = { edges: 0, reversed: 0, unsupported: 0, roadTriangles: 0 };
  if (!meshes.length) return { dust, grates, stats };
  const roads = yield* roadHeightSteps(roadMeshes); stats.roadTriangles = roads.triangles;
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3(), n = new THREE.Vector3();
  const mid = new THREE.Vector3(), point = new THREE.Vector3(), scale = new THREE.Vector3();
  const rot = new THREE.Quaternion(), up = new THREE.Vector3(0,1,0);
  let next = random()*25;
  for (const mesh of meshes) {
    const pos=mesh.geometry.attributes.position, idx=triangleIndices(mesh.geometry);
    for (let i=0;i<idx.length;i+=3) {
      if (i % 384 === 0) yield;
      a.fromBufferAttribute(pos,idx[i]).applyMatrix4(mesh.matrixWorld);
      b.fromBufferAttribute(pos,idx[i+1]).applyMatrix4(mesh.matrixWorld);
      c.fromBufferAttribute(pos,idx[i+2]).applyMatrix4(mesh.matrixWorld);
      n.crossVectors(ab.subVectors(b,a),ac.subVectors(c,a)).normalize();
      if (Math.abs(n.y)>.3) continue;
      const lo=Math.min(a.y,b.y,c.y), hi=Math.max(a.y,b.y,c.y);
      if (hi-lo>.4 || hi-lo<.04) continue;
      const foot=[a,b,c].filter((v)=>v.y<lo+.03);
      if (foot.length!==2) continue;
      let [p,q]=foot;
      if (p.x>q.x || p.x===q.x && p.z>q.z) [p,q]=[q,p];
      const len=Math.hypot(p.x-q.x,p.z-q.z);
      if (len<.2) continue;
      stats.edges++;
      n.y=0; n.normalize(); mid.addVectors(p,q).multiplyScalar(.5);
      // Winding from the source mesh can face either side. Require a road on
      // the chosen side and never put iron/dust onto lawns, holes or footways.
      const height=(x,z)=>{
        const y=roads.height(x,z,hi-.025);
        return y!==null && y>=lo-.08 ? y : null;
      };
      if (height(mid.x+n.x*.3,mid.z+n.z*.3)===null) {
        n.negate();
        if (height(mid.x+n.x*.3,mid.z+n.z*.3)===null) { stats.unsupported++; continue; }
        stats.reversed++;
      }
      rot.setFromAxisAngle(up,Math.atan2(n.x,n.z));
      const tx=(q.x-p.x)/len,tz=(q.z-p.z)/len;
      // Reject a decal crossing a gap or a step. All corners and the middle
      // must rest on nearly coplanar roadway; no floating rectangular strips.
      const supported=(cx,cz,length,width,offset)=>{
        let low=Infinity,high=-Infinity;
        for (const along of [-length*.49,0,length*.49]) for (const side of [-width*.47,0,width*.47]) {
          const y=height(cx+tx*along+n.x*(offset+side),cz+tz*along+n.z*(offset+side));
          if (y===null) return null;
          low=Math.min(low,y);high=Math.max(high,y);
        }
        return high-low<=.006 ? high : null;
      };
      const dy=supported(mid.x,mid.z,len,.6,.3);
      if (dy!==null) {
        point.set(mid.x+n.x*.3,dy+.003,mid.z+n.z*.3);
        dust.push(new THREE.Matrix4().compose(point,rot,scale.set(len,1,1)));
      }
      next-=len;
      if (next<0 && len>1.5) {
        next=18+random()*14;
        point.lerpVectors(p,q,.3+random()*.4);
        const y=supported(point.x,point.z,.9,.42,.26);
        if (y!==null) {
          point.set(point.x+n.x*.26,y+.006,point.z+n.z*.26);
          grates.push(new THREE.Matrix4().compose(point,rot,scale.set(1,1,1)));
        }
      }
    }
  }
  return { dust, grates, stats };
}

export function curbDetailMatrices(meshes, roadMeshes, random) { return finish(curbSteps(meshes,roadMeshes,random)); }

export async function curbDetailMatricesAsync(meshes, roadMeshes, random, { sliceMs = 4 } = {}) {
  const steps=curbSteps(meshes,roadMeshes,random);
  let start=performance.now(),yields=0,maxSliceMs=0,mainThreadMs=0;
  for (;;) {
    const result=steps.next(),now=performance.now(),elapsed=now-start;
    if (result.done) {
      mainThreadMs+=elapsed; maxSliceMs=Math.max(maxSliceMs,elapsed);
      Object.assign(result.value.stats,{yields,maxSliceMs,mainThreadMs});
      return result.value;
    }
    if (elapsed<sliceMs) continue;
    mainThreadMs+=elapsed; maxSliceMs=Math.max(maxSliceMs,elapsed); yields++;
    if (globalThis.scheduler?.yield) await globalThis.scheduler.yield();
    else await new Promise((resolve)=>setTimeout(resolve,0));
    start=performance.now();
  }
}
