// Actual raw city tiles, real worker entry through a Node worker_threads bridge.
// This measures main-thread availability, not browser FPS or GPU rendering.
import { writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { WorldCollider } from '../src/collision.js';
import { CollisionBuilder } from '../src/collisionBuilder.js';
import { BrowserWorker } from '../tests/helpers/browser-worker.mjs';
import { tileGeometry } from '../tests/helpers/tile-geometry.mjs';

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const median = (values) => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
async function probe(build) {
  await pause(5);
  let last = performance.now(), worst = 0;
  const heartbeat = setInterval(() => { const now = performance.now(); worst = Math.max(worst, now - last); last = now; }, 1);
  const start = performance.now();
  try {
    const collider = await build();
    const elapsedMs = performance.now() - start;
    await pause(5);
    return { collider, elapsedMs, heartbeatWorstMs: worst };
  } finally { clearInterval(heartbeat); }
}
const builder = new CollisionBuilder({ workerFactory: () => new BrowserWorker() });
const report = { date: new Date().toISOString(), runtime: process.version,
  scope: 'Raw tile collision geometry; real worker through Node adapter. No city preparation, GPU or full-game FPS.', results: [] };
try {
  // Cold module loading is allowed to take longer; it does not run on the main
  // thread. Warm tests then reuse the same worker, as the game does.
  const first = await tileGeometry('tile_0_0.glb');
  const cold = await probe(() => builder.build(first));
  report.coldWorker = { elapsedMs: cold.elapsedMs, heartbeatWorstMs: cold.heartbeatWorstMs, ...builder.stats };
  for (const file of ['tile_0_-1.glb', 'tile_7_-5.glb', 'tile_0_0.glb']) {
    const source = await tileGeometry(file);
    const oldSamples = [], newSamples = [];
    for (let trial = 0; trial < 3; trial++) {
      const beforeGeo = source.clone(), afterGeo = source.clone();
      const before = await probe(() => new WorldCollider(beforeGeo));
      const previousMain = builder.stats.mainThreadMs;
      builder.stats.maxMainThreadMs = 0;
      const after = await probe(() => builder.build(afterGeo));
      after.mainThreadMs = builder.stats.mainThreadMs - previousMain;
      after.maxMainThreadMs = builder.stats.maxMainThreadMs;
      // Compare ray, ground and sphere queries on unchanged geometry.
      for (let i = 0; i < 512; i++) {
        const box = before.collider.bounds;
        const x = box.min.x + (box.max.x - box.min.x) * ((i * 173 % 509) / 509);
        const z = box.min.z + (box.max.z - box.min.z) * ((i * 73 % 503) / 503);
        const origin = new THREE.Vector3(x, 15 + i % 50, z);
        const direction = new THREE.Vector3(Math.sin(i), -.8, Math.cos(i)).normalize();
        const a = before.collider.raycast(origin, direction, 400), b = after.collider.raycast(origin, direction, 400);
        if (a !== b) throw new Error(`${file}: ray parity failed`);
        if (before.collider.groundHeight(x, 100, z, 1) !== after.collider.groundHeight(x, 100, z, 1)) throw new Error(`${file}: ground parity failed`);
        const pa = origin.clone(), pb = origin.clone();
        if (before.collider.pushSphere(pa, .7) !== after.collider.pushSphere(pb, .7) || pa.distanceTo(pb) > 1e-9) throw new Error(`${file}: sphere parity failed`);
      }
      delete before.collider; delete after.collider;
      oldSamples.push(before); newSamples.push(after);
    }
    const result = { file, triangles: source.attributes.position.count / 3,
      medianBeforeMs: median(oldSamples.map((s) => s.elapsedMs)),
      medianWorkerElapsedMs: median(newSamples.map((s) => s.elapsedMs)),
      medianAfterMainThreadMs: median(newSamples.map((s) => s.mainThreadMs)),
      maxAfterMainSectionMs: Math.max(...newSamples.map((s) => s.maxMainThreadMs)),
      medianHeartbeatBeforeMs: median(oldSamples.map((s) => s.heartbeatWorstMs)),
      medianHeartbeatAfterMs: median(newSamples.map((s) => s.heartbeatWorstMs)),
      parity: '1536 rays + 1536 ground heights + 1536 sphere queries matched', oldSamples, newSamples };
    report.results.push(result);
    const { oldSamples: _old, newSamples: _new, ...brief } = result;
    console.log(JSON.stringify(brief));
  }
  report.workerStats = builder.stats;
  await writeFile('render-backups/streaming_20261029/benchmark.json', JSON.stringify(report, null, 2) + '\n');
} finally { builder.dispose(); }
