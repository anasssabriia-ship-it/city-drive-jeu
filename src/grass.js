import * as THREE from 'three';
import { roadHeightSampler } from './curbDetails.js';
import { cachedPlant, lawnSpotsAsync } from './vegetation.js';

// Grass tufts on the lawns, around the camera only: each tile keeps dense
// spots on its lawns (tiles.js, options.grass), and the field draws the
// ones within `radius`, placed again when the focus has moved `step` m.
// A few instanced meshes (one per tuft model and part), whatever the city.
//
// options.grass: { match: /regex/ (lawn meshes), density: tufts per m²,
//                  max: per tile, height: m, radius: m, step: m,
//                  kinds: [url...] (plant models, see vegetation.js) }
export class GrassField {
  constructor(scene, options) {
    this.scene = scene;
    this.options = options;
    this.at = null;
    this.staticSources = [];
    this.hiddenBy = new WeakMap();   // (per spot array: 0 unknown, 1 shown, 2 under a raised lawn)
  }

  async load() {
    const o = this.options;
    const kinds = await Promise.all(o.kinds.map((url) => cachedPlant({ url, height: o.height })));
    // room for every spot within the radius at full density
    const room = Math.ceil(Math.PI * o.radius * o.radius * o.density * 1.3 / kinds.length) + 16;
    this.kinds = kinds.map((kind) => ({
      scale: kind.scale,
      parts: kind.parts.map((part) => {
        const inst = new THREE.InstancedMesh(part.geometry, part.material, room);
        inst.count = 0;
        inst.frustumCulled = false;
        inst.castShadow = false;
        inst.receiveShadow = true;
        inst.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        this.scene.add(inst);
        return { inst, matrix: part.matrix };
      }),
      room,
    }));
    return this;
  }

  // Reuse this same tuft pool on raised medians: previously only streamed
  // map lawns supplied points, so the boulevard's central lawn stayed flat.
  async addSurfaces(meshes,{max=12000,heightScale=.45}={}) {
    for(const mesh of meshes){
      mesh.updateMatrixWorld(true);
      const bounds=new THREE.Box3().setFromObject(mesh);
      const grass=await lawnSpotsAsync([mesh],this.options.density,max);
      this.staticSources.push({static:true,heightScale,grass,
        height:roadHeightSampler([mesh]),
        info:{minX:bounds.min.x,maxX:bounds.max.x,minZ:bounds.min.z,maxZ:bounds.max.z}});
    }
    this.hiddenBy=new WeakMap();   // (new raised lawns: every spot checked again)
    this.at=null;
  }

  // tiles: the loaded tiles ({ info, grass: Float32Array x, y, z, ... })
  update(position, tiles, revision = 0) {
    const o = this.options;
    const n = tiles.size + this.staticSources.length;
    if (this.at && this.at.n === n && this.at.revision === revision && Math.hypot(this.at.x - position.x, this.at.z - position.z) < o.step) return;
    this.at = { x: position.x, z: position.z, n, revision };
    const r2 = o.radius * o.radius;
    const counts = this.kinds.map(() => 0);
    const m = new THREE.Matrix4();
    const transformed = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const s = new THREE.Vector3();
    const p = new THREE.Vector3();
    const up = new THREE.Vector3(0, 1, 0);
    function* sources(staticSources){yield* staticSources;yield* tiles.values();}
    for (const tile of sources(this.staticSources)) {
      const g = tile.grass;
      const b = tile.info;
      if (!g || position.x < b.minX - o.radius || position.x > b.maxX + o.radius
        || position.z < b.minZ - o.radius || position.z > b.maxZ + o.radius) continue;
      // (2026-11-09) only the grid cells within the radius are visited, and whether a spot is under a raised
      // lawn is worked out once per spot: walking every spot of every near tile (up to 150 000 each) and sampling
      // the medians' height for each, every 2 m, took up to 0.58 s in one frame (CPU profile, Twin Center drive)
      const grid = gridOf(tile);
      let hidden = null;
      if (!tile.static) { hidden = this.hiddenBy.get(g); if (!hidden) this.hiddenBy.set(g, hidden = new Uint8Array(g.length / 3)); }
      const c0 = Math.floor((position.x - o.radius) / CELL), c1 = Math.floor((position.x + o.radius) / CELL);
      const r0 = Math.floor((position.z - o.radius) / CELL), r1 = Math.floor((position.z + o.radius) / CELL);
      const picked = [];
      for (let cx = c0; cx <= c1; cx++) for (let cz = r0; cz <= r1; cz++) {
        const list = grid.get(cx * 100003 + cz);
        if (list) for (const j of list) picked.push(j);
      }
      picked.sort((a, b) => a - b);   // (the spots' own order, as before the grid: same slots, same result)
      {
        for (const j of picked) {
          const i = j * 3;
          const dx = g[i] - position.x, dz = g[i + 2] - position.z;
          if (dx * dx + dz * dz > r2) continue;
          if (hidden) {
            if (hidden[j] === 0) {
              hidden[j] = this.staticSources.some((source) => {
                const sb = source.info; if (g[i] < sb.minX || g[i] > sb.maxX || g[i + 2] < sb.minZ || g[i + 2] > sb.maxZ) return false;
                const y = source.height.height(g[i], g[i + 2]); return y !== null && y >= g[i + 1] - .02;
              }) ? 2 : 1;
            }
            if (hidden[j] === 2) continue;
          }
          // the same tuft, turn and size at a spot every time (from its position)
          const h = hash(g[i], g[i + 2]);
          const k = Math.floor(h * this.kinds.length) % this.kinds.length;
          const kind = this.kinds[k];
          if (counts[k] >= kind.room) continue;
          q.setFromAxisAngle(up, h * 997 % (Math.PI * 2));
          const sc = kind.scale * (0.75 + (h * 7919 % 1) * 0.5) * (tile.heightScale??1);
          m.compose(p.set(g[i], g[i + 1], g[i + 2]), q, s.set(sc, sc, sc));
          for (const part of kind.parts) part.inst.setMatrixAt(counts[k], transformed.multiplyMatrices(m, part.matrix));
          counts[k]++;
        }
      }
    }
    this.kinds.forEach((kind, k) => {
      for (const part of kind.parts) {
        part.inst.count = counts[k];
        part.inst.instanceMatrix.needsUpdate = true;
      }
    });
  }
}

// A tile's grass spots by CELL m grid cell (built once per spot array)
const CELL = 24;
const grids = new WeakMap();
function gridOf(tile) {
  const g = tile.grass;
  let grid = grids.get(g);
  if (grid) return grid;
  grid = new Map();
  for (let j = 0; j < g.length / 3; j++) {
    const key = Math.floor(g[j * 3] / CELL) * 100003 + Math.floor(g[j * 3 + 2] / CELL);
    let list = grid.get(key);
    if (!list) grid.set(key, list = []);
    list.push(j);
  }
  grids.set(g, grid);
  return grid;
}

function hash(x, z) {
  const v = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453;
  return v - Math.floor(v);
}
