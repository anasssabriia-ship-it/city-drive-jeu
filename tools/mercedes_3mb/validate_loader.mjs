// Exercise this project's real GLTFLoader and normalized attributes in Node.
// Raster decoding is handled separately by Pillow and the Blender renders.
import fs from 'node:fs/promises';
import { GLTFLoader } from '../../node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import { Box3 } from '../../node_modules/three/build/three.module.js';
globalThis.self = globalThis;
globalThis.ProgressEvent ??= class { constructor(type, values) { this.type = type; Object.assign(this, values); } };
globalThis.createImageBitmap = async (blob) => {
  if (!blob.size) throw new Error('Empty embedded image');
  return { width: 1, height: 1, close() {} };
};
const names = ['2023_mercedes-benz_a45_s_amg_4matic', 'mercedes_s-class'];
const out = new URL('../../render-backups/mercedes_3mb_20261109/', import.meta.url);
const report = [];
for (const name of names) {
  const models = [];
  for (const path of [`/home/videtics/Téléchargements/${name}.glb`, new URL(`${name}-candidate.glb`, out)]) {
    const raw = await fs.readFile(path);
    const array = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength);
    const gltf = await new GLTFLoader().parseAsync(array, '');
    const bounds = new Box3().setFromObject(gltf.scene);
    if (![...bounds.min, ...bounds.max].every(Number.isFinite)) throw new Error('Invalid model bounds');
    let meshes = 0;
    gltf.scene.traverse(o => { if (o.isMesh) meshes++; });
    models.push({ min: bounds.min.toArray(), max: bounds.max.toArray(), meshes });
  }
  const size = Math.max(...models[0].max.map((v, i) => v - models[0].min[i]));
  const drift = Math.max(...models[0].min.map((v, i) => Math.abs(v - models[1].min[i])), ...models[0].max.map((v, i) => Math.abs(v - models[1].max[i])));
  if (drift / size > .01 || models[0].meshes !== models[1].meshes) throw new Error(`${name}: geometry or hierarchy drift`);
  report.push({ name, parsed: true, models, relativeBoundsDrift: drift / size });
  console.log(name, 'GLTFLoader OK', 'relative bounds drift', drift / size);
}
await fs.writeFile(new URL('loader-validation.json', out), JSON.stringify(report, null, 2));
