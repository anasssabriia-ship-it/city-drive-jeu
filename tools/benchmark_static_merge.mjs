import { writeFile } from 'node:fs/promises';
import { mergeStatic } from '../src/meshUtils.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';
import { staticFixture } from '../tests/helpers/static-geometry.mjs';
const { mergeStatic: before } = await cpuModule('render-backups/streaming_20261029/src/meshUtils.js');
const source = staticFixture({ segments: 64, count: 6 });
function measure(merge) {
  const samples = [];
  for (let i = 0; i < 9; i++) {
    const root = source.clone(true);
    const start = performance.now(); merge(root);
    if (i >= 2) samples.push(performance.now() - start);
    for (const o of root.children) if (o.userData.ownGeometry) o.geometry.dispose();
  }
  return samples.sort((a, b) => a - b)[3];
}
const report = { scope: 'CPU microbenchmark, synthetic 6-piece building with plain Float32 geometry and normalized vertex colors; no GPU/FPS.',
  vertices: source.children.filter((o) => o.name.startsWith('piece')).reduce((n, o) => n + o.geometry.attributes.position.count, 0),
  medianBeforeMs: measure(before), medianAfterMs: measure(mergeStatic) };
console.log(JSON.stringify(report, null, 2));
await writeFile('render-backups/streaming_20261029/static-merge-benchmark.json', JSON.stringify(report, null, 2) + '\n');
