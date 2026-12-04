import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { sourceMaterialTable, sharedLodMaterials } from '../src/lodMaterials.js';
globalThis.ProgressEvent ??= class { constructor(type, data) { Object.assign(this, data); this.type = type; } };
const reportPath = process.argv[2] ?? 'render-backups/buildings_lod_20261102/build-report.json';
const entries = JSON.parse(await readFile(reportPath));
const results = [];
async function parse(file, materials) {
  const bytes = await readFile(file);
  const loader = new GLTFLoader();
  loader.register(materials ? sharedLodMaterials(materials) : (parser) => ({
    name: 'CPU_material_fixture',
    loadMaterial(index) {
      const material = new THREE.MeshStandardMaterial({ name: parser.json.materials[index]?.name });
      parser.associations.set(material, { materials: index });
      return Promise.resolve(material);
    },
  }));
  return loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
}
function bounds(scene) { scene.updateMatrixWorld(true); return new THREE.Box3().setFromObject(scene); }
function dispose(scene) { scene.traverse(o => { o.geometry?.dispose(); }); }
for (const entry of entries) {
  if (entry.status !== 'ok') continue;
  try {
    const near = await parse(entry.url), materials = await sourceMaterialTable(near);
    const far = await parse(entry.output, materials);
    const a = bounds(near.scene), b = bounds(far.scene);
    const scale = Math.max(a.getSize(new THREE.Vector3()).length(), .001);
    const error = Math.max(a.min.distanceTo(b.min), a.max.distanceTo(b.max)) / scale;
    if (error > .025) throw new Error(`Bounding box drift ${(error*100).toFixed(2)}%`);
    let meshes = 0, vertices = 0;
    far.scene.traverse(o => {
      if (!o.isMesh) return;
      meshes++; vertices += o.geometry.attributes.position.count;
      for (const m of [].concat(o.material)) {
        // GLTFLoader can clone for flat normals/vertex colours, but never loads images.
        if (![...materials.values()].some(source => source === m || source.name === m.name)) throw new Error('Unresolved material');
      }
      const p=o.geometry.attributes.position;
      for (let i=0;i<p.array.length;i++) if (!Number.isFinite(p.array[i])) throw new Error('Non-finite vertex');
    });
    results.push({ url:entry.url,status:'ok',relativeBoundsError:error,meshes,vertices });
    dispose(near.scene); dispose(far.scene);
  } catch(error) { results.push({url:entry.url,status:'error',error:String(error)}); }
}
await writeFile('render-backups/buildings_lod_20261102/validation.json', JSON.stringify(results,null,2));
console.log(JSON.stringify({validated:results.length,failures:results.filter(r=>r.status!=='ok')},null,2));
if(results.some(r=>r.status!=='ok'))process.exitCode=1;
