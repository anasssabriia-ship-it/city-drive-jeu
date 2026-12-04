import {readFile,writeFile} from 'node:fs/promises';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

export async function loadCharacter(path){
 const data=await readFile(path),n=data.readUInt32LE(12);
 const json=JSON.parse(data.subarray(20,20+n)),binary=Buffer.from(data.subarray(28+n,28+n+data.readUInt32LE(20+n)));
 const decoded=structuredClone(json);
 decoded.buffers[0].uri='data:application/octet-stream;base64,'+binary.toString('base64');
 decoded.materials=(decoded.materials??[]).map(()=>({}));
 delete decoded.images;delete decoded.textures;
 globalThis.ProgressEvent??=class ProgressEvent{};
 return {data,json,binary,gltf:await new GLTFLoader().parseAsync(JSON.stringify(decoded),'')};
}

export async function saveCharacter(path,json,binary){
 json.buffers[0].byteLength=binary.length;
 const raw=Buffer.from(JSON.stringify(json)),doc=Buffer.concat([raw,Buffer.alloc((4-raw.length%4)%4,32)]);
 const bin=Buffer.concat([binary,Buffer.alloc((4-binary.length%4)%4)]);
 const header=Buffer.alloc(20);header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+doc.length+bin.length,8);header.writeUInt32LE(doc.length,12);header.write('JSON',16);
 const bh=Buffer.alloc(8);bh.writeUInt32LE(bin.length);bh.write('BIN\0',4);
 await writeFile(path,Buffer.concat([header,doc,bh,bin]));
}
