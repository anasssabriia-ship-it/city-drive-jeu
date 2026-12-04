import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';
import { retexture, setStreets } from '../src/retexture.js';
import { roadHeightSampler } from '../src/curbDetails.js';
const out='render-backups/urban_surfaces_20261029';
THREE.TextureLoader.prototype.load=(url)=>{const t=new THREE.Texture();t.name=url;return t;};
// Only canvas drawing is stubbed for the CPU ownership/position audit. The
// renderer uses the real photograph textures; decal patterns are diagnostic.
globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({
  createLinearGradient:()=>({addColorStop(){}}),measureText:()=>({width:0}),
},{get:(target,key)=>target[key]??(()=>{})})})};
const before=await cpuModule(out+'/src/props.js');
const after=await import('../src/props.js');
setStreets(JSON.parse(await readFile('assets/roads.json','utf8')));
const input=JSON.parse(await readFile(out+'/audit-before.json','utf8'));
const report={scope:'Eight raw tiles, geometry/material routines and instancing, no city cuts/replacements or renderer. Canvas drawing stubbed.',tiles:[]};
const geometry={before:[],after:[]},shaders={};
const sidewalk=(mode)=>({match:/sidewalks/,texture:'assets/textures/sidewalk/paving_grey.jpg',size:[3,3.09],
  ...(mode==='before'?{fromCurb:true}:{worldSpace:true,upward:true}),fx:'wet',ground:'plain',pbr:{normal:.7,detail:'concrete034',repeat:[1.5,3]},
  wall:{texture:'assets/textures/sidewalk/curb_grey.jpg',size:[3,.15],pbr:{normal:.4}}});
const road={match:/roads_(?!pedestrian)/,texture:'assets/textures/road/asphalt.jpg',size:[16.2,8.1],along:true,
  worldSpace:true,textureBand:[.3,.7],roughness:.85,fx:'wet',ground:'street',pbr:{normal:.8,detail:'asphalt026c',repeat:[8,4]}};
