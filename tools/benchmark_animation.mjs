import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Crowd } from '../src/crowd.js';
import { lawnSpots, lawnSpotsAsync, vegetationBuild } from '../src/vegetation.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';
import { crowdFixture } from '../tests/helpers/crowd-fixture.mjs';
const { Crowd: BeforeCrowd } = await cpuModule('render-backups/animation_20261029/src/crowd.js');
const { lawnSpots: beforeLawn } = await cpuModule('render-backups/animation_20261029/src/vegetation.js');
const median = (values) => [...values].sort((a, b) => a - b)[values.length >> 1];
const report = { date: new Date().toISOString(), scope: 'CPU/Node event-loop benchmarks only, no browser FPS or GPU measurement.', crowd: [], vegetation: [] };

function measureDraw(crowd) {
  const samples = [];
  for (let batch = 0; batch < 9; batch++) {
    const start = performance.now();
    for (let i = 0; i < 1000; i++) {
      for (const h of crowd.people) h.phase += .04;
      crowd.draw();
    }
    if (batch >= 2) samples.push((performance.now() - start) / 1000);
  }
  return median(samples);
}
function colourCopies(crowd) {
  crowd.draw(); let copies = 0;
  const meshes = Object.values(crowd.meshes), versions = meshes.map((m) => m.instanceColor?.version ?? 0);
  for (const mesh of meshes) {
    const put = mesh.setColorAt;
    mesh.setColorAt = function (...args) { copies++; return put.apply(this, args); };
  }
  for (let i = 0; i < 120; i++) { for (const h of crowd.people) h.phase += .04; crowd.draw(); }
  return { frames: 120, copies, bufferUpdates: meshes.reduce((n, m, i) => n + (m.instanceColor?.version ?? 0) - versions[i], 0) };
}
for (const people of [70, 110]) {
  const before = crowdFixture(BeforeCrowd, people), after = crowdFixture(Crowd, people);
  const result = { people, beforeMs: measureDraw(before), afterMs: measureDraw(after),
    coloursBefore: colourCopies(before), coloursAfter: colourCopies(after) };
  report.crowd.push(result); console.log(JSON.stringify(result));
}

const pause = (ms) => new Promise((done) => setTimeout(done, ms));
async function probe(build) {
  await pause(5);
  let last = performance.now(), worst = 0;
  const timer = setInterval(() => { const now = performance.now(); worst = Math.max(worst, now - last); last = now; }, 1);
  const start = performance.now();
  try {
    const points = await build(), elapsedMs = performance.now() - start;
    await pause(5); return { points, elapsedMs, heartbeatWorstMs: worst };
  } finally { clearInterval(timer); }
}
const scenarios = [{ name: 'synthetic dense lawn', meshes: [new THREE.Mesh(new THREE.PlaneGeometry(300, 300, 200, 200).rotateX(-Math.PI / 2))] }];
for (const file of ['tile_0_-1.glb', 'tile_0_0.glb']) {
  const bytes = await readFile('assets/casablanca_tiles/' + file);
  const gltf = await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
  gltf.scene.updateMatrixWorld(true);
  const meshes = []; gltf.scene.traverse((o) => { if (o.isMesh && /vegetation/.test(o.name)) meshes.push(o); });
  scenarios.push({ name: file, meshes });
}
for (const scenario of scenarios) {
  scenario.meshes.forEach((m) => m.updateMatrixWorld(true));
  const oldSamples = [], syncSamples = [], asyncSamples = [];
  // Warm the sampling paths before comparing 3 repetitions.
  beforeLawn(scenario.meshes, .001, 10); lawnSpots(scenario.meshes, .001, 10);
  for (let i = 0; i < 3; i++) {
    const a = await probe(() => beforeLawn(scenario.meshes, 1.2, 150000));
    const b = await probe(() => lawnSpots(scenario.meshes, 1.2, 150000));
    const priorYields = vegetationBuild.yields, priorWork = vegetationBuild.mainThreadMs;
    vegetationBuild.maxSliceMs = 0;
    const c = await probe(() => lawnSpotsAsync(scenario.meshes, 1.2, 150000));
    if (a.points.length !== c.points.length || !a.points.every((v, j) => v === b.points[j] && v === c.points[j])) throw new Error('placement parity failed');
    c.yields = vegetationBuild.yields - priorYields;
    c.mainWorkMs = vegetationBuild.mainThreadMs - priorWork;
    c.maxMainSliceMs = vegetationBuild.maxSliceMs;
    a.count = a.points.length / 3;
    delete a.points; delete b.points; delete c.points;
    oldSamples.push(a); syncSamples.push(b); asyncSamples.push(c);
  }
  const result = { name: scenario.name, triangles: scenario.meshes.reduce((n, m) => n + (m.geometry.index?.count ?? m.geometry.attributes.position.count) / 3, 0),
    points: oldSamples[0].count, beforeMs: median(oldSamples.map((s) => s.elapsedMs)),
    newSyncMs: median(syncSamples.map((s) => s.elapsedMs)), asyncElapsedMs: median(asyncSamples.map((s) => s.elapsedMs)),
    heartbeatBeforeMs: median(oldSamples.map((s) => s.heartbeatWorstMs)), heartbeatAfterMs: median(asyncSamples.map((s) => s.heartbeatWorstMs)),
    maxMainSliceMs: Math.max(...asyncSamples.map((s) => s.maxMainSliceMs)),
    oldSamples, syncSamples, asyncSamples, parity: 'All output coordinates identical as Float32' };
  report.vegetation.push(result);
  const { oldSamples: _a, syncSamples: _b, asyncSamples: _c, ...brief } = result; console.log(JSON.stringify(brief));
}
await writeFile('render-backups/animation_20261029/benchmark.json', JSON.stringify(report, null, 2) + '\n');
