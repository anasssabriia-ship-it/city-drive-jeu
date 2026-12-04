import {test} from 'node:test';import assert from 'node:assert/strict';import {readFile} from 'node:fs/promises';import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {cornicheTreeKind,inCornicheVegetationZone,cornicheScatteredKind,CORNICHE_LINE} from '../src/cornicheVegetation.js';
import {loadCharacter} from '../tools/morocco_character/shoulder_io.mjs';
import {cpuModule} from './helpers/cpu-modules.mjs';

test('the replacement covers the whole authored route while retaining plants elsewhere',()=>{
 for(const [x,z]of CORNICHE_LINE)assert.ok(inCornicheVegetationZone(x,z));
 for(const [x,z]of [[0,0],[-2850,710],[-4505,1805]]){assert.equal(inCornicheVegetationZone(x,z),false);for(let i=0;i<19;i++)assert.equal(cornicheTreeKind('tree_'+i,x,z),'tree_'+i);}
});
test('only trees are removed; palms use the selected model and shrubs/hedges retain their kinds',()=>{
 for(const k of [0,4,5,16])assert.equal(cornicheTreeKind('tree_'+k,-3700,880),null);
 for(const k of [1,2,3,6,8,12,13,14,15])assert.equal(cornicheTreeKind('tree_'+k,-3700,880),'tree_17');
 assert.equal(cornicheTreeKind('tree_7',-3700,880),'tree_18');for(const k of [9,10,11])assert.equal(cornicheTreeKind('tree_'+k,-3700,880),'tree_'+k);
 assert.equal(cornicheScatteredKind('assets/plants/urban_tree.glb',-3700,880),'remove');assert.equal(cornicheScatteredKind('assets/plants/palm_tree_tall.glb',-3700,880),'palm');
});
test('the selected palm is the tallest source model, lightweight, rooted, and has three actual LODs',async()=>{
 const report=JSON.parse(await readFile(new URL('../render-backups/corniche_review_20261109/palm-report.json',import.meta.url))),{gltf:g,json,data}=await loadCharacter(new URL('../assets/plants/corniche_pack_tall.glb',import.meta.url));
 assert.equal(report.selected.name,'PALMLOW3');assert.equal(report.selected.height_m,Math.max(...report.measurements.map(r=>r.height_m)));assert.ok(data.length<2_000_000);
 const counts=[];g.scene.updateMatrixWorld(true);
 for(let i=0;i<3;i++){const root=g.scene.getObjectByName('lod'+i);assert.ok(root);let triangles=0;root.traverse(o=>{if(o.isMesh){triangles+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;assert.ok(o.geometry.attributes.uv);assert.ok([...o.geometry.attributes.position.array].every(Number.isFinite));}});counts.push(triangles);}
 assert.ok(counts[0]>counts[1]&&counts[1]>counts[2]);const box=new T.Box3().setFromObject(g.scene.getObjectByName('lod0'));assert.ok(Math.abs(box.min.y)<.03);assert.ok(Math.abs(box.max.y-box.min.y-report.selected.height_m)<.005);assert.ok(json.materials.some(m=>m.alphaMode==='MASK'&&m.alphaCutoff===.4));
});
test('scattered trees are removed/replaced inside the route and outside transforms are preserved exactly',async()=>{
 GLTFLoader.prototype.loadAsync=async function(url){const scene=new T.Group(),material=new T.MeshStandardMaterial();material.name=url;const mesh=new T.Mesh(new T.BoxGeometry(1,1,1).translate(0,.5,0),material);scene.add(mesh);return {scene};};
 const before=await cpuModule('render-backups/corniche_review_20261109/before_vegetation/src/vegetation.js'),after=await import('../src/vegetation.js');
 const meshes=[[-3700,880],[200,200]].map(([x,z])=>{const m=new T.Mesh(new T.PlaneGeometry(20,20).rotateX(-Math.PI/2));m.position.set(x,0,z);m.name='lawn';m.updateMatrixWorld(true);return m;});
 const config={match:/lawn/,density:1/12,max:80,plants:[{url:'assets/plants/urban_tree.glb',height:10},{url:'assets/plants/palm_tree_tall.glb',height:13}]};
 const oldGroup=new T.Group(),newGroup=new T.Group();await before.scatterPlants(oldGroup,meshes,config);await after.scatterPlants(newGroup,meshes,config);
 function placed(group){group.updateMatrixWorld(true);const out=[];group.traverse(o=>{if(!o.isInstancedMesh)return;for(let i=0;i<o.count;i++){const m=new T.Matrix4();o.getMatrixAt(i,m);m.premultiply(o.matrixWorld);out.push({name:o.material.name,matrix:m.toArray()});}});return out;}
 const old=placed(oldGroup),now=placed(newGroup),outside=list=>list.filter(o=>o.matrix[12]>0).sort((a,b)=>a.matrix[12]-b.matrix[12]);assert.deepEqual(outside(now),outside(old));
 const inside=now.filter(o=>o.matrix[12]<0);assert.ok(inside.length>5);assert.ok(inside.every(o=>o.name.endsWith('corniche_pack_tall.glb')));assert.ok(inside.length<old.filter(o=>o.matrix[12]<0).length);
});

test('placed-tree integration preserves outside instances and removes the resolved trees inside',async()=>{
 globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({createLinearGradient:()=>({addColorStop(){}}),measureText:()=>({width:0})},{get:(t,k)=>t[k]??(()=>{})})})};T.TextureLoader.prototype.load=()=>new T.Texture();
 const before=await cpuModule('render-backups/corniche_review_20261109/before_vegetation/src/props.js'),after=await import('../src/props.js');
 const list=[['ficus_free',-3700,0,880,0],['palm_la_free',-3710,0,880,.4],['palm_la_tall_free',-3720,0,880,.5],['pine_norfolk_free',-3730,0,880,0],['bush_ixora_free',-3740,0,880,0],['tree',-3750,0,880,0],['tree_free',-3760,0,880,0],['ficus_free',100,0,100,0],['palm_la_free',110,0,100,.4],['pine_norfolk_free',120,0,100,0],['tree',130,0,100,.1]];
 const a=new T.Group(),b=new T.Group();await before.buildStreetProps(a,list);await after.buildStreetProps(b,list);
 function plants(group){group.updateMatrixWorld(true);const rows=[];group.traverse(o=>{if(!o.isInstancedMesh||!o.material.name.startsWith('assets/plants/'))return;for(let i=0;i<o.count;i++){const m=new T.Matrix4();o.getMatrixAt(i,m);m.premultiply(o.matrixWorld);rows.push({url:o.material.name,matrix:m.toArray()});}});return rows;}
 const original=plants(a),current=plants(b),outside=rows=>rows.filter(r=>r.matrix[12]>0).sort((a,b)=>a.matrix[12]-b.matrix[12]);assert.deepEqual(outside(current),outside(original));
 const inside=current.filter(r=>r.matrix[12]<0);assert.ok(inside.every(r=>/corniche_pack_tall|ixora/.test(r.url)));assert.ok(inside.some(r=>r.url.includes('ixora')));assert.equal(inside.filter(r=>r.url.includes('corniche_pack_tall')).length,original.filter(r=>r.matrix[12]<0&&r.url.includes('palm')).length);
});
