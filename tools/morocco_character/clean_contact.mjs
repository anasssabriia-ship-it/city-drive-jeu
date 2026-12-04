// Validate the exported skin with Three.js and discard residual triangles
// joining a fingertip to the jeans. Preserve textures, vertices and clips.
import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const path = new URL('./provided/morocco_pbr.glb', import.meta.url);
const raw = await readFile(path);
const jsonBytes = raw.readUInt32LE(12);
const json = JSON.parse(raw.subarray(20, 20 + jsonBytes));
const offset = 20 + jsonBytes;
const binary = Buffer.from(raw.subarray(offset + 8, offset + 8 + raw.readUInt32LE(offset)));
if (json.meshes.length !== 1 || json.meshes[0].primitives.length !== 1) throw Error('Expected one character primitive');
const readable = structuredClone(json);
readable.buffers[0].uri = `data:application/octet-stream;base64,${binary.toString('base64')}`;
readable.materials = readable.materials.map(() => ({ pbrMetallicRoughness: { metallicFactor: 0 } }));
delete readable.images; delete readable.textures;
globalThis.ProgressEvent ??= class ProgressEvent {};
const gltf = await new GLTFLoader().parseAsync(JSON.stringify(readable), '');
const mixer = new THREE.AnimationMixer(gltf.scene);
let mesh; gltf.scene.traverse((o) => { if (o.isSkinnedMesh) mesh = o; });
const positions = mesh.geometry.attributes.position, indices = mesh.geometry.index;
const rest = Array.from({ length: positions.count }, (_, i) => new THREE.Vector3().fromBufferAttribute(positions, i));
const bad = new Set();
for (const clip of gltf.animations) {
  mixer.stopAllAction(); mixer.clipAction(clip).play();
  for (let t=0; t<=clip.duration; t+=.07) {
    mixer.setTime(t); gltf.scene.updateMatrixWorld(true); mesh.skeleton.update();
    const posed = rest.map((_, i) => mesh.getVertexPosition(i, new THREE.Vector3()));
    for (let i=0; i<indices.count; i+=3) {
      const ids = [indices.getX(i), indices.getX(i+1), indices.getX(i+2)];
      if (!ids.every((v) => rest[v].y>.65 && rest[v].y<1.05 && rest[v].x<-.12)) continue;
      for (let j=0; j<3; j++) {
        const a=ids[j], b=ids[(j+1)%3];
        const original=rest[a].distanceTo(rest[b]), animated=posed[a].distanceTo(posed[b]);
        if (animated>.08 && animated>original*5) bad.add(i/3);
      }
    }
  }
}
const accessor = json.accessors[json.meshes[0].primitives[0].indices];
const view = json.bufferViews[accessor.bufferView];
if (view.byteStride || accessor.sparse || accessor.byteOffset) throw Error('Unsupported index layout');
const bytes = accessor.componentType === 5123 ? 2 : accessor.componentType === 5125 ? 4 : 0;
if (!bytes) throw Error('Unsupported index component type');
const kept=[];
for (let i=0; i<indices.count; i++) if (!bad.has(Math.floor(i/3))) kept.push(indices.getX(i));
for (let i=0; i<kept.length; i++) {
  const at=(view.byteOffset ?? 0)+i*bytes;
  if (bytes===2) binary.writeUInt16LE(kept[i],at); else binary.writeUInt32LE(kept[i],at);
}
accessor.count=kept.length; accessor.min=[Math.min(...kept)]; accessor.max=[Math.max(...kept)];
view.byteLength=kept.length*bytes;
const text=Buffer.from(JSON.stringify(json));
const padded=Buffer.alloc(Math.ceil(text.length/4)*4,32);text.copy(padded);
const header=Buffer.alloc(20);header.write('glTF');header.writeUInt32LE(2,4);
header.writeUInt32LE(28+padded.length+binary.length,8);header.writeUInt32LE(padded.length,12);header.write('JSON',16);
const binHeader=Buffer.alloc(8);binHeader.writeUInt32LE(binary.length);binHeader.write('BIN\0',4);
await writeFile(path,Buffer.concat([header,padded,binHeader,binary]));
const report={removedContactTriangles:bad.size,triangles:kept.length/3,bytes:28+padded.length+binary.length};
await writeFile(new URL('./provided/contact-validation.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
const infoPath=new URL('./provided/build-info.json',import.meta.url);
const info=JSON.parse(await readFile(infoPath,'utf8'));
info.triangles=report.triangles;info.bytes=report.bytes;
info.removed_export_contact_triangles=bad.size;
await writeFile(infoPath,JSON.stringify(info,null,2)+'\n');
console.log(report);
