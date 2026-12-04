// Copies the library files the game loads into vendor/, so it runs without a
// CDN, both in the browser and in the packaged app (electron-builder drops
// node_modules/*/examples). Runs after `npm install`.
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const files = {
  'node_modules/three/build/three.module.js': 'vendor/three/three.module.js',
  'node_modules/three/examples/jsm/loaders/GLTFLoader.js': 'vendor/three/addons/loaders/GLTFLoader.js',
  'node_modules/three/examples/jsm/utils/BufferGeometryUtils.js': 'vendor/three/addons/utils/BufferGeometryUtils.js',
  'node_modules/three/examples/jsm/environments/RoomEnvironment.js': 'vendor/three/addons/environments/RoomEnvironment.js',
  'node_modules/three-mesh-bvh/build/index.module.js': 'vendor/three-mesh-bvh/index.module.js',
};
// Whole addon folders used by the graphics pipeline (post-processing, sky)
for (const dir of ['postprocessing', 'shaders', 'math']) {
  const src = path.join(root, 'node_modules/three/examples/jsm', dir);
  for (const f of fs.readdirSync(src)) files[`node_modules/three/examples/jsm/${dir}/${f}`] = `vendor/three/addons/${dir}/${f}`;
}
files['node_modules/three/examples/jsm/objects/Sky.js'] = 'vendor/three/addons/objects/Sky.js';
// Textures KTX2 (2026-11-06, tools/glb_to_ktx2.py) : chargeur, transcodeur Basis (wasm, dans un fil à part), zstd
Object.assign(files, {
  'node_modules/three/examples/jsm/loaders/KTX2Loader.js': 'vendor/three/addons/loaders/KTX2Loader.js',
  'node_modules/three/examples/jsm/utils/WorkerPool.js': 'vendor/three/addons/utils/WorkerPool.js',
  'node_modules/three/examples/jsm/libs/zstddec.module.js': 'vendor/three/addons/libs/zstddec.module.js',
  'node_modules/three/examples/jsm/libs/ktx-parse.module.js': 'vendor/three/addons/libs/ktx-parse.module.js',
  'node_modules/three/examples/jsm/libs/basis/basis_transcoder.js': 'vendor/three/addons/libs/basis/basis_transcoder.js',
  'node_modules/three/examples/jsm/libs/basis/basis_transcoder.wasm': 'vendor/three/addons/libs/basis/basis_transcoder.wasm',
});
// Export de la ville vers Unreal (2026-11-12, tools/unreal/export_ville.mjs)
files['node_modules/three/examples/jsm/exporters/GLTFExporter.js'] = 'vendor/three/addons/exporters/GLTFExporter.js';
files['node_modules/three/examples/jsm/utils/TextureUtils.js'] = 'vendor/three/addons/utils/TextureUtils.js';

// Viggle Splat Engine (PINOC .vsplat characters) + PlayCanvas runtime
files['node_modules/playcanvas/build/playcanvas.mjs'] = 'vendor/playcanvas/playcanvas.mjs';

const copyDir = (fromDir, toDir) => {
  fs.mkdirSync(path.join(root, toDir), { recursive: true });
  for (const f of fs.readdirSync(path.join(root, fromDir))) {
    const src = path.join(root, fromDir, f);
    const dst = path.join(root, toDir, f);
    if (fs.statSync(src).isDirectory()) copyDir(path.join(fromDir, f), path.join(toDir, f));
    else fs.copyFileSync(src, dst);
  }
};

for (const [from, to] of Object.entries(files)) {
  const srcPath = path.join(root, from);
  if (!fs.existsSync(srcPath)) {
    console.warn(`vendor: missing ${from}, skipping`);
    continue;
  }
  fs.mkdirSync(path.dirname(path.join(root, to)), { recursive: true });
  fs.copyFileSync(srcPath, path.join(root, to));
}

// Copy full @viggle/splat-engine dist (includes workers/side-effect files)
const splatDist = 'node_modules/@viggle/splat-engine/dist';
if (fs.existsSync(path.join(root, splatDist))) copyDir(splatDist, 'vendor/viggle-splat-engine');
else console.warn('vendor: missing @viggle/splat-engine/dist, skipping');

// Module workers have no import map. A separate entry uses the explicit local
// Three URL; the page keeps its usual import-map based entry unchanged.
const bvhWorker = fs.readFileSync(path.join(root, 'node_modules/three-mesh-bvh/build/index.module.js'), 'utf8')
  .replace(/from 'three'/g, "from '../three/three.module.js'");
fs.writeFileSync(path.join(root, 'vendor/three-mesh-bvh/worker.module.js'), bvhWorker);
console.log(`vendor: copied ${Object.keys(files).length} files (+ splat-engine dist)`);
