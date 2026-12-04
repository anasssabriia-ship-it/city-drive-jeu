import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import * as THREE from 'three';
import { retexture, setStreets } from '../src/retexture.js';
import { roadHeightSampler, curbDetailMatrices, curbDetailMatricesAsync } from '../src/curbDetails.js';
import { WorldCollider } from '../src/collision.js';
import { triangleIndices } from '../src/meshUtils.js';

THREE.TextureLoader.prototype.load = () => new THREE.Texture();
const sidewalk = { match: /sidewalks/, texture: 'paving_grey.jpg', size: [3,3.09], worldSpace: true, upward: true,
  fx: 'wet', ground: 'plain', pbr: { normal: .7, detail: 'concrete034', repeat: [1.5,3] },
  wall: { texture: 'curb_grey.jpg', size: [3,.15] } };
function mesh(points, name = 'sidewalks') {
  const m = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(points.flat(2),3)), new THREE.MeshStandardMaterial());
  m.name=name; m.updateMatrixWorld(true); return m;
}
function uvAt(m,x,z) {
  const p=m.geometry.attributes.position, uv=m.geometry.attributes.uv, out=[];
  for(let i=0;i<p.count;i++) {
    const v=new THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(m.matrixWorld);
    if(Math.abs(v.x-x)<1e-5 && Math.abs(v.z-z)<1e-5) out.push([uv.getX(i),uv.getY(i)]);
  }
  assert.ok(out.length); return out;
}
function near(a,b,epsilon=1e-5) { a.forEach((v,i)=>assert.ok(Math.abs(v-b[i])<epsilon,`${a} != ${b}`)); }
function quad(x0,x1,z0,z1,y=.048) {
  return mesh([[[x0,y,z0],[x0,y,z1],[x1,y,z1]],[[x0,y,z0],[x1,y,z1],[x1,y,z0]]],'roads_primary');
}
function curb(reverse=false) {
  const points=[[[0,.018,0],[8,.018,0],[8,.2,0]],[[0,.018,0],[8,.2,0],[0,.2,0]]];
  if(reverse) points.forEach((t)=>t.reverse());
  return mesh(points);
}
const random=()=>.1;

test('sidewalk joints keep one scale and UV field across a turn, intersection and translated tile',()=>{
  setStreets({nodes:[[0,0],[200,0],[400,100],[200,200]],edges:[
    [0,1,80,0,0,0,0,200,0],[1,2,140,0,0,200,0,400,100],[1,3,60,0,0,200,0,200,200]]});
  const a=[20,.2,3],b=[24,.2,4];
  const m=mesh([[a,[5,.2,1],b],[a,b,[38,.2,8]],[a,[21,.2,18],b]]);
  retexture(m,[sidewalk]);
  for(const uv of uvAt(m,20,3)) near(uv,[20/3,3/3.09]);
  for(const uv of uvAt(m,24,4)) near(uv,[24/3,4/3.09]);
  const tile=mesh([[[0,.2,3],[4,.2,4],[10,.2,10]]]);
  tile.position.x=20; tile.updateMatrixWorld(true); retexture(tile,[sidewalk]);
  near(uvAt(tile,20,3)[0],uvAt(m,20,3)[0]);
  // A point inside a triangle on one tile meets a vertex on the next.
  const whole=mesh([[[0,.2,0],[20,.2,20],[20,.2,0]]]); retexture(whole,[sidewalk]);
  const split=mesh([[[10,.2,10],[20,.2,20],[20,.2,0]]]); retexture(split,[sidewalk]);
  near(uvAt(split,10,10)[0],uvAt(whole,0,0)[0].map((v,i)=>(v+uvAt(whole,20,20)[0][i])/2));
});

test('sidewalk, footway and terrain share the same texture phase while curb faces keep their height scale',()=>{
  const floor=quad(0,8,0,3,.2); floor.name='sidewalks'; retexture(floor,[sidewalk]);
  const path=quad(0,8,0,3,.2);path.name='paths';
  retexture(path,[{...sidewalk,match:/paths/,worldSpace:undefined}]);
  near(uvAt(floor,8,3)[0],uvAt(path,8,3)[0]);
  near(floor.material[0].normalMap.repeat.toArray(),[1.5,3]);
  const wall=curb();retexture(wall,[sidewalk]);
  const pos=wall.geometry.attributes.position,u=wall.geometry.attributes.uv;
  const low=[],high=[];
  for(let i=0;i<pos.count;i++) (pos.getY(i)<.1?low:high).push(u.getY(i));
  assert.ok(Math.abs((high[0]-low[0])-(.2-.018)/.15)<1e-5);
});

test('the actual game enables continuous sidewalk mapping and preserves the existing asphalt rule',async()=>{
  const main=await readFile(new URL('../src/main.js',import.meta.url),'utf8');
  const line=main.split('\n').find((l)=>l.includes('match: /sidewalks/'));
  assert.match(line,/worldSpace: true/);assert.doesNotMatch(line,/fromCurb: true/);
  assert.match(main,/worldSpace: true, textureBand: \[0\.3, 0\.7\]/);
});

