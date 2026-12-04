import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import * as THREE from 'three';

// Exercise the private geometry-only routine without importing browser-only
// city furniture/audio modules. All clipping calculations are the real source.
const source=await readFile(new URL('../src/city.js',import.meta.url),'utf8');
const start=source.indexOf('async function cutHoles(');
const end=source.indexOf('\nexport const SHADOW_LAYER',start);
assert.ok(start>=0&&end>start);
const cutHoles=Function('THREE','zoneBounds','return ('+source.slice(start,end).trim()+')')(THREE,p=>{
  const x=p.map(v=>v[0]),z=p.map(v=>v[1]);return [Math.min(...x),Math.max(...x),Math.min(...z),Math.max(...z)];
});
const rectangle=(x,z,size=1)=>[[x,z],[x+size,z],[x+size,z+size],[x,z+size]];
function mesh(points){
  const g=new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(points.flat(),3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(points.flatMap(p=>[p[0]/100,p[2]/100]),2));
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial());m.updateMatrixWorld(true);return m;
}
function area(m){
  const p=m.geometry.attributes.position,a=new THREE.Vector3(),b=a.clone(),c=a.clone();let total=0;
  for(let i=0;i<p.count;i+=3){a.fromBufferAttribute(p,i);b.fromBufferAttribute(p,i+1);c.fromBufferAttribute(p,i+2);total+=b.sub(a).cross(c.sub(a)).length()/2}
  return total;
}
function assertUV(m){
  const {position:p,uv}=m.geometry.attributes;
  for(let i=0;i<p.count;i++){
    assert.ok(Math.abs(uv.getX(i)-p.getX(i)/100)<1e-6);
    assert.ok(Math.abs(uv.getY(i)-p.getZ(i)/100)<1e-6);
  }
}

test('one large triangle crossing many cuts gives animation many opportunities to run',async()=>{
  const m=mesh([[0,5,0],[0,5,100],[100,5,0]]),cuts=[];
  for(let z=0;z<10;z++)for(let x=0;x<10;x++)cuts.push(rectangle(2+x*4,2+z*4));
  let checkpoints=0;
  await cutHoles(m,cuts,async()=>{checkpoints++});
  assert.ok(checkpoints>=25,`Only ${checkpoints} checkpoints for 100 cut polygons`);
  assert.ok(Math.abs(area(m)-4900)<.02);assertUV(m);
  assert.ok([...m.geometry.attributes.position.array].every(Number.isFinite));
});

test('reusing clipping records never overwrites output from a previous triangle',async()=>{
  const m=mesh([[0,5,0],[0,5,20],[20,5,0],[30,9,0],[30,9,20],[50,9,0]]);
  const original=m.geometry.attributes.position.array.slice();
  await cutHoles(m,[rectangle(2,2),rectangle(32,2)],async()=>{});
  assert.ok(Math.abs(area(m)-398)<.002);assertUV(m);
  const p=m.geometry.attributes.position;
  for(let i=0;i<p.count;i++)assert.equal(p.getY(i),p.getX(i)<25?5:9);
  // A transformed source stays in local space while cuts use world coordinates.
  const shifted=mesh(Array.from({length:6},(_,i)=>Array.from(original.slice(i*3,i*3+3))));
  shifted.position.set(100,0,-50);shifted.updateMatrixWorld(true);
  await cutHoles(shifted,[rectangle(102,-48),rectangle(132,-48)],async()=>{});
  assert.deepEqual(shifted.geometry.attributes.position.array,m.geometry.attributes.position.array);
  assertUV(shifted);
});

test('a mesh outside every cut retains its original geometry',async()=>{
  const m=mesh([[0,1,0],[0,1,10],[10,1,0]]),original=m.geometry;
  await cutHoles(m,[rectangle(100,100)],async()=>assert.fail('No work should be scheduled'));
  assert.equal(m.geometry,original);
});
