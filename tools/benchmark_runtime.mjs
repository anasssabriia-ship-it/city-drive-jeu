// CPU microbenchmarks against the saved source, not an FPS/GPU benchmark.
// Run from the repo with Node's --experimental-default-type=module flag.
import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';

const beforeDir = 'render-backups/performance_20261029/src/';
const [beforeCollision, afterCollision, beforeDetailed, afterDetailed, beforeTiles, afterTiles, beforeGrass, afterGrass] = await Promise.all([
  cpuModule(beforeDir + 'collision.js'), cpuModule('src/collision.js'),
  cpuModule(beforeDir + 'detailedBuildings.js'), cpuModule('src/detailedBuildings.js'),
  cpuModule(beforeDir + 'tiles.js'), cpuModule('src/tiles.js'),
  cpuModule(beforeDir + 'grass.js'), cpuModule('src/grass.js'),
]);
const report = { date: new Date().toISOString(), runtime: process.version,
  scope: 'CPU-only microbenchmarks; no WebGL rendering, driver uploads, or full-game FPS measured.', results: [] };
function measure(fn, iterations) {
  for (let i = 0; i < Math.min(iterations, 100); i++) fn(i);
  const samples = [];
  for (let batch = 0; batch < 7; batch++) {
    const start = performance.now();
    for (let i = 0; i < iterations; i++) fn(i);
    samples.push((performance.now() - start) / iterations);
  }
  return samples.sort((a, b) => a - b)[3];
}
function compare(name, before, after, iterations, details) {
  const oldMs = measure(before, iterations), newMs = measure(after, iterations);
  const result = { name, beforeMs: oldMs, afterMs: newMs, speedup: oldMs / newMs, details };
  report.results.push(result); console.log(JSON.stringify(result));
}

// Real tile geometry, with world transforms. No city retexturing/props added.
const tiles = JSON.parse(await readFile('assets/casablanca_tiles/tiles.json', 'utf8')).tiles;
const near = [...tiles].sort((a, b) => Math.hypot((a.minX + a.maxX) / 2, (a.minZ + a.maxZ) / 2) - Math.hypot((b.minX + b.maxX) / 2, (b.minZ + b.maxZ) / 2)).slice(0, 4);
const beforeWorld = new beforeCollision.CompositeCollider(), afterWorld = new afterCollision.CompositeCollider();
let triangles = 0;
for (const info of near) {
  const bytes = await readFile('assets/casablanca_tiles/' + info.file);
  const gltf = await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
  gltf.scene.updateMatrixWorld(true);
  const pieces = []; let total = 0;
  gltf.scene.traverse((mesh) => {
    if (!mesh.isMesh) return;
    const geo = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone();
    geo.applyMatrix4(mesh.matrixWorld);
    const p = geo.attributes.position.array; pieces.push(p); total += p.length;
  });
  const positions = new Float32Array(total); let offset = 0;
  for (const p of pieces) { positions.set(p, offset); offset += p.length; }
  triangles += total / 9;
  const geo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(positions, 3));
  const old = new beforeCollision.WorldCollider(geo);
  // Share an identical BVH so only querying performance differs.
  const current = Object.assign(Object.create(afterCollision.WorldCollider.prototype), {
    bvh: old.bvh, bounds: old.bvh.getBoundingBox(new THREE.Box3()),
  });
  beforeWorld.add({ ...info, collider: old }); afterWorld.add({ ...info, collider: current });
}
const queries = Array.from({ length: 512 }, (_, i) => ({
  origin: new THREE.Vector3(Math.sin(i * 1.31) * 100, 1.7 + (i % 7), Math.cos(i * 2.71) * 100),
  direction: new THREE.Vector3(Math.sin(i), -.05, Math.cos(i)).normalize(),
  far: [8, 80, 500][i % 3],
}));
for (const q of queries) {
  const a = beforeWorld.raycast(q.origin, q.direction, q.far), b = afterWorld.raycast(q.origin, q.direction, q.far);
  if ((a === null) !== (b === null) || (a !== null && Math.abs(a - b) > 1e-6)) {
    throw new Error(`Real tile collision mismatch: ${a} != ${b}`);
  }
}
function rays(world) { for (const q of queries) world.raycast(q.origin, q.direction, q.far); }
compare('512 rays / 4 real tiles', () => rays(beforeWorld), () => rays(afterWorld), 40,
  { triangles, files: near.map((t) => t.file), parity: '512/512 equivalent hits (distance tolerance 1e-6 m)' });