test('the road sampler interpolates slopes, respects transforms, cell boundaries and ceilings',()=>{
  const road=quad(-40,40,-40,40,.048);
  const p=road.geometry.attributes.position;
  for(let i=0;i<p.count;i++) p.setY(i,.048+p.getX(i)*.001);
  road.position.set(-5,2,7);road.updateMatrixWorld(true);
  const hidden=quad(-100,100,-100,100,50);hidden.visible=false;
  const sampler=roadHeightSampler([road,hidden]);
  near([sampler.height(-37,7)],[2.016]);
  near([sampler.height(27,7)],[2.08]);
  assert.equal(sampler.height(100,100),null);assert.equal(sampler.height(0,0,1),null);
  assert.equal(sampler.triangles,2);
});

test('grates and dust rest above the actual road, rather than below it at the curb foot',()=>{
  const out=curbDetailMatrices([curb()],[quad(-1,9,-3,0)],random);
  assert.equal(out.dust.length,1);assert.equal(out.grates.length,1);
  near([out.dust[0].elements[13]],[.051]);near([out.grates[0].elements[13]],[.054]);
  assert.ok(out.dust[0].elements[14]<0);assert.ok(out.grates[0].elements[14]<0);
});

test('reversed source winding still places details on the roadway side',()=>{
  const roads=[quad(-1,9,-3,0)];
  const a=curbDetailMatrices([curb()],roads,random),b=curbDetailMatrices([curb(true)],roads,random);
  assert.equal(a.grates.length,1);assert.equal(b.grates.length,1);
  near(a.grates[0].elements,b.grates[0].elements);
  near(a.dust[0].elements,b.dust[0].elements);
  assert.notEqual(a.stats.reversed,b.stats.reversed);
});

test('decals are rejected over missing road, narrow support, gaps or an incompatible step',()=>{
  for(const roads of [[],[quad(-1,9,-.15,0)],
    [quad(-1,2,-3,0),quad(6,9,-3,0)],
    [quad(-1,3,-3,0,.048),quad(3,9,-3,0,.12)],
    [quad(-1,9,-3,0,2)]]) {
    const out=curbDetailMatrices([curb()],roads,random);
    assert.equal(out.dust.length,0);assert.equal(out.grates.length,0);
  }
});

test('cooperative preparation yields without changing positions or putting details in the scene early',async()=>{
  const meshes=[curb()],roads=[quad(-1,9,-3,0)];
  const sync=curbDetailMatrices(meshes,roads,random),prior=globalThis.scheduler;
  let yields=0;
  globalThis.scheduler={yield:async()=>{yields++;}};
  try {
    const async=await curbDetailMatricesAsync(meshes,roads,random,{sliceMs:0});
    assert.ok(yields>0);assert.equal(async.stats.yields,yields);
    assert.deepEqual(async.dust.map(m=>m.toArray()),sync.dust.map(m=>m.toArray()));
    assert.deepEqual(async.grates.map(m=>m.toArray()),sync.grates.map(m=>m.toArray()));
    assert.equal(meshes[0].parent,null);assert.equal(roads[0].parent,null);
  } finally {globalThis.scheduler=prior;}
});

test('reversed sidewalk tops become visible from above while retaining height, edge walls and vertex data',()=>{
  const m=mesh([[[0,.2,0],[4,.2,0],[0,.2,4]],[[0,.018,0],[4,.018,0],[4,.2,0]]]);
  const data=new Uint8Array([10,20,30,40,50,60]);
  m.geometry.setAttribute('color',new THREE.Uint8BufferAttribute(data,1,true));
  const before=m.geometry.attributes.position.array.slice();
  retexture(m,[sidewalk]);
  const caster=new THREE.Raycaster(new THREE.Vector3(1,2,1),new THREE.Vector3(0,-1,0));
  const hits=caster.intersectObject(m);
  assert.ok(hits.length);near([hits[0].point.y],[.2]);assert.ok(hits[0].face.normal.y>.99);
  assert.deepEqual([...m.geometry.attributes.color.array],[10,30,20,40,50,60]);
  assert.deepEqual([...m.geometry.attributes.position.array.slice(9)],[...before.slice(9)]);
  const g=m.geometry.index?m.geometry.toNonIndexed():m.geometry.clone();
  const collider=new WorldCollider(g);
  near([collider.groundHeight(1,2,1,0)],[.2]);
  const shader={uniforms:{},vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader};
  m.material[0].onBeforeCompile(shader,{});
  assert.match(shader.fragmentShader,/fxDamp/);assert.equal(m.material[0].side,THREE.FrontSide);
});

test('orientation repair preserves interleaved normalized attributes and leaves geometry coordinates unchanged',()=>{
  const interleaved=new THREE.InterleavedBuffer(new Float32Array([0,.2,0,.1, 4,.2,0,.4, 0,.2,4,.8]),4);
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.InterleavedBufferAttribute(interleaved,3,0));
  g.setAttribute('custom',new THREE.InterleavedBufferAttribute(interleaved,1,3));
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial());m.name='sidewalks';m.updateMatrixWorld(true);
  retexture(m,[sidewalk]);
  const p=m.geometry.attributes.position,a=m.geometry.attributes.custom;
  near([p.getX(1),p.getZ(1),a.getX(1)],[0,4,.8]);
  near([p.getX(2),p.getZ(2),a.getX(2)],[4,0,.4]);
  const idx=triangleIndices(m.geometry),u=new THREE.Vector3().fromBufferAttribute(p,idx[0]),v=new THREE.Vector3().fromBufferAttribute(p,idx[1]),w=new THREE.Vector3().fromBufferAttribute(p,idx[2]);
  assert.ok(new THREE.Vector3().crossVectors(v.sub(u),w.sub(u)).y>0);
});
