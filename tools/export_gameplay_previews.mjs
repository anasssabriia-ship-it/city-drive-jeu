import { writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { Crowd } from '../src/crowd.js';
import { pedestrianTextures } from '../src/crowdAppearance.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';
const {Crowd:Before}=await cpuModule('render-backups/gameplay_20261029/src/crowd.js');
const output={scope:'Actual instanced pedestrian geometry, matrices, UV, colours and generated textures; diagnostic lighting.',modes:{},textures:{}};
for(const [mode,Type] of [['before',Before],['after',Crowd]]) {
  const crowd=new Type(new THREE.Scene(),{}, {count:3});
  for(let i=0;i<3;i++) {
    const h=crowd.newPerson({p:new THREE.Vector3((i-1)*1.6,0,0),yaw:0},i===2?'cop':'civilian');
    h.height=1;h.width=1;h.speed=0;h.phase=0;h.robe=i===1;h.scarf=i===1;
    h.colors.skin.set(i===0?'#c98e66':'#e3b48f');
    if(i===0){h.colors.top.set('#b6c1ce');h.colors.bottom.set('#2f3c5a');h.colors.hair.set('#2e2119');}
    crowd.people.push(h);
  }
  crowd.draw();output.modes[mode]=[];
  for(const [name,m] of Object.entries(crowd.meshes)) {
    if(!m.count)continue;
    const g=m.geometry,instances=[],matrix=new THREE.Matrix4(),color=new THREE.Color();
    for(let i=0;i<m.count;i++) {
      m.getMatrixAt(i,matrix);m.getColorAt(i,color);instances.push({matrix:matrix.toArray(),color:color.toArray()});
    }
    output.modes[mode].push({name,positions:Array.from(g.attributes.position.array),uv:Array.from(g.attributes.uv.array),
      index:Array.from(g.index?.array??Array.from({length:g.attributes.position.count},(_,i)=>i)),
      texture:m.material.map?.name??null,roughness:m.material.roughness,instances});
  }
}
for(const texture of Object.values(pedestrianTextures()))output.textures[texture.name]={width:texture.image.width,height:texture.image.height,data:Array.from(texture.image.data)};
await writeFile('render-backups/gameplay_20261029/pedestrians-preview.json',JSON.stringify(output));
console.log('Real pedestrian geometry and textures exported');
