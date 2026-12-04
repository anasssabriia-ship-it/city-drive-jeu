// Parse installed GLBs with the game's real loader; validate paint geometry and resource counts.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const dir='render-backups/road_markings_20261110/';
const files=JSON.parse(await readFile(dir+'installed.json','utf8')).map(r=>'assets/casablanca_tiles/'+r.file);
const corniche=JSON.parse(await readFile(dir+'corniche.json','utf8'));
files.push(...corniche.map(r=>r.file));
// This checks real geometry/material parsing in Node. Pillow/Blender handle
// the unchanged embedded images; no bitmap/GPU decoding is claimed here.
globalThis.self=globalThis;
globalThis.ProgressEvent ??= class {constructor(type, props){this.type=type;Object.assign(this,props)}};
const originalLoad=THREE.TextureLoader.prototype.load;
THREE.TextureLoader.prototype.load=function(url,onLoad){
  const texture=new THREE.Texture();queueMicrotask(()=>onLoad?.(texture));return texture;
};
let triangles=0,meshes=0;
for(const path of files){
  const buffer=await readFile(path);
  const gltf=await new GLTFLoader().parseAsync(buffer.buffer.slice(buffer.byteOffset,buffer.byteOffset+buffer.byteLength),'');
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(o=>{
    if(!o.isMesh)return;
    if(o.name.startsWith('markings_')){
      meshes++;const p=o.geometry.attributes.position,index=o.geometry.index;
      assert.ok(p&&index,path);assert.ok([...p.array].every(Number.isFinite),path);
      for(let i=0;i<index.count;i++)assert.ok(index.getX(i)<p.count,path);
      triangles+=index.count/3;
      assert.ok(o.material,path);
    }
    o.geometry.dispose();for(const m of [].concat(o.material))m.dispose();
  });
}
THREE.TextureLoader.prototype.load=originalLoad;
const report={files:files.length,paintMeshes:meshes,paintTriangles:triangles,
  parsedWith:'Three.js GLTFLoader 0.160.0',gpuRenderingMeasured:false};
await writeFile(dir+'loader-validation.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));
