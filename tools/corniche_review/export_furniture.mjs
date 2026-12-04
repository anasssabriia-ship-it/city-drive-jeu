// Preview only: export the real instanced procedural furniture as ordinary GLB
// nodes. The game continues to draw its existing instanced batches.
import * as T from 'three';
import {readFile,writeFile} from 'node:fs/promises';
const root=new URL('../../',import.meta.url),out=new URL('../../render-backups/corniche_review_20261109/',import.meta.url);
globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({createLinearGradient:()=>({addColorStop(){}}),measureText:()=>({width:0})},{get:(t,k)=>t[k]??(()=>{})})})};
T.TextureLoader.prototype.load=function(uri){const texture=new T.Texture();texture.userData.uri=uri;return texture;};
const items=JSON.parse(await readFile(new URL('assets/corniche_elargie/mobilier.props.json',root)));
for(const mode of ['before','after']){
 const file=mode==='before'?new URL('before/src/props.js',out):new URL('src/props.js',root);
 let source=await readFile(file,'utf8');source=source.replace(/from\s+(['"])([^'"]+)\1/g,(_,quote,specifier)=>`from ${JSON.stringify(specifier.startsWith('.')?new URL('src/'+specifier.slice(2),root).href:import.meta.resolve(specifier))}`);
 const {buildStreetProps}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
 const group=new T.Group();await buildStreetProps(group,items);group.updateMatrixWorld(true);
 const j={asset:{version:'2.0',generator:'real buildStreetProps geometry export for review'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],materials:[],accessors:[],bufferViews:[],buffers:[{byteLength:0}],images:[],textures:[],samplers:[{wrapS:10497,wrapT:10497,minFilter:9987,magFilter:9729}]};let blob=Buffer.alloc(0);const geometry=new Map(),materials=new Map(),images=new Map();
 const append=(data,props={})=>{blob=Buffer.concat([blob,Buffer.alloc((4-blob.length%4)%4)]);const index=j.bufferViews.length;j.bufferViews.push({buffer:0,byteOffset:blob.length,byteLength:data.length,...props});blob=Buffer.concat([blob,data]);return index;};
 const accessor=(array,size,type,target)=>{const view=append(Buffer.from(array.buffer,array.byteOffset,array.byteLength),{target}),index=j.accessors.length;j.accessors.push({bufferView:view,componentType:type,count:array.length/size,type:({1:'SCALAR',2:'VEC2',3:'VEC3'})[size]});return index;};
 async function texture(map){const uri=map?.userData.uri;if(!uri)return undefined;if(!images.has(uri)){const im=j.images.length;j.images.push({bufferView:append(await readFile(new URL(uri,root))),mimeType:'image/png'});images.set(uri,j.textures.length);j.textures.push({source:im,sampler:0});}return {index:images.get(uri)};}
 async function material(m){if(materials.has(m))return materials.get(m);const id=j.materials.length;materials.set(m,id);const pbr={baseColorFactor:[...m.color.toArray(),m.opacity],roughnessFactor:m.roughness,metallicFactor:m.metalness},p={name:m.map?.userData.uri??'authored furniture colour',pbrMetallicRoughness:pbr};j.materials.push(p);
  if(m.map)pbr.baseColorTexture=await texture(m.map);if(m.normalMap)p.normalTexture={...await texture(m.normalMap),scale:m.normalScale.x};if(m.roughnessMap)pbr.metallicRoughnessTexture=await texture(m.roughnessMap);
  if(m.emissiveIntensity&&m.emissive.getHex()){p.emissiveFactor=m.emissive.toArray();p.extensions={KHR_materials_emissive_strength:{emissiveStrength:m.emissiveIntensity}};j.extensionsUsed=['KHR_materials_emissive_strength'];}return id;}
 let instanceCount=0;
 for(const object of group.children){if(!object.isInstancedMesh)continue;const g=object.geometry;let mesh=geometry.get(g);if(mesh===undefined){const attributes={};for(const [name,semantic]of [['position','POSITION'],['normal','NORMAL'],['uv','TEXCOORD_0']]){const attr=g.attributes[name];if(attr)attributes[semantic]=accessor(attr.array,attr.itemSize,5126,34962);}const primitive={attributes,material:await material(object.material)};if(g.index)primitive.indices=accessor(g.index.array,1,g.index.array.BYTES_PER_ELEMENT===4?5125:5123,34963);mesh=j.meshes.length;j.meshes.push({primitives:[primitive]});geometry.set(g,mesh);}
  for(let i=0;i<object.count;i++){const matrix=new T.Matrix4();object.getMatrixAt(i,matrix);matrix.premultiply(object.matrixWorld);const node=j.nodes.length;j.nodes.push({name:'actual_street_furniture',mesh,matrix:matrix.toArray()});j.scenes[0].nodes.push(node);instanceCount++;}}
 j.buffers[0].byteLength=blob.length;let doc=Buffer.from(JSON.stringify(j));doc=Buffer.concat([doc,Buffer.alloc((4-doc.length%4)%4,32)]);blob=Buffer.concat([blob,Buffer.alloc((4-blob.length%4)%4)]);const h=Buffer.alloc(20);h.writeUInt32LE(0x46546c67,0);h.writeUInt32LE(2,4);h.writeUInt32LE(28+doc.length+blob.length,8);h.writeUInt32LE(doc.length,12);h.writeUInt32LE(0x4e4f534a,16);const bh=Buffer.alloc(8);bh.writeUInt32LE(blob.length);bh.writeUInt32LE(0x004e4942,4);await writeFile(new URL(`furniture-${mode}.glb`,out),Buffer.concat([h,doc,bh,blob]));console.log({mode,instanceCount,batches:group.children.length,meshTypes:j.meshes.length});
}
