import * as THREE from 'three';
import {readFile,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {smoothBodyNormals} from '../../src/bodyNormals.js';
const raw=await readFile('assets/cars/bmw_m8.glb');const jsonLength=raw.readUInt32LE(12),gltf=JSON.parse(raw.subarray(20,20+jsonLength)),binary=raw.subarray(28+jsonLength);
const types={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
function accessor(i){const a=gltf.accessors[i],v=gltf.bufferViews[a.bufferView],size=types[a.type],bytes=a.componentType===5126||a.componentType===5125?4:2,offset=(v.byteOffset??0)+(a.byteOffset??0),stride=v.byteStride??size*bytes,values=[];for(let j=0;j<a.count;j++)for(let k=0;k<size;k++){const n=offset+j*stride+k*bytes;values.push(a.componentType===5126?binary.readFloatLE(n):a.componentType===5125?binary.readUInt32LE(n):binary.readUInt16LE(n));}return {values,size};}
const primitive=gltf.meshes.flatMap(m=>m.primitives).find(p=>gltf.materials[p.material].name==='Material'),geometry=new THREE.BufferGeometry();
for(const [name,key] of [['position','POSITION'],['normal','NORMAL'],['uv','TEXCOORD_0']]){const a=accessor(primitive.attributes[key]);geometry.setAttribute(name,new THREE.Float32BufferAttribute(a.values,a.size));}
geometry.setIndex(accessor(primitive.indices).values);const t=performance.now(),fixed=smoothBodyNormals(geometry),elapsed=performance.now()-t,a=geometry.toNonIndexed(),b=fixed.toNonIndexed();
assert.deepEqual(a.attributes.position.array,b.attributes.position.array);assert.deepEqual(a.attributes.uv.array,b.attributes.uv.array);
let angle=0,changed=0;const n=new THREE.Vector3(),m=new THREE.Vector3();for(let i=0;i<a.attributes.normal.count;i++){n.fromBufferAttribute(a.attributes.normal,i).normalize();m.fromBufferAttribute(b.attributes.normal,i).normalize();const d=Math.acos(THREE.MathUtils.clamp(n.dot(m),-1,1))*180/Math.PI;angle+=d;if(d>.1)changed++;}
const report={source:'assets/cars/bmw_m8.glb',paintMaterial:'Material',triangles:a.attributes.position.count/3,trianglesUnchanged:true,positionsExactlyPreserved:true,uvsExactlyPreserved:true,meanNormalChangeDegrees:angle/a.attributes.normal.count,changedCornerNormals:changed,processingMilliseconds:elapsed,originalVertices:geometry.attributes.position.count,repairedVertices:fixed.attributes.position.count,scope:'Paint mesh buffers only, before model-space normalization; no FPS measurement.'};await writeFile('render-backups/graphics_deep_20261109/bmw-normal-audit.json',JSON.stringify(report,null,2));console.log(report);