// Original placement coordinates, grouped exactly as the loader does. Bounding
// radii and three materials/LOD are representative, not decoded model meshes.
const placements = await Promise.all(['assets/buildings/zone_medina.json', 'assets/stations/zone_stations.json', 'assets/villas/anfa2/zone_villas.json'].map(async (file) => JSON.parse(await readFile(file, 'utf8'))));
function detailed(Module) {
  const out = new Module.DetailedBuildings(new THREE.Scene(), 'unused'); out.groups = [];
  for (const data of placements) {
    const groups = new Map();
    for (const [name, x, z, yaw, s, k] of data.instances) {
      if (!groups.has(name)) groups.set(name, []);
      const matrix = new THREE.Matrix4().makeTranslation(x, 0, z)
        .multiply(new THREE.Matrix4().makeRotationY(yaw)).multiply(new THREE.Matrix4().makeScale(s, s, s * k));
      groups.get(name).push({ matrix, position: new THREE.Vector3(x, 5 * s, z), radius: 12 * s });
    }
    for (const items of groups.values()) {
      const lods = Array.from({ length: 4 }, () => Array.from({ length: 3 }, () => {
        const inst = new THREE.InstancedMesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial(), items.length);
        inst.count = 0; return inst;
      }));
      out.groups.push({ items, lods });
    }
  }
  return out;
}
const oldBuildings = detailed(beforeDetailed), newBuildings = detailed(afterDetailed);
const camera = new THREE.PerspectiveCamera(60, 1.6, .1, 2000);
const focus = newBuildings.groups.at(-1).items[0].position;
function pose(i, moving) {
  camera.position.set(focus.x + (moving ? Math.sin(i * .02) * 15 : 0), 12, focus.z + 30);
  camera.lookAt(focus.x + (moving ? Math.sin(i * .01) * 20 : 0), 3, focus.z - 100);
}
const total = newBuildings.groups.reduce((n, g) => n + g.items.length, 0);
for (const moving of [false, true]) {
  compare(`LOD / ${moving ? 'moving' : 'stationary'} camera`, (i) => { pose(i, moving); oldBuildings.update(camera); },
    (i) => { pose(i, moving); newBuildings.update(camera); }, 400, { placements: total, representativeRadii: true });
}
// Count actual setMatrixAt calls and requested GPU buffer revisions, not just CPU time.
function uploads(model) {
  let writes = 0, revisions = 0;
  pose(0, false); model.update(camera);
  const instances = model.groups.flatMap((g) => g.lods.flat());
  const versions = instances.map((inst) => inst.instanceMatrix.version);
  for (const inst of instances) {
    const original = inst.setMatrixAt;
    inst.setMatrixAt = function (...args) { writes++; return original.apply(this, args); };
  }
  for (let i = 0; i < 120; i++) model.update(camera);
  instances.forEach((inst, i) => { revisions += inst.instanceMatrix.version - versions[i]; });
  return { frames: 120, matrixWrites: writes, bufferUpdateRequests: revisions };
}
report.instanceTransfers = { before: uploads(oldBuildings), after: uploads(newBuildings) };
console.log(JSON.stringify({ instanceTransfers: report.instanceTransfers }));

function city(Module) {
  const c = new Module.TiledCity(new THREE.Scene(), { loadRadius: 900, unloadRadius: 1400 });
  c.index = tiles; c.landmarks = [];
  c.updateProps = c.turnSpinners = () => {};
  c.loadTile = () => ({ finally: () => null });
  return c;
}
const oldCity = city(beforeTiles), newCity = city(afterTiles);
const p = new THREE.Vector3(-37.5, 0, -88);
compare('streaming selection / 429 tiles', () => oldCity.update(p), () => newCity.update(p), 5000, { tiles: tiles.length });

function grass(Module) {
  const g = new Module.GrassField(new THREE.Scene(), { radius: 80, step: 2 });
  g.kinds = [{ scale: 1, room: 20000, parts: [0, 1, 2].map((i) => ({ matrix: new THREE.Matrix4().makeTranslation(0, i, 0),
    inst: new THREE.InstancedMesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial(), 20000) })) }];
  return g;
}
const points = [];
for (let x = -70; x < 70; x++) for (let z = -70; z < 70; z++) points.push(x, 0, z);
const lawns = new Map([['lawn', { info: { minX: -70, maxX: 70, minZ: -70, maxZ: 70 }, grass: new Float32Array(points) }]]);
const oldLawn = grass(beforeGrass), newLawn = grass(afterGrass), origin = new THREE.Vector3();
compare('grass refresh / dense lawn', () => { oldLawn.at = null; oldLawn.update(origin, lawns); },
  () => { newLawn.at = null; newLawn.update(origin, lawns); }, 25, { candidateTufts: points.length / 3, partsPerTuft: 3, cadence: 'only after focus moves, not every frame' });
await writeFile('render-backups/performance_20261029/benchmark.json', JSON.stringify(report, null, 2) + '\n');
