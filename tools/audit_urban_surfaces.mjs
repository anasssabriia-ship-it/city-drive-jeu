import { readFile, writeFile, mkdir } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { cpuModule } from '../tests/helpers/cpu-modules.mjs';
const output = 'render-backups/urban_surfaces_20261029';
await mkdir(output, { recursive: true });
THREE.TextureLoader.prototype.load = () => new THREE.Texture();
const network = JSON.parse(await readFile('assets/roads.json', 'utf8'));
const mode = process.argv[2] ?? 'before';
const { retexture, setStreets } = await cpuModule(mode === 'before'
  ? output + '/src/retexture.js' : 'src/retexture.js');
setStreets(network);
const rule = { match: /sidewalks/, texture: 'assets/textures/sidewalk/paving_grey.jpg', size: [3, 3.09],
  ...(mode === 'before' ? { fromCurb: true } : { worldSpace: true, upward: true }),
  wall: { texture: 'assets/textures/sidewalk/curb_grey.jpg', size: [3, .15] } };
const files = ['tile_-1_0.glb', 'tile_0_0.glb', 'tile_-1_-1.glb', 'tile_0_-1.glb',
  'tile_-2_0.glb', 'tile_-2_-1.glb', 'tile_-3_0.glb', 'tile_0_-2.glb'];
const report = { mode, scope: 'Raw tile sidewalks, before city replacement/cut zones. UV continuity and physical texture stretch; no full-game render.', tiles: [] };
const allVertices = new Map();
for (const file of files) {
  const bytes = await readFile('assets/casablanca_tiles/' + file);
  const root = (await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '')).scene;
  root.updateMatrixWorld(true);
  const record = { file, topTriangles: 0, reversedTopTriangles: 0, duplicateTopTriangles: 0, distortedTriangles: 0, degenerateUV: 0, mismatchedVertices: 0, repeatedVertices: 0, curbFootHeights: {}, roadHeights: {}, examples: [] };
  const topFaces = new Set();
  const meshes = []; root.traverse((o) => { if (o.isMesh) meshes.push(o); });
  for (const m of meshes) {
    if (/roads_(?!pedestrian)/.test(m.name)) {
      const p = m.geometry.attributes.position, v = new THREE.Vector3();
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); record.roadHeights[v.y.toFixed(3)] = (record.roadHeights[v.y.toFixed(3)] ?? 0) + 1; }
    }
    if (!/sidewalks/.test(m.name)) continue;
    retexture(m, [rule]);
    const p = m.geometry.attributes.position, uv = m.geometry.attributes.uv;
    for (let i = 0; i < p.count; i += 3) {
      const v = [0,1,2].map((k) => new THREE.Vector3().fromBufferAttribute(p, i + k).applyMatrix4(m.matrixWorld));
      const n = new THREE.Vector3().crossVectors(v[1].clone().sub(v[0]), v[2].clone().sub(v[0])).normalize();
      if (Math.abs(n.y) < .7) {
        const lo = Math.min(...v.map((q) => q.y)); record.curbFootHeights[lo.toFixed(3)] = (record.curbFootHeights[lo.toFixed(3)] ?? 0) + 1; continue;
      }
      record.topTriangles++;
      if (n.y<0) record.reversedTopTriangles++;
      const faceKey=v.map(q=>q.toArray().map(x=>x.toFixed(4)).join(',')).sort().join(';');
      if(topFaces.has(faceKey))record.duplicateTopTriangles++;else topFaces.add(faceKey);
      for (let k = 0; k < 3; k++) {
        const key = v[k].toArray().map((x) => x.toFixed(3)).join(',');
        const u = [uv.getX(i+k), uv.getY(i+k)], prior = allVertices.get(key);
        if (prior) {
          record.repeatedVertices++;
          if (u.some((x,j) => Math.abs((x-prior[j])-Math.round(x-prior[j])) > .001)) {
            record.mismatchedVertices++;
            if (record.examples.length < 3) record.examples.push({ point: v[k].toArray(), uv: u, otherUV: prior });
          }
        } else allVertices.set(key, u);
      }
      // Jacobian of texture metres relative to horizontal world metres.
      const ex = v[1].x-v[0].x, ez = v[1].z-v[0].z, fx = v[2].x-v[0].x, fz = v[2].z-v[0].z;
      const det = ex*fz-fx*ez; if (Math.abs(det) < 1e-9) continue;
      const du = (uv.getX(i+1)-uv.getX(i))*3, dv = (uv.getY(i+1)-uv.getY(i))*3.09;
      const eu = (uv.getX(i+2)-uv.getX(i))*3, ev = (uv.getY(i+2)-uv.getY(i))*3.09;
      const a=(du*fz-eu*ez)/det,b=(eu*ex-du*fx)/det,c=(dv*fz-ev*ez)/det,d=(ev*ex-dv*fx)/det;
      const trace=a*a+b*b+c*c+d*d, determinant=(a*d-b*c)**2;
      const hi=Math.sqrt((trace+Math.sqrt(Math.max(0,trace*trace-4*determinant)))/2);
      const lo=hi ? Math.abs(a*d-b*c)/hi : 0;
      if (lo < .5 || hi > 2) record.distortedTriangles++;
      if (lo < .01) record.degenerateUV++;
    }
  }
  report.tiles.push(record);
  console.log(JSON.stringify({ ...record, examples: undefined }));
}
report.total = Object.fromEntries(['topTriangles','reversedTopTriangles','duplicateTopTriangles','distortedTriangles','degenerateUV','mismatchedVertices','repeatedVertices'].map((key) => [key, report.tiles.reduce((sum,t) => sum+t[key],0)]));
await writeFile(output + '/audit-' + mode + '.json', JSON.stringify(report,null,2)+'\n');
console.log('TOTAL', JSON.stringify(report.total));
