import * as THREE from 'three';
import {writeFile,readFile} from 'node:fs/promises';
import {buildFacadeRelief} from '../../src/facadeRelief.js';
import {cpuModule} from '../../tests/helpers/cpu-modules.mjs';
const out='render-backups/graphics_relief_20261109';
globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({createLinearGradient:()=>({addColorStop(){}}),measureText:()=>({width:0})},{get:(t,k)=>t[k]??(()=>{})})})};
THREE.TextureLoader.prototype.load=()=>new THREE.Texture();
const before=await cpuModule(out+'/src/props.js'),after=await import('../../src/props.js');
const colors={wall:'#f4f1ea',trim:'#e2ddd2',glass:'#3d5360'};
const wall=new THREE.Mesh(new THREE.PlaneGeometry(12,12).translate(6,10.2,0),new THREE.MeshStandardMaterial({color:colors.wall}));
wall.material.userData.facadeRelief={family:'paint',trim:colors.trim};wall.updateMatrixWorld(true);
const helper=(name,points)=>{const m=new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(points,3)),new THREE.MeshStandardMaterial());m.name=name;m.geometry.computeVertexNormals();m.updateMatrixWorld(true);return m};
const curb=helper('sidewalks',[0,.018,2,12,.018,2,12,.2,2,0,.018,2,12,.2,2,0,.2,2]);
const road=helper('roads_primary',[-2,.048,-2,-2,.048,2,14,.048,2,-2,.048,-2,14,.048,2,14,.048,-2]);
const bands=helper('buildings',[0,0,0,12,0,0,12,4.2,0,0,0,0,12,4.2,0,0,4.2,0,0,4.2,0,12,4.2,0,12,16.2,0,0,4.2,0,12,16.2,0,0,16.2,0]);
const result={colors,modes:{}};
function serialize(root){const list=[];root.updateMatrixWorld(true);root.traverse(o=>{if(!o.isMesh)return;const g=o.geometry,index=g.index?.array??Array.from({length:g.attributes.position.count},(_,i)=>i),mat=o.material;for(let j=0;j<(o.isInstancedMesh?o.count:1);j++){const m=new THREE.Matrix4();if(o.isInstancedMesh)o.getMatrixAt(j,m);const transform=o.matrixWorld.clone().multiply(m);list.push({name:o.name,vertices:Array.from({length:g.attributes.position.count},(_,i)=>new THREE.Vector3().fromBufferAttribute(g.attributes.position,i).applyMatrix4(transform).toArray()),triangles:Array.from(index),color:mat.color.toArray()});}});return list;}
for(const [mode,lib] of [['before',before],['after',after]]){
 const parent=new THREE.Group();lib.buildFacadeBands(parent,[bands]);await lib.buildCurbDetails(parent,[curb],[road]);
 if(mode==='after')await buildFacadeRelief(parent,[wall]);
 result.modes[mode]=serialize(parent);if(mode==='after')result.budget=parent.userData.facadeRelief;
}
await writeFile(out+'/geometry-review.json',JSON.stringify(result));
console.log(result.budget);
