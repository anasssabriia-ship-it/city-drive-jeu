// Export actual material hooks on a small fixture for the surfaceless GLES diagnostic.
import * as THREE from 'three';
import {readFile,writeFile} from 'node:fs/promises';
import {cpuModule} from '../../tests/helpers/cpu-modules.mjs';
import {retexture} from '../../src/retexture.js';
const out='render-backups/graphics_budget_20261109';
const oldFx=(await readFile(out+'/src/surfaceFx.js','utf8')).replace("'three'",JSON.stringify(import.meta.resolve('three')));
const before=await cpuModule(out+'/src/retexture.js',{imports:{'./surfaceFx.js':oldFx}});
THREE.TextureLoader.prototype.load=url=>{const t=new THREE.Texture();t.name=url;return t};
// Use the existing GLES diagnostic's simplified material wrapper; no renderer emulation.
const prior=await readFile('tools/validate_urban_surfaces.mjs','utf8');
const shader=Function('THREE',prior.slice(prior.indexOf('function shader('),prior.indexOf('function exportMesh('))+';return shader;')(THREE);
const geometry={before:[],after:[]},shaders={};
const asphalt={match:/roads_/,texture:'assets/textures/road/asphalt.jpg',size:[16.2,8.1],worldSpace:true,textureBand:[.3,.7],roughness:.85,fx:'wet',ground:'street',pbr:{normal:.8,detail:'asphalt026c',repeat:[8,4]}};
const paint={match:/markings_/,color:'#f0f0ea',roughness:.7,layer:5};
const curb={match:/sidewalks/,texture:'assets/textures/sidewalk/curb_grey.jpg',size:[3,.15],pbr:{normal:.4}};
function quad(name,a,b,c,d){const g=new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute([...a,...b,...c,...a,...c,...d],3));g.computeVertexNormals();const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial());m.name=name;m.updateMatrixWorld(true);return m;}
for(const mode of ['before','after']) {
 const lib=mode==='before'?before:{retexture};
 const meshes=[quad('roads_primary',[-20,0,0],[-20,0,8],[100,0,8],[100,0,0]),quad('sidewalks',[-20,0,8],[-20,.15,8],[100,.15,8],[100,0,8])];
 for(let x=-20;x<100;x+=8)meshes.push(quad('markings_white',[x,.004,3.95],[x,.004,4.08],[x+3,.004,4.08],[x+3,.004,3.95]));
 for(const z of [.2,7.7])meshes.push(quad('markings_white',[-20,.004,z],[-20,.004,z+.12],[100,.004,z+.12],[100,.004,z]));
 for(const mesh of meshes){
  lib.retexture(mesh,[asphalt,{...paint,...(mode==='after'?{wear:'paint'}:{})},{...curb,...(mode==='after'?{wear:'curb'}:{})}]);
  const material=mesh.material[0],key=mode+':'+mesh.name;if(!shaders[key])shaders[key]=shader(material);
  const g=mesh.geometry,index=g.index?.array??Array.from({length:g.attributes.position.count},(_,i)=>i),attributes={position:[],normal:[],uv:[]};
  for(const i of index){attributes.position.push(...new THREE.Vector3().fromBufferAttribute(g.attributes.position,i));attributes.normal.push(...new THREE.Vector3().fromBufferAttribute(g.attributes.normal,i));attributes.uv.push(g.attributes.uv.getX(i),g.attributes.uv.getY(i));}
  geometry[mode].push({shader:key,texture:material.map?.name??'solid',color:material.color.toArray(),attributes});
 }
}
await writeFile(out+'/surface-shaders.json',JSON.stringify(shaders));await writeFile(out+'/surface-geometry.json',JSON.stringify(geometry));
