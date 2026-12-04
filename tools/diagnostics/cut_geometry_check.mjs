// Exact before/candidate comparison on real streamed tiles and real runtime cut polygons.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const dir='render-backups/freeze_live_20261110/';
function extract(source){
  const a=source.indexOf('async function cutHoles('),b=source.indexOf('\nexport const SHADOW_LAYER',a);
  assert.ok(a>=0&&b>a);
  return Function('THREE','zoneBounds','return ('+source.slice(a,b).trim()+')')(THREE,p=>{
    const xs=p.map(v=>v[0]),zs=p.map(v=>v[1]);return [Math.min(...xs),Math.max(...xs),Math.min(...zs),Math.max(...zs)];
  });
}
const before=extract(await readFile(dir+'source_before/city.js','utf8'));
const candidate=extract(await readFile('src/city.js','utf8'));
const cuts=JSON.parse(await readFile(dir+'before_clean/cut-zones.json','utf8'));
const report=[];
globalThis.ProgressEvent ??= class {constructor(type,props){this.type=type;Object.assign(this,props)}};
for(const file of ['tile_-5_-1.glb','tile_-5_-2.glb','tile_-4_-1.glb']){
  const bytes=await readFile('assets/casablanca_tiles/'+file);
  const gltf=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  gltf.scene.updateMatrixWorld(true);const meshes=[];
  gltf.scene.traverse(o=>{if(o.isMesh&&!/buildings/.test(o.name))meshes.push(o)});
  for(const mesh of meshes){
    const versions=[];
    for(const cut of [before,candidate]){
      const m=mesh.clone();m.geometry=mesh.geometry.clone();m.matrixWorld.copy(mesh.matrixWorld);
      let checks=0,maxSliceMs=0,last=performance.now();const start=last;
      await cut(m,cuts,async()=>{checks++;const now=performance.now();maxSliceMs=Math.max(maxSliceMs,now-last);last=now});
      maxSliceMs=Math.max(maxSliceMs,performance.now()-last);
      versions.push({m,checks,maxSliceMs,ms:performance.now()-start});
    }
    const [a,b]=versions;
    assert.deepEqual(Object.keys(a.m.geometry.attributes),Object.keys(b.m.geometry.attributes),mesh.name);
    for(const k of Object.keys(a.m.geometry.attributes))assert.deepEqual(a.m.geometry.attributes[k].array,b.m.geometry.attributes[k].array,file+' '+mesh.name+' '+k);
    const row={file,name:mesh.name,verticesBefore:mesh.geometry.attributes.position.count,
      verticesAfter:b.m.geometry.attributes.position.count,
      before:{ms:a.ms,checks:a.checks,maxSliceMs:a.maxSliceMs},
      candidate:{ms:b.ms,checks:b.checks,maxSliceMs:b.maxSliceMs}};
    report.push(row);for(const v of versions)v.m.geometry.dispose();
    if(a.ms>20||b.ms>20)console.log(JSON.stringify(row));
  }
}
await writeFile(dir+'geometry-validation.json',JSON.stringify({exactAttributeArrays:true,meshes:report},null,2)+'\n');
console.log('All attributes identical on',report.length,'real tile meshes.');
