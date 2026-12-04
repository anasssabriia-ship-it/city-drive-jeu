import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { addChunkedInstances } from './meshUtils.js';
import { naturalMaterial } from './naturalMaterials.js';
import { insidePolygon } from './retexture.js';
import { inCornicheVegetationZone, cornicheScatteredKind, CORNICHE_PALM_URL, CORNICHE_PALM_HEIGHT } from './cornicheVegetation.js';

// Scatters plant models over the surfaces of the given meshes (parks, green
// areas...), drawn as instanced meshes.
//
// config: { match: /regex/ (mesh names), density: plants per m², max,
//           plants: [{ url, height, weight }],
//           inside?: [polygon...] (only there; polygon = [[x, z], ...]),
//           outside?: [polygon...] (not there) }
// skip(x, z) can veto a spot (e.g. under a monument). Plants are added to parent.
export async function scatterPlants(parent, meshes, config, skip = () => false) {
  const surfaces = meshes.filter((m) => config.match.test(m.name));
  // (each polygon's box first: the zones without trees are many, and big)
  const box = (poly) => {
    const xs = poly.map((q) => q[0]), zs = poly.map((q) => q[1]);
    return [Math.min(...xs), Math.max(...xs), Math.min(...zs), Math.max(...zs)];
  };
  const outside = (config.outside ?? []).map((poly) => ({ poly, b: box(poly) }));
  const away = (x, z) => !outside.some(({ poly, b }) => x >= b[0] && x <= b[1] && z >= b[2] && z <= b[3] && insidePolygon(poly, x, z));
  const keep = config.inside
    ? (x, z) => !skip(x, z) && away(x, z) && config.inside.some((poly) => insidePolygon(poly, x, z))
    : (x, z) => !skip(x, z) && away(x, z);
  // With zones, only sample the triangles inside them (the terrain is huge)
  const nearZone = config.inside ? (x, z) => config.inside.some((poly) => insidePolygon(poly, x, z)) : null;
  const spots = await sampleSurfacesAsync(surfaces, config.density, config.max ?? 1000, (x, z) => !keep(x, z), nearZone);
  if (!spots.length) return;

  const definitions = [...config.plants];
  const replacement = spots.some(p=>inCornicheVegetationZone(p.x,p.z)) ? definitions.length : -1;
  if(replacement>=0)definitions.push({url:CORNICHE_PALM_URL,height:CORNICHE_PALM_HEIGHT,weight:0});
  const kinds = await Promise.all(definitions.map(cachedPlant));
  const totalWeight = config.plants.reduce((s, p) => s + (p.weight ?? 1), 0);
  const random = mulberry32(7);
  const byKind = kinds.map(() => []);
  for (const spot of spots) {
    let r = random() * totalWeight;
    let k = 0;
    while (r > (config.plants[k].weight ?? 1)) r -= config.plants[k++].weight ?? 1;
    byKind[k].push(spot);
  }

  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0);
  const scale = new THREE.Vector3();
  const placedByKind = kinds.map(()=>[]);
  kinds.forEach((kind, k) => {
    // Consume the original two random draws even for removed/replaced trees:
    // plants outside this corridor retain their exact former transforms.
    for(const p of byKind[k]){
      const jitter=0.8+random()*0.4, yaw=random()*Math.PI*2;
      const edit=cornicheScatteredKind(definitions[k].url,p.x,p.z);
      if(edit==='remove')continue;
      const target=edit==='palm'&&replacement>=0?replacement:k,s=kinds[target].scale*jitter;
      q.setFromAxisAngle(up,yaw);
      placedByKind[target].push(new THREE.Matrix4().compose(p,q,scale.set(s,s,s)));
    }
  });
  kinds.forEach((kind,k)=>{
    const placed=placedByKind[k];if(!placed.length)return;
    for(const part of kind.parts)addChunkedInstances(parent,part.geometry,part.material,
      placed.map(pm=>pm.clone().multiply(part.matrix)),200,{lod:part.lod});
  });
}

// Spots on the meshes' upward-facing triangles (lawns), area weighted, as
// x, y, z triples: the grass field's tufts (grass.js)
export function lawnSpots(meshes, density, max) {
  return sampleSurfaces(meshes, density, max, () => false, null, true);
}

// Same deterministic placement, with time for animation between CPU slices.
// The meshes must remain unchanged until the returned promise settles.
export async function lawnSpotsAsync(meshes, density, max) {
  return sampleSurfacesAsync(meshes, density, max, () => false, null, true);
}

export const vegetationBuild = { jobs: 0, yields: 0, mainThreadMs: 0, maxSliceMs: 0 };

function sampleSurfaces(...args) {
  const steps = sampleSurfaceSteps(...args);
  let step;
  do { step = steps.next(); } while (!step.done);
  return step.value;
}

async function sampleSurfacesAsync(...args) {
  const steps = sampleSurfaceSteps(...args);
  vegetationBuild.jobs++;
  while (true) {
    const start = performance.now();
    let step, ms;
    do { step = steps.next(); ms = performance.now() - start; } while (!step.done && ms < 4);
    vegetationBuild.mainThreadMs += ms;
    vegetationBuild.maxSliceMs = Math.max(vegetationBuild.maxSliceMs, ms);
    if (step.done) return step.value;
    vegetationBuild.yields++;
    if (typeof requestAnimationFrame === 'function' && !globalThis.document?.hidden)
      await new Promise(resolve=>requestAnimationFrame(()=>setTimeout(resolve,0)));
    else if (globalThis.scheduler?.yield) await globalThis.scheduler.yield();
    else await new Promise((resolve) => setTimeout(resolve, 0));
  }
}

