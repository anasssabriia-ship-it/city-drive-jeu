import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import * as THREE from 'three';
import {triangleIndices} from '../src/meshUtils.js';

const source=await readFile(new URL('../src/city.js',import.meta.url),'utf8');
const start=source.indexOf('function* worldTriangleSteps('),end=source.indexOf('\nasync function worldSoups(',start);
assert.ok(start>=0&&end>start);
const worldSteps=Function('THREE','triangleIndices','return ('+source.slice(start,end).trim()+')')(THREE,triangleIndices);
function flatten(mesh){
  const iterator=worldSteps(mesh);let value,checkpoints=0;
  do {value=iterator.next();if(!value.done)checkpoints++}while(!value.done);
  return {positions:value.value,checkpoints};
}

test('world-space collision positions retain indexed order and all transforms',()=>{
  const geometry=new THREE.BoxGeometry(2,3,4,4,4,4);
  const mesh=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial());
  mesh.position.set(-1432,3,450);mesh.rotation.set(.2,.7,-.3);mesh.scale.set(-2,.8,3);mesh.updateMatrixWorld(true);
  const expected=geometry.clone().applyMatrix4(mesh.matrixWorld).toNonIndexed().attributes.position.array;
  const {positions}=flatten(mesh);assert.deepEqual(positions,expected);
});

test('large nonindexed collision geometry has multiple preparation checkpoints',()=>{
  const array=new Float32Array(27000);
  for(let i=0;i<array.length;i++)array[i]=(i%79)/7;
  const mesh=new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position',new THREE.BufferAttribute(array,3)));
  mesh.updateMatrixWorld(true);
  const result=flatten(mesh);assert.deepEqual(result.positions,array);assert.ok(result.checkpoints>1);
  assert.equal(mesh.geometry.attributes.position.array,array);
});
