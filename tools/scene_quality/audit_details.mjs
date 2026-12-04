import * as THREE from 'three';
import {readFile,writeFile} from 'node:fs/promises';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {cpuModule} from '../../tests/helpers/cpu-modules.mjs';
import {prepareNearbyFacadeDetails} from '../../src/nearbyFacadeDetails.js';
import {PHOTO_FACADE_LAYOUTS} from '../../src/photoFacadeLayouts.js';
THREE.TextureLoader.prototype.load=()=>new THREE.Texture();
const stub=`import * as THREE from ${JSON.stringify(import.meta.resolve('three'))};export function facade(){return {map:new THREE.Texture(),orm:new THREE.Texture(),normal:new THREE.Texture()}} export function waveNormals(){return new THREE.Texture()}`;
const {retexture}=await cpuModule('src/retexture.js',{imports:{'./proceduralTextures.js':stub}});
const main=await readFile('src/main.js','utf8'),match=main.indexOf('      match: /buildings/,'),start=main.lastIndexOf('{',match);let depth=0,end=start;
depth=0;for(end=start;end<main.length;end++){if(main[end]==='{')depth++;else if(main[end]==='}')depth--;if(depth===0)break;}
const KIT=JSON.parse(await readFile('assets/textures/v2/kit.json')),KIT3=JSON.parse(await readFile('assets/textures/v3/kit.json'));
const piece=(p,v0=0,dir='assets/textures/v2/')=>({texture:dir+p.file,size:p.size,v0,pbr:{normal:0,glass:dir==='assets/textures/v2/'},...(dir==='assets/textures/v3/'&&PHOTO_FACADE_LAYOUTS[p.file]?{photoRelief:PHOTO_FACADE_LAYOUTS[p.file]}:{})});
const facadeOf=(family,wall,trim,shutter,seed,glass='#3b4a57')=>({facade:{family,wall,trim,glass,shutter,balcony:'#5a5550'},seed,size:[12,12],v0:4.2});const roof=color=>({color});
const rule=Function('KIT','KIT3','piece','facadeOf','roof','GROUND_FLOOR','V2','V3',`return (${main.slice(start,end+1)})`)(KIT,KIT3,piece,facadeOf,roof,4.2,'assets/textures/v2/','assets/textures/v3/');
const report={scope:'Actual raw tile building geometry and current game material rule; procedural image decoding stubbed. Landmark cuts/ground warp not reproduced. CPU diagnostic, not FPS.',tiles:[]};
for(const file of ['tile_0_0.glb','tile_-4_-1.glb','tile_-5_-2.glb']){
 const raw=await readFile('assets/casablanca_tiles/'+file),scene=(await new GLTFLoader().parseAsync(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength),'')).scene;scene.updateMatrixWorld(true);const meshes=[];
 scene.traverse(o=>{if(o.isMesh&&/buildings/.test(o.name)){retexture(o,[rule]);meshes.push(o)}});
 const parent=new THREE.Group(),t=performance.now(),c=await prepareNearbyFacadeDetails(parent,meshes),prepareMs=performance.now()-t,probes=[];
 for(const fraction of [0,.25,.5,.75,.99]){
  if(!c.stats.candidates)break;const i=Math.floor((c.stats.candidates-1)*fraction)*17,p=new THREE.Vector3(c.data[i+12]+c.data[i+8]*3,0,c.data[i+14]+c.data[i+10]*3),now=performance.now();c.update(p,true);
  if(c.stats.windows>192||c.stats.draws>8)throw Error('Budget exceeded');probes.push({position:p.toArray(),windows:c.stats.windows,draws:c.stats.draws,selectionMs:performance.now()-now});
 }
 report.tiles.push({file,candidates:c.stats.candidates,candidateBytes:c.stats.candidateBytes,limitReached:c.stats.candidateLimitReached,prepareMs,probes});
}
await writeFile('render-backups/scene_quality_20261109/detail-audit.json',JSON.stringify(report,null,2));console.log(report.tiles.map(t=>({file:t.file,candidates:t.candidates,bytes:t.candidateBytes,prepareMs:t.prepareMs,selectionMs:t.probes.map(p=>p.selectionMs)})));
