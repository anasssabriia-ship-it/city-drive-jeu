import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {readFile,writeFile} from 'node:fs/promises';
import {cpuModule} from '../../tests/helpers/cpu-modules.mjs';
import {reliefPlacements} from '../../src/facadeRelief.js';
THREE.TextureLoader.prototype.load=()=>new THREE.Texture();
const stub=`import * as THREE from ${JSON.stringify(import.meta.resolve('three'))}; export function facade(){return {map:new THREE.Texture(),orm:new THREE.Texture(),normal:new THREE.Texture()}} export function waveNormals(){return new THREE.Texture()}`;
const {retexture}=await cpuModule('src/retexture.js',{imports:{'./proceduralTextures.js':stub}});
const report={scope:'Raw tile building topology, using one generated facade style to stress the planner; actual in-game material selection/cuts not reproduced. No FPS measurement.',tiles:[]};
const style={facade:{family:'paint',trim:'#e2ddd2'},seed:1,size:[12,12],v0:4.2};
const rule={match:/buildings/,roofs:[{color:'#aaa'}],shops:[{color:'#aaa'}],uppers:[style],parapet:{color:'#aaa'},groundFloor:4.2};
for(const file of ['tile_0_0.glb','tile_-4_-1.glb','tile_-5_-2.glb']){
 const raw=await readFile('assets/casablanca_tiles/'+file),gltf=await new GLTFLoader().parseAsync(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength),'');gltf.scene.updateMatrixWorld(true);
 const meshes=[];gltf.scene.traverse(m=>{if(m.isMesh&&/buildings/.test(m.name)){retexture(m,[rule]);meshes.push(m)}});
 const t=performance.now(),p=reliefPlacements(meshes);const ms=performance.now()-t;
 if(p.count>192)throw Error('Budget exceeded');report.tiles.push({file,buildingMeshes:meshes.length,windows:p.count,extraTriangles:p.count*60,plannerMilliseconds:ms});
}
await writeFile('render-backups/graphics_relief_20261109/tile-audit.json',JSON.stringify(report,null,2));console.log(report);
