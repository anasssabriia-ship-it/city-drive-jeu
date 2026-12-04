import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { TiledCity, cityModule } from '../tests/helpers/cache-fixture.mjs';
import { BrowserWorker } from '../tests/helpers/browser-worker.mjs';
import { collisionBuilder } from '../src/collisionBuilder.js';
import { vegetationBuild } from '../src/vegetation.js';

// The actual tile preparation, collision worker and grass pipeline on real
// raw GLBs. No renderer, GPU, retexturing or street furniture is simulated.
const files = ['tile_0_-1.glb', 'tile_0_0.glb'];
const index = JSON.parse(await readFile('assets/casablanca_tiles/tiles.json', 'utf8')).tiles;
const infos = files.map((file) => { const { props, ...info } = index.find((t) => t.file === file); return info; });
const originalLoad = GLTFLoader.prototype.loadAsync;
let reads = 0;
GLTFLoader.prototype.loadAsync = async (url) => {
  reads++;
  const bytes = await readFile(url);
  return new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
};
collisionBuilder.workerFactory = () => new BrowserWorker(); collisionBuilder.disabled = false;
const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b), middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};
const report = { date: new Date().toISOString(), files,
  scope: 'Node CPU/timer only. Real raw GLBs, preparation, collision worker and grass. No renderer/GPU/FPS, furniture, retexturing or landmarks.', scenarios: [] };
const snapshots = new Map();
try {
  for (const memoryCacheMB of [0, 256]) {
    let uploads = 0;
    const city = new TiledCity(new THREE.Scene(), { memoryCacheMB,
      grass: { match: /vegetation/, density: 1.2, max: 150000 }, upload: async () => { uploads++; } });
    city.base = 'assets/casablanca_tiles/'; city.extraProps = [];
    const before = { reads, builds: collisionBuilder.stats.workerBuilds, jobs: vegetationBuild.jobs };
    const samples = [], unloadMs = [], first = new Map();
    for (let round = 0; round < 6; round++) for (const info of infos) {
      const start = performance.now(); await city.loadTile(info); const elapsed = performance.now() - start;
      const tile = city.loaded.get(info.file);
      if (!round) first.set(info.file, tile);
      else {
        samples.push(elapsed);
        if (memoryCacheMB) assert.equal(tile, first.get(info.file));
      }
      const heights = [];
      for (let iz = 1; iz <= 5; iz++) for (let ix = 1; ix <= 5; ix++) {
        const x = info.minX + (info.maxX - info.minX) * ix / 6;
        const z = info.minZ + (info.maxZ - info.minZ) * iz / 6;
        heights.push(city.collider.groundHeight(x, 1000, z, 0));
      }
      const snapshot = { heights, grass: tile.grass };
      if (!snapshots.has(info.file)) snapshots.set(info.file, snapshot);
      else assert.deepEqual(snapshot, snapshots.get(info.file));
      const end = performance.now(); city.unloadTile(info.file); unloadMs.push(performance.now() - end);
      assert.equal(city.scene.children.length, 0); assert.equal(city.collider.parts.size, 0);
      assert.ok(city.memoryCache.stats.retainedBytes <= city.memoryCache.stats.budgetBytes);
    }
    const result = { memoryCacheMB, visits: 12, measuredReturnVisits: samples.length,
      medianReturnMs: median(samples), maxReturnMs: Math.max(...samples), medianUnloadMs: median(unloadMs),
      medianReturnByFileMs: Object.fromEntries(files.map((file, index) => [file, median(samples.filter((_, i) => i % files.length === index))])),
      fileReads: reads - before.reads, collisionBuilds: collisionBuilder.stats.workerBuilds - before.builds,
      grassJobs: vegetationBuild.jobs - before.jobs, uploadHookCalls: uploads,
      cache: city.memoryCache.report(), samplesMs: samples };
    report.scenarios.push(result); console.log(JSON.stringify(result));
    city.clearMemoryCache(); assert.equal(city.memoryCache.stats.retainedBytes, 0);
  }
  assert.equal(collisionBuilder.stats.failures, 0);
  assert.equal(report.scenarios[0].fileReads, 12); assert.equal(report.scenarios[1].fileReads, 2);
  assert.equal(report.scenarios[1].cache.hits, 10);
  report.parity = 'All Float32 grass positions and 25 collision heights per tile identical on every visit.';
  report.preparation = cityModule.prepStats;
  await writeFile('render-backups/memory_cache_20261029/benchmark.json', JSON.stringify(report, null, 2) + '\n');
} finally { GLTFLoader.prototype.loadAsync = originalLoad; collisionBuilder.dispose(); }