const ground={match:/roads_pedestrian|areas_pedestrian|paths|Terrain.*Terrain/,texture:'assets/textures/sidewalk/paving_grey.jpg',size:[3,3.09],fx:'wet',ground:'plain',pbr:{normal:.7,detail:'concrete034',repeat:[1.5,3]}};
function shader(material) {
  const s={uniforms:{},vertexShader:`
    uniform mat4 modelMatrix,modelViewMatrix,projectionMatrix;
    attribute vec3 position,normal;attribute vec2 uv;
    varying vec2 vMapUv;varying vec3 vViewPosition,vSurfaceNormal;
    #include <common>
    void main(){vec3 transformed=position,objectNormal=normal;vSurfaceNormal=normal;
      vMapUv=uv;vViewPosition=-(modelViewMatrix*vec4(position,1.0)).xyz;
      #include <worldpos_vertex>
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}`,
    fragmentShader:`
    #define USE_MAP
    uniform sampler2D map;uniform vec3 diffuse;
    varying vec2 vMapUv;varying vec3 vViewPosition,vSurfaceNormal;
    #include <common>
    void main(){vec4 diffuseColor=vec4(diffuse,1.0);
      #include <map_fragment>
      #include <roughnessmap_fragment>
      #include <normal_fragment_maps>
      float light=0.55+0.45*max(dot(normal,normalize(vec3(-.3,.85,.4))),0.0);
      gl_FragColor=vec4(pow(max(diffuseColor.rgb*light,vec3(0.0)),vec3(1.0/2.2)),1.0);}`};
  material.onBeforeCompile(s,{});
  s.vertexShader=s.vertexShader.replaceAll('#include <common>','').replaceAll('#include <worldpos_vertex>','');
  s.fragmentShader=s.fragmentShader.replaceAll('#include <common>','').replaceAll('#include <map_fragment>',THREE.ShaderChunk.map_fragment)
    .replaceAll('#include <roughnessmap_fragment>','float roughnessFactor=.85;')
    .replaceAll('#include <normal_fragment_maps>','vec3 normal=normalize(vSurfaceNormal);');
  return {vertex:s.vertexShader,fragment:s.fragmentShader};
}
function exportMesh(m,mode) {
  const g=m.geometry,p=g.attributes.position,uv=g.attributes.uv,idx=g.index?.array??Array.from({length:p.count},(_,i)=>i);
  const groups=g.groups.length?g.groups:[{start:0,count:idx.length,materialIndex:0}];
  for(const group of groups) {
    const material=[].concat(m.material)[group.materialIndex],kind=material.map?.name??'solid';
    const key=mode+':'+kind;
    if(!shaders[key]) shaders[key]=shader(material);
    const attributes={position:[],normal:[],uv:[]};
    for(let i=group.start;i<group.start+group.count;i+=3) {
      const pts=[0,1,2].map(k=>new THREE.Vector3().fromBufferAttribute(p,idx[i+k]).applyMatrix4(m.matrixWorld));
      if(Math.max(...pts.map(v=>v.x)) < -150 || Math.min(...pts.map(v=>v.x)) > 65 || Math.max(...pts.map(v=>v.z)) < -255 || Math.min(...pts.map(v=>v.z)) > -30) continue;
      const n=new THREE.Vector3().crossVectors(pts[1].clone().sub(pts[0]),pts[2].clone().sub(pts[0])).normalize();
      for(let k=0;k<3;k++) {
        attributes.position.push(...pts[k].toArray());attributes.normal.push(...n.toArray());
        attributes.uv.push(uv?.getX(idx[i+k])??0,uv?.getY(idx[i+k])??0);
      }
    }
    if(attributes.position.length) geometry[mode].push({shader:key,texture:kind,color:material.color.toArray(),attributes});
  }
}
for(const {file} of input.tiles) {
  const bytes=await readFile('assets/casablanca_tiles/'+file);
  const root=(await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')).scene;
  root.updateMatrixWorld(true);const meshes=[];root.traverse(m=>{if(m.isMesh)meshes.push(m)});
  const sidewalks=meshes.filter(m=>/sidewalks/.test(m.name)),roads=meshes.filter(m=>/roads_(?!pedestrian)/.test(m.name));
  const support=roadHeightSampler(roads),record={file};
  for(const [mode,lib] of [['before',before],['after',after]]) {
    const parent=new THREE.Group(),t=performance.now();
    await lib.buildCurbDetails(parent,sidewalks,roads);
    const timingMs=performance.now()-t;
    const entries={dust:0,grates:0,belowRoad:0,withoutRoad:0,maxHeightAboveRoad:0,timingMs,build:parent.userData.curbDetails};
    parent.traverse(m=>{if(!m.isInstancedMesh)return;
      const matrix=new THREE.Matrix4();
      for(let i=0;i<m.count;i++) {
        m.getMatrixAt(i,matrix);const [x,y,z]=[matrix.elements[12],matrix.elements[13],matrix.elements[14]];
        entries[m.material.transparent?'dust':'grates']++;
        const h=support.height(x,z);
        if(h===null)entries.withoutRoad++;else if(y<h-.001)entries.belowRoad++;
        else entries.maxHeightAboveRoad=Math.max(entries.maxHeightAboveRoad,y-h);
      }
      m.dispose();
    });record[mode]=entries;
    // Keep raw road/sidewalk/ground geometry only near the spawn and one
    // neighbouring junction. No invented buildings or game screenshots.
    if(['tile_-1_0.glb','tile_0_0.glb'].includes(file)) for(const source of meshes) {
      if(!/sidewalks|roads_|Terrain.*Terrain|areas_pedestrian|paths|markings/.test(source.name))continue;
      const m=source.clone();m.geometry=source.geometry.clone();m.updateMatrixWorld(true);
      retexture(m,[sidewalk(mode),road,{...ground,upward:mode==='after'},
        {match:/markings/,upward:mode==='after',color:'#f0f0ea',roughness:.7}]);
      exportMesh(m,mode);m.geometry.dispose();
    }
  }
  report.tiles.push(record);console.log(JSON.stringify(record));
}
report.total=Object.fromEntries(['before','after'].map(mode=>[mode,Object.fromEntries(['dust','grates','belowRoad','withoutRoad'].map(key=>[key,report.tiles.reduce((s,t)=>s+t[mode][key],0)]))]));
if(report.total.after.belowRoad||report.total.after.withoutRoad)throw new Error('Unsupported curb detail remains');
await writeFile(out+'/curb-validation.json',JSON.stringify(report,null,2)+'\n');
await writeFile(out+'/surface-geometry.json',JSON.stringify(geometry));
await writeFile(out+'/surface-shaders.json',JSON.stringify(shaders));
console.log('TOTAL',JSON.stringify(report.total));
