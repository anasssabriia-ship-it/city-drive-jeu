import {loadCharacter} from '../morocco_character/shoulder_io.mjs';
import {loadCarModel} from '../../src/carGltf.js';
import {BMW_M8_FINISH} from '../../src/vehicleFinish.js';
import * as T from 'three';

export async function realCar({path=new URL('../../assets/cars/bmw_m8.glb',import.meta.url),length=5.08,finish=BMW_M8_FINISH}={}){
 const raw=await loadCharacter(path);
 const json=structuredClone(raw.json);json.buffers[0].uri='data:application/octet-stream;base64,'+raw.binary.toString('base64');
 json.materials=json.materials.map(m=>({name:m.name,pbrMetallicRoughness:{baseColorFactor:m.pbrMetallicRoughness?.baseColorFactor??[1,1,1,1],metallicFactor:m.pbrMetallicRoughness?.metallicFactor??0,roughnessFactor:m.pbrMetallicRoughness?.roughnessFactor??.5},doubleSided:m.doubleSided}));delete json.images;delete json.textures;
 const url='data:model/gltf+json;base64,'+Buffer.from(JSON.stringify(json)).toString('base64');
 const model=await loadCarModel(url,null,{length,finish}),group=new T.Group();group.add(model.body,model.wheels);group.updateMatrixWorld(true);
 const car={...model,group,position:group.position,yaw:0,speed:0,wrecked:false,get left(){return new T.Vector3(Math.cos(this.yaw),0,-Math.sin(this.yaw));}};
 return {car,raw};
}

export async function exportCar(car,raw,path){
 const {saveCharacter}=await import('../morocco_character/shoulder_io.mjs');
 const json=structuredClone(raw.json);json.nodes=[];json.meshes=[];json.scenes=[{nodes:[0]}];json.scene=0;delete json.skins;delete json.animations;
 const parts=[raw.binary];let offset=raw.binary.length;
 const append=(values,type,componentType=5126)=>{
  const pad=(4-offset%4)%4;if(pad){parts.push(Buffer.alloc(pad));offset+=pad;}
  const arr=componentType===5125?new Uint32Array(values):new Float32Array(values),b=Buffer.from(arr.buffer),view=json.bufferViews.push({buffer:0,byteOffset:offset,byteLength:b.length})-1;parts.push(b);offset+=b.length;
  const size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[type],a={bufferView:view,componentType,count:values.length/size,type};
  if(type==='VEC3'){a.min=Array.from({length:3},(_,c)=>{let n=Infinity;for(let i=c;i<values.length;i+=3)n=Math.min(n,values[i]);return n;});a.max=Array.from({length:3},(_,c)=>{let n=-Infinity;for(let i=c;i<values.length;i+=3)n=Math.max(n,values[i]);return n;});}
  return json.accessors.push(a)-1;
 };
 const visit=o=>{
  const node={name:o.name||'Part',translation:o.position.toArray(),rotation:o.quaternion.toArray(),scale:o.scale.toArray()},index=json.nodes.push(node)-1;
  if(o.isMesh){
   const geometry=o.geometry,attributes={};
   for(const [k,semantic]of [['position','POSITION'],['normal','NORMAL'],['uv','TEXCOORD_0'],['color','COLOR_0']])if(geometry.attributes[k]){const a=geometry.attributes[k],values=[];for(let i=0;i<a.count;i++)for(let c=0;c<a.itemSize;c++)values.push(a.getComponent(i,c));attributes[semantic]=append(values,'VEC'+a.itemSize);}
   let material=json.materials.findIndex(m=>m.name===o.material.name);
   if(material<0)material=json.materials.push({name:o.material.name,pbrMetallicRoughness:{baseColorFactor:[o.material.color.r,o.material.color.g,o.material.color.b,1],metallicFactor:o.material.metalness??0,roughnessFactor:o.material.roughness??.8}})-1;
   const primitive={attributes,material};
   if(geometry.index)primitive.indices=append(Array.from(geometry.index.array),'SCALAR',5125);
   node.mesh=json.meshes.push({primitives:[primitive]})-1;
  }
  const children=o.children.filter(c=>c.visible&&!c.isSprite&&!c.isLight);if(children.length)node.children=children.map(visit);return index;
 };
 visit(car.group);json.buffers[0].byteLength=offset;await saveCharacter(path,json,Buffer.concat(parts));
}
