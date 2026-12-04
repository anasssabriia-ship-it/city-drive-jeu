import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import * as THREE from 'three';
import {retexture} from '../../src/retexture.js';
THREE.TextureLoader.prototype.load = (url) => {const t = new THREE.Texture(); t.name=url; return t;};
const base='render-backups/esplanade_hassan2_20261030/';
const source=JSON.parse(await readFile(base+'ground.json','utf8'));
const main=await readFile('src/main.js','utf8');
const layout=JSON.parse(await readFile('assets/textures/esplanade_hassan2/layout.json','utf8'));
const lines=main.split('\n').filter(l=>l.includes('zones: [MOSQUE_PAVING]'));
assert.equal(lines.length,3);
const rules=lines.map(line=>Function('MOSQUE_PAVING','return ({'+line.trim().replace(/^\{\s*/,'').replace(/\},?$/,'')+'})')(layout));
const report={selectedTriangles:0,selectedAreaM2:0,unchangedMeshes:0,checkedUVs:0,meshes:[]};
const render=[];
for(const data of source.meshes) {
  const mesh=new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(data.triangles,3)),new THREE.MeshStandardMaterial());
  mesh.name=data.name;mesh.updateMatrixWorld(true);
  const before=Array.from(mesh.geometry.attributes.position.array).sort((a,b)=>a-b);
  retexture(mesh,rules);
  const p=mesh.geometry.attributes.position,uv=mesh.geometry.attributes.uv,idx=mesh.geometry.index;
  assert.deepEqual(Array.from(p.array).sort((a,b)=>a-b),before,'no vertex moves');
  const mats=[].concat(mesh.material), groups=mesh.geometry.groups;
  let selected=0;
  const out={name:data.name,positions:Array.from(p.array),uv:uv?Array.from(uv.array):null,groups:[]};
  if(!groups.length)out.groups.push({texture:null,indices:Array.from({length:p.count},(_,i)=>i)});
  for(const group of groups) {
    const texture=mats[group.materialIndex]?.map?.name??null;
    const indices=Array.from({length:group.count},(_,i)=>idx.getX(group.start+i));
    out.groups.push({texture,indices});
    if(texture!==layout.texture)continue;
    assert.match(data.name,/sidewalks|areas_pedestrian|roads_pedestrian|paths|Terrain.*Terrain/);
    assert.doesNotMatch(data.name,/vegetation|buildings|roads_(?!pedestrian)/);
    for(let i=0;i<indices.length;i+=3) {
      selected++;
      const v=indices.slice(i,i+3).map(j=>new THREE.Vector3().fromBufferAttribute(p,j));
      report.selectedAreaM2+=new THREE.Vector3().crossVectors(v[1].clone().sub(v[0]),v[2].clone().sub(v[0])).length()/2;
    }
    for(const j of indices) {
      assert.ok(Math.abs(uv.getX(j)-p.getX(j)/512)<1e-6);
      assert.ok(Math.abs(uv.getY(j)-p.getZ(j)/512)<1e-6);
      report.checkedUVs++;
    }
  }
  if(selected){report.meshes.push({name:data.name,selected});report.selectedTriangles+=selected;}
  else report.unchangedMeshes++;
  render.push(out);
}
assert.ok(report.selectedAreaM2>50000,'the paving covers the forecourt');
assert.ok(report.selectedTriangles>1000);
await writeFile(base+'mapped_geometry.json',JSON.stringify(render));
await writeFile(base+'validation.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({...report,meshes:report.meshes.length},null,2));