const plantCache = new Map();
// A plant model ({ parts, scale }: scale makes it def.height tall); the
// geometries and textures are loaded once per file, whatever the height.
export async function cachedPlant(def) {
  if (!plantCache.has(def.url)) plantCache.set(def.url, loadPlant(def.url));
  const plant = await plantCache.get(def.url);
  return { parts: plant.parts, scale: def.height ? def.height / plant.height : 1 };   // (no height: as modelled)
}

// A plant model, base at the origin. Models with two levels of detail
// (root nodes lod0, lod1 and maybe lod2: tools/prepare_plants.py,
// add_plant_lod2.py) give parts with lod: { level, last } (tiles.js shows
// each level in its distance range).
const LEVELS = { lod0: 0, lod1: 1, lod2: 2 };
async function loadPlant(url) {
  const gltf = await new GLTFLoader().loadAsync(url);
  gltf.scene.updateMatrixWorld(true);
  const near = gltf.scene.getObjectByName('lod0');
  const box = new THREE.Box3().setFromObject(near ?? gltf.scene);
  // (a node 'foot' marks the trunk's foot of a leaning tree: it stands on the
  // spot, not its box's middle, which a palm's lean puts metres away)
  const foot = gltf.scene.getObjectByName('foot');
  const fp = foot ? foot.getWorldPosition(new THREE.Vector3()) : null;
  const base = new THREE.Matrix4().makeTranslation(
    fp ? -fp.x : -(box.min.x + box.max.x) / 2,
    -box.min.y,
    fp ? -fp.z : -(box.min.z + box.max.z) / 2,
  );
  const parts = [];
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const mat = o.material;
    for (const material of [].concat(mat)) naturalMaterial(material);
    let level;
    for (let p = o; p && level === undefined; p = p.parent) level = LEVELS[p.name];
    parts.push({ geometry: o.geometry, material: mat, matrix: base.clone().multiply(o.matrixWorld), lod: level === undefined ? undefined : { level } });
  });
  const last = Math.max(...parts.map((p) => p.lod?.level ?? 0));
  for (const p of parts) if (p.lod) p.lod.last = p.lod.level === last;
  return { parts, height: box.max.y - box.min.y };
}

// Random points on the meshes' upward-facing triangles, area weighted.
// triFilter(x, z) on a triangle's center can exclude it before sampling.
function* sampleSurfaceSteps(meshes, density, max, skip, triFilter = null, flatten = false) {
  // Ten doubles per accepted triangle, replacing an object and three retained
  // Vector3s. Float64 preserves the original cumulative areas and coordinates.
  let tris = new Float64Array(0), triangleCount = 0;
  let total = 0;
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const n = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3();
  const point = new THREE.Vector3();
  for (const mesh of meshes) {
    const pos = mesh.geometry.attributes.position;
    const idx = mesh.geometry.index;
    const length = idx?.count ?? pos.count;
    for (let t = 0; t < length; t += 3) {
      if (t && t % 1536 === 0) yield;
      a.fromBufferAttribute(pos, idx ? idx.getX(t) : t).applyMatrix4(mesh.matrixWorld);
      b.fromBufferAttribute(pos, idx ? idx.getX(t + 1) : t + 1).applyMatrix4(mesh.matrixWorld);
      c.fromBufferAttribute(pos, idx ? idx.getX(t + 2) : t + 2).applyMatrix4(mesh.matrixWorld);
      n.crossVectors(ab.subVectors(b, a), ac.subVectors(c, a));
      const area = n.length() / 2;
      if (area < 1e-3 || Math.abs(n.normalize().y) < 0.7) continue;
      if (triFilter && !triFilter((a.x + b.x + c.x) / 3, (a.z + b.z + c.z) / 3)) continue;
      total += area;
      const offset = triangleCount * 10;
      if (offset === tris.length) {
        const grown = new Float64Array(Math.max(2560, tris.length * 2));
        grown.set(tris); tris = grown;
      }
      a.toArray(tris, offset); b.toArray(tris, offset + 3); c.toArray(tris, offset + 6);
      tris[offset + 9] = total; triangleCount++;
    }
    yield;
  }
  const count = Math.min(max, Math.round(total * density));
  const random = mulberry32(42);
  const spots = [];
  const outputCount = count > 0 ? Math.ceil(count) : 0;
  const out = flatten ? new Float32Array(outputCount * 3) : null;
  let kept = 0;
  for (let i = 0; i < count; i++) {
    if (i && i % 512 === 0) yield;
    const r = random() * total;
    let lo = 0;
    let hi = triangleCount - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (tris[mid * 10 + 9] < r) lo = mid + 1;
      else hi = mid;
    }
    const offset = lo * 10;
    a.fromArray(tris, offset); b.fromArray(tris, offset + 3); c.fromArray(tris, offset + 6);
    let u = random();
    let v = random();
    if (u + v > 1) { u = 1 - u; v = 1 - v; }
    point.copy(a).addScaledVector(ab.subVectors(b, a), u).addScaledVector(ac.subVectors(c, a), v);
    if (!skip(point.x, point.z)) {
      if (flatten) {
        out[kept * 3] = point.x; out[kept * 3 + 1] = point.y; out[kept * 3 + 2] = point.z;
        kept++;
      } else spots.push(point.clone());
    }
  }
  return flatten ? (kept === outputCount ? out : out.subarray(0, kept * 3)) : spots;
}

function mulberry32(seed) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
