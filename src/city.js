import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { sourceMaterialTable, sharedLodMaterials } from './lodMaterials.js';
import { createLandmarkLod } from './buildingLods.js';
import { collisionBuilder } from './collisionBuilder.js';
import { MeshBVH } from 'three-mesh-bvh';
import { WorldCollider } from './collision.js';
import { triangleIndices, trianglePieces, keepTriangles } from './meshUtils.js';
import { getGroundWarp } from './groundWarp.js';
import { retexture } from './retexture.js';
import { prepareNearbyFacadeDetails } from './nearbyFacadeDetails.js';
import { PolygonIndex } from './polygonIndex.js';
import { landmarkLook, shopWindows } from './landmarkLook.js';
import { flagWave } from './flagWave.js';
import { scatterPlants } from './vegetation.js';
import { buildStreetProps, buildRoofProps, buildFacadeProps, buildFacadeBands, buildCurbDetails, PLACED_TREE, PLACED_PROP } from './props.js';

// Export glitches some models have (removeGlitches option): huge non-floor
// triangles crossing the scene, and long thin slanted slivers (real thin
// parts like curbs are vertical). A long building's wall is not one: upright
// and no bigger than a building (the Marina Center's front, 58 m, was lost).
const STRAY_EDGE = 36;
const WALL_SPAN = 200;      // m: an upright triangle at most this long...
const WALL_HEIGHT = 80;     // m: ...and this tall is a wall, kept
const SLIVER_EDGE = 6;
const SLIVER_THINNESS = 0.05; // area / longest edge²

// scale: model units to meters (0.01 for centimeters, 0.0254 for inches).
// landmarks: detailed models placed over the city, see loadLandmark(). City
// buildings they cover are removed.
// textures: rules to replace flat colors with textures, see retexture.js.
// plants: vegetation scattered over some surfaces, see vegetation.js.
// treeZones: [{ zone, trees }] street trees in a zone (polygon or rectangle,
// first match) removed (trees: null) or turned into 'ficus' (big leafy
// tree), 'palm' or 'palm_small'.
// clearPropZones: polygons whose street props are removed (traffic lights
// kept), e.g. under the planted medians laid over the map's sidewalks.
export async function loadCity(scene, url, options = {}) {
  const [gltf, landmarks] = await Promise.all([
    new GLTFLoader().loadAsync(url),
    loadLandmarks(options.landmarks ?? []),
  ]);
  const city = gltf.scene;
  city.scale.setScalar(options.scale ?? 1);
  city.updateMatrixWorld(true);
  // Street furniture written next to the model by tools/crop_city.py
  const props = await fetch(url.replace(/\.glb$/, '.props.json')).then((r) => (r.ok ? r.json() : [])).catch(() => []);

  const soups = await prepareCityPart(city, options, landmarks, scene, props);
  for (const l of landmarks) soups.push(...l.soups);
  scene.add(city, ...landmarks.map((l) => l.root));
  return {
    collider: new WorldCollider(mergeSoups(soups)),
    bounds: new THREE.Box3().setFromObject(city),
  };
}

// Loads and places landmarks (see loadLandmark), with what's needed to cut
// them into city parts and to collide with them.
// reload: a landmark loaded before again (its footprint and bounds kept: not recomputed)
export async function loadLandmarks(defs, { reload = false } = {}) {
  const placed = await Promise.all(defs.map(loadLandmark));
  return Promise.all(placed.map(async (p) => {
    const meshes = [];
    p.root.traverse((o) => { if (o.isMesh && !p.colliders?.includes(o)) meshes.push(o); });
    for (const m of meshes) {
      m.castShadow = true;
      m.receiveShadow = true;
    }
    // Collide with the light stand-in when there is one
    const solid = p.collisionMeshes ?? p.colliders ?? meshes;
    if (reload) return { ...p, soups: await worldSoups(solid) };
    return {
      ...p,
      bvh: await footprint(solid),
      minY: p.groundY + COVER_HEIGHT,
      bounds: new THREE.Box3().setFromObject(p.root),
      soups: await worldSoups(solid),
    };
  }));
}

// Let the animation callback paint before continuing streamed geometry work.
const yieldFrame = () => new Promise((resolve) => (document.hidden ? setTimeout(resolve, 0) : requestAnimationFrame(() => setTimeout(resolve, 0))));
// A yield only once ms of work have passed since the last one: many small steps
// in a row, without a frame's worth of waiting after each
function yieldSoon(ms = 4) {
  let last = performance.now();
  return async () => {
    if (performance.now() - last < ms) return;
    await yieldFrame();
    last = performance.now();
  };
}

// Time spent per preparation step (ms), for profiling
export const prepStats = {};
const stat = (name, t0) => { prepStats[name] = (prepStats[name] ?? 0) + performance.now() - t0; };

// Cleans up a loaded city (or a tile of one): glitches, buildings under
// landmarks, textures, plants, street furniture (streetProps, see props.js)
// and rooftop equipment (added to plantParent). Returns the world-space
// triangles for collisions.
export async function prepareCityPart(root, {
  removeGlitches = false, textures = null, plants = null, roofProps = false, replaceZones = [], lowerZones = [],
  treeZones = [], cutZones = [], clearPropZones = [], sinkZones = [],
} = {}, landmarks = [], plantParent = root, streetProps = []) {
  const edges = [];
  const meshes = [];
  root.traverse((o) => {
    if (o.isLine || o.isPoints) edges.push(o);
    else if (o.isMesh) meshes.push(o);
  });
  // SketchUp edge outlines: noisy at a distance and not needed
  for (const e of edges) e.removeFromParent();

  let t0 = performance.now();
  const area = new THREE.Box3().setFromObject(root);
  const nearby = landmarks.filter((l) => l.bounds.intersectsBox(area));
  // Zones whose buildings are replaced by detailed models (detailedBuildings.js)
  const zones = replaceZones.filter((zone) => {
    const [x0, x1, z0, z1] = zoneBounds(zone.zone ?? zone);
    return area.max.x >= x0 && area.min.x <= x1 && area.max.z >= z0 && area.min.z <= z1;
  });
  // Zones whose buildings are lowered (detailed models stand in front of
  // their walls and hide them; the lowered blocks fill in behind)
  const lowered = lowerZones.filter(({ zone }) => {
    const [x0, x1, z0, z1] = zoneBounds(zone);
    return area.max.x >= x0 && area.min.x <= x1 && area.max.z >= z0 && area.min.z <= z1;
  });
  // Zones whose ground was let down (Anfa Place): their buildings go down with it
  const sunk = sinkZones.filter(({ zone }) => {
    const [x0, x1, z0, z1] = zoneBounds(zone);
    return area.max.x >= x0 && area.min.x <= x1 && area.max.z >= z0 && area.min.z <= z1;
  });
  // Holes in the ground (underpass cuttings): convex polygons
  const cuts = cutZones.filter((poly) => {
    const [x0, x1, z0, z1] = zoneBounds(poly);
    return area.max.x >= x0 && area.min.x <= x1 && area.max.z >= z0 && area.min.z <= z1;
  });
  // (a frame drawn between the steps: tiles load as one plays, see yieldSoon)
  const soon = yieldSoon();
  if (cuts.length) {
    // (cutMarkings, 2026-11-09 : certains polygones ne retirent que la peinture de la carte, pas la chaussée)
    for (const mesh of meshes) {
      if (/buildings/.test(mesh.name)) continue;
      const cc = /markings/.test(mesh.name) ? cuts : cuts.filter((c) => !c.markingsOnly);
      if (cc.length) { await cutHoles(mesh, cc, soon); await soon(); }
    }
  }
  // The ground let down along the corniche by Anfa Place (its street props below too)
  const groundWarp = getGroundWarp();
  if (groundWarp) {
    warpCityMeshes(meshes, groundWarp, sinkZones);
    streetProps = streetProps.map((item) => {
      const w = groundWarp(item[1], item[3]);
      return w ? [item[0], item[1], item[2] - w, ...item.slice(3)] : item;
    });
  }
  for (const mesh of meshes) {
    if (zones.length && /buildings/.test(mesh.name)) await removeBuildingsInZones(mesh, zones);
    if (lowered.length && /buildings/.test(mesh.name)) lowerBuildingsInZones(mesh, lowered);
    if (sunk.length && /buildings/.test(mesh.name)) sinkBuildingsInZones(mesh, sunk);
    await soon();
    if (removeGlitches) removeStrayTriangles(mesh);
    for (const l of nearby) {
      if (l.replace.test(mesh.name)) removeCoveredTriangles(mesh, l.bvh, l.minY, l.bounds);
      await soon();
    }
  }
  stat('landmarks', t0);
  t0 = performance.now();
  if (textures) {
    for (const mesh of meshes) {
      retexture(mesh, textures);
      await soon();
    }
    await yieldFrame();
    mergeBuildings(root, meshes);
    await yieldFrame();
  }
  stat('retexture', t0);
  t0 = performance.now();
  if (plants) {
    const ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
    const underLandmark = (x, z) => nearby.some((l) => {
      ray.origin.set(x, 1e4, z);
      return l.bvh.raycastFirst(ray, THREE.DoubleSide) !== null;
    });
    for (const config of [].concat(plants)) await scatterPlants(plantParent, meshes, config, underLandmark);
  }

  stat('plants', t0);
  t0 = performance.now();
  const propSoups = [];
  if (streetProps.length) {
    const ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
    // (Trees and street furniture placed by hand stay, even on a landmark's grounds)
    // (Traffic lights stay on the medians laid over the sidewalks: clearPropZones)
    const cleared = clearPropZones.map((zone) => ({ zone, b: zoneBounds(zone) }))
      .filter(({ b }) => area.max.x >= b[0] && area.min.x <= b[1] && area.max.z >= b[2] && area.min.z <= b[3]);
    // zones d'arbres touchant cette partie, cherchées une fois (2026-11-06 : chaque arbre de rue reparcourait
    // toutes les zones de la ville : 30-65 ms par partie)
    const nearTreeZones = treeZones.map((t) => ({ t, zone: t.zone, b: boundsOf(t.zone) }))
      .filter(({ b }) => area.max.x >= b[0] && area.min.x <= b[1] && area.max.z >= b[2] && area.min.z <= b[3]);
    // (the landmark's box first: a ray only under it)
    const clear = streetProps.filter(([kind, x, , z]) => PLACED_TREE.test(kind) || PLACED_PROP.test(kind) || !nearby.some((l) => {
      const b = l.bounds;
      if (x < b.min.x || x > b.max.x || z < b.min.z || z > b.max.z) return false;
      ray.origin.set(x, 1e4, z);
      return l.bvh.raycastFirst(ray, THREE.DoubleSide) !== null;
    })).filter(([kind, x, , z]) => kind === 'trafficlight' || PLACED_TREE.test(kind) || PLACED_PROP.test(kind) || !cleared.some(({ zone, b }) =>
      x >= b[0] && x <= b[1] && z >= b[2] && z <= b[3] && inZone(zone, x, z))).flatMap((item) => {
      if (item[0] !== 'tree' && item[0] !== 'tree_free') return [item];   // (placed trees: kept as they are)
      const edit = nearTreeZones.find(({ zone, b }) =>
        item[1] >= b[0] && item[1] <= b[1] && item[3] >= b[2] && item[3] <= b[3] && inZone(zone, item[1], item[3]))?.t;
      if (!edit) return [item];
      return edit.trees ? [[edit.trees, ...item.slice(1)]] : [];
    });
    propSoups.push(...(await buildStreetProps(plantParent, clear)));
  }
  stat('streetProps', t0);
  await yieldFrame();
  t0 = performance.now();
  if (roofProps) {
    const buildings = meshes.filter((m) => /buildings/.test(m.name));
    buildRoofProps(plantParent, buildings);
    await soon();
    if (!/off=[^&]*clutter/.test(globalThis.location?.search ?? '')) buildFacadeProps(plantParent, buildings);
    await soon();
    if (!/off=[^&]*bands/.test(globalThis.location?.search ?? '')) buildFacadeBands(plantParent, buildings);
    await soon();
    if (!/off=[^&]*relief/.test(globalThis.location?.search ?? '')) await prepareNearbyFacadeDetails(plantParent, buildings);
    if (!/off=[^&]*curbs/.test(globalThis.location?.search ?? '')) await buildCurbDetails(plantParent,
      meshes.filter((m) => /sidewalks/.test(m.name)), meshes.filter((m) => /roads_(?!pedestrian)/.test(m.name)));
  }
  stat('roofProps', t0);

  for (const mesh of meshes) {
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    // A mesh with many materials (facade textures) is a draw call per
    // material: its shadow comes from a one-piece copy instead, seen only by
    // the shadow camera (layer SHADOW_LAYER, see graphics.js)
    if (mesh.geometry.groups.length > 2 && mesh.visible) {
      const geometry = new THREE.BufferGeometry();
      geometry.setIndex(mesh.geometry.index);
      for (const name of ['position', 'normal']) geometry.setAttribute(name, mesh.geometry.attributes[name]);
      geometry.boundingSphere = mesh.geometry.boundingSphere;
      geometry.boundingBox = mesh.geometry.boundingBox;
      const proxy = new THREE.Mesh(geometry, shadowProxyMaterial);
      proxy.matrixAutoUpdate = false;
      proxy.matrix.copy(mesh.matrix);
      proxy.castShadow = true;
      proxy.layers.set(SHADOW_LAYER);
      mesh.parent.add(proxy);
      mesh.castShadow = false;
    }
  }
  await yieldFrame();
  t0 = performance.now();
  const soups = [...await worldSoups(meshes.filter((m) => m.visible)), ...propSoups];
  stat('triangles', t0);
  return soups;
}

// The building meshes of a city part (a tile has several), once retextured
// (looks picked per building), merged into one per material list: a draw
// call per material instead of one per material and per mesh. `meshes` is
// updated.
function mergeBuildings(root, meshes) {
  const sets = new Map();
  for (const m of meshes) {
    if (!/buildings/.test(m.name) || !m.visible || !Array.isArray(m.material)) continue;
    const key = m.material.map((x) => x.uuid).join() + '|' + Object.keys(m.geometry.attributes).sort().join();
    if (!sets.has(key)) sets.set(key, []);
    sets.get(key).push(m);
  }
  root.updateMatrixWorld(true);
  const toRoot = new THREE.Matrix4().copy(root.matrixWorld).invert();
  for (const list of sets.values()) {
    if (list.length < 2) continue;
    const geos = list.map((m) => m.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(toRoot, m.matrixWorld)));
    const merged = new THREE.BufferGeometry();
    for (const [name, attr] of Object.entries(geos[0].attributes)) {
      const array = new attr.array.constructor(geos.reduce((n, g) => n + g.attributes[name].array.length, 0));
      let o = 0;
      for (const g of geos) { array.set(g.attributes[name].array, o); o += g.attributes[name].array.length; }
      merged.setAttribute(name, new THREE.BufferAttribute(array, attr.itemSize, attr.normalized));
    }
    // Triangles regrouped by material, mesh after mesh
    const index = [];
    for (let slot = 0; slot < list[0].material.length; slot++) {
      const start = index.length;
      let base = 0;
      for (const g of geos) {
        const idx = g.index.array;
        for (const grp of g.groups) {
          if (grp.materialIndex !== slot) continue;
          for (let i = grp.start; i < grp.start + grp.count; i++) index.push(idx[i] + base);
        }
        base += g.attributes.position.count;
      }
      if (index.length > start) merged.addGroup(start, index.length - start, slot);
    }
    merged.setIndex(index);
    merged.computeBoundingSphere();
    merged.computeBoundingBox();
    const mesh = new THREE.Mesh(merged, list[0].material);
    mesh.name = list[0].name;
    mesh.castShadow = list[0].castShadow;
    mesh.receiveShadow = list[0].receiveShadow;
    root.add(mesh);
    for (const m of list) {
      m.removeFromParent();
      m.geometry.dispose();
      meshes.splice(meshes.indexOf(m), 1);
    }
    for (const g of geos) g.dispose();
    meshes.push(mesh);
  }
}

// Cuts convex polygons [[x, z], ...] out of a ground mesh, seen from above:
// triangles across a polygon's edge are split, the parts inside dropped.
// (2026-11-10) Same result, much cheaper: world x, z computed once per vertex, the polygons indexed on a 32 m grid,
// untouched triangles copied as they are, with pooled clipping records and a growing typed output.
// Check the 4 ms preparation budget both between triangles and within their cut-polygon lists;
// a single large terrain triangle can cross hundreds of cuts (about 1 s without inner checkpoints).
async function cutHoles(mesh, polys, soon = null) {
  const box = new THREE.Box3().setFromBufferAttribute(mesh.geometry.attributes.position).applyMatrix4(mesh.matrixWorld);
  const near = polys.map((p) => ({ p, b: zoneBounds(p) }))
    .filter(({ b }) => box.max.x >= b[0] && box.min.x <= b[1] && box.max.z >= b[2] && box.min.z <= b[3]);
  if (!near.length) return;
  // Counter-clockwise in (x, z) so that inside = positive side of every edge
  for (const n of near) {
    let area = 0;
    for (let i = 0; i < n.p.length; i++) {
      const [ax, az] = n.p[i]; const [bx, bz] = n.p[(i + 1) % n.p.length];
      area += ax * bz - bx * az;
    }
    if (area < 0) n.p = [...n.p].reverse();
  }
  const G = 32, grid = new Map();
  near.forEach((n, k) => {
    for (let gx = Math.floor(n.b[0] / G); gx <= Math.floor(n.b[1] / G); gx++) {
      for (let gz = Math.floor(n.b[2] / G); gz <= Math.floor(n.b[3] / G); gz++) {
        const key = gx * 100003 + gz;
        let list = grid.get(key);
        if (!list) grid.set(key, list = []);
        list.push(k);
      }
    }
  });
  const stamp = new Int32Array(near.length).fill(-1);
  const geo = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry;
  const names = Object.keys(geo.attributes);
  const sizes = names.map((k) => geo.attributes[k].itemSize);
  const arrays = names.map((k) => geo.attributes[k].array);
  const width = sizes.reduce((a, b) => a + b, 0);
  const pos = geo.attributes.position;
  const w = new THREE.Vector3();
  const wx = new Float64Array(pos.count), wz = new Float64Array(pos.count);   // (double precision, as before)
  for (let i = 0; i < pos.count; i++) {
    if (soon && (i & 4095) === 0) await soon();
    w.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld); wx[i] = w.x; wz[i] = w.z;
  }
  // Clipping records live only until this source triangle is copied into
  // result. Reuse them for the next triangle to avoid thousands of short-lived
  // typed-array buffers and long garbage collections while streaming.
  const vertexPool = [];
  let vertexCursor = 0;
  const vertexRecord = () => {
    if (vertexCursor === vertexPool.length) vertexPool.push({ x: 0, z: 0, data: new Float32Array(width) });
    return vertexPool[vertexCursor++];
  };
  const vert = (i) => {
    const record = vertexRecord(), data = record.data;
    let o = 0;
    for (let a = 0; a < arrays.length; a++) for (let c = 0; c < sizes[a]; c++) data[o++] = arrays[a][i * sizes[a] + c];
    record.x = wx[i]; record.z = wz[i]; return record;
  };
  const lerp = (a, b, t) => {
    const record = vertexRecord(), data = record.data;
    for (let c = 0; c < width; c++) data[c] = a.data[c] + (b.data[c] - a.data[c]) * t;
    record.x = a.x + (b.x - a.x) * t; record.z = a.z + (b.z - a.z) * t; return record;
  };
  // Polygon side of the line a -> b: [outside part, inside part]
  const split = (poly, [ax, az], [bx, bz]) => {
    const side = (v) => (bx - ax) * (v.z - az) - (bz - az) * (v.x - ax);
    const out = [], ins = [];
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length];
      const sp = side(p), sq = side(q);
      (sp > 0 ? ins : out).push(p);
      if ((sp > 0) !== (sq > 0)) {
        const v = lerp(p, q, sp / (sp - sq));
        out.push(v); ins.push(v);
      }
    }
    return [out, ins];
  };
  const subtract = (poly, quad) => {
    const kept = [];
    let rest = poly;
    for (let i = 0; i < quad.length && rest.length >= 3; i++) {
      const [out, ins] = split(rest, quad[i], quad[(i + 1) % quad.length]);
      if (out.length >= 3) kept.push(out);
      rest = ins;
    }
    return rest.length >= 3 ? kept : [poly];
  };
  let result = new Float32Array(Math.max(width * 3, Math.ceil(pos.count * width * 1.15))), used = 0;
  const room = (k) => {
    if (used + k <= result.length) return;
    const bigger = new Float32Array(Math.ceil((used + k) * 1.5)); bigger.set(result.subarray(0, used)); result = bigger;
  };
  const push = (v) => { room(width); result.set(v.data, used); used += width; };
  const copyVertex = (i) => {
    room(width);
    for (let a = 0; a < arrays.length; a++) for (let c = 0; c < sizes[a]; c++) result[used++] = arrays[a][i * sizes[a] + c];
  };
  let changed = false;
  for (let t = 0; t < pos.count; t += 3) {
    vertexCursor = 0;
    // t advances by THREE vertices: a bitmask checkpoint fired only once
    // every 8192 triangles, leaving smaller but expensive meshes unsliced.
    if (soon && t % 192 === 0) await soon();
    const x0 = Math.min(wx[t], wx[t + 1], wx[t + 2]), x1 = Math.max(wx[t], wx[t + 1], wx[t + 2]);
    const z0 = Math.min(wz[t], wz[t + 1], wz[t + 2]), z1 = Math.max(wz[t], wz[t + 1], wz[t + 2]);
    // the polygons whose box meets this triangle's (grid cells, then the boxes), in their original order
    const hits = [];
    for (let gx = Math.floor(x0 / G); gx <= Math.floor(x1 / G); gx++) {
      for (let gz = Math.floor(z0 / G); gz <= Math.floor(z1 / G); gz++) {
        const list = grid.get(gx * 100003 + gz);
        if (list) for (const k of list) {
          if (stamp[k] === t) continue;
          stamp[k] = t;
          const bb = near[k].b;
          if (!(x1 < bb[0] || x0 > bb[1] || z1 < bb[2] || z0 > bb[3])) hits.push(k);
        }
      }
    }
    if (!hits.length) { copyVertex(t); copyVertex(t + 1); copyVertex(t + 2); continue; }
    hits.sort((a, b) => a - b);
    let pieces = [[vert(t), vert(t + 1), vert(t + 2)]];
    for (let h = 0; h < hits.length && pieces.length; h++) {
      if (soon && (h & 3) === 0) await soon();
      const k = hits[h];
      pieces = pieces.flatMap((piece) => subtract(piece, near[k].p));
      changed = true;
    }
    for (const piece of pieces) {
      for (let k = 1; k + 1 < piece.length; k++) { push(piece[0]); push(piece[k]); push(piece[k + 1]); }
    }
  }
  if (!changed) return;
  const n = used / width;
  const out = new THREE.BufferGeometry();
  let o = 0;
  for (let a = 0; a < names.length; a++) {
    const k = names[a];
    const arr = new Float32Array(n * sizes[a]);
    for (let i = 0; i < n; i++) {
      if (soon && (i & 4095) === 0) await soon();
      for (let c = 0; c < sizes[a]; c++) arr[i * sizes[a] + c] = result[i * width + o + c];
    }
    out.setAttribute(k, new THREE.BufferAttribute(arr, sizes[a], geo.attributes[k].normalized));
    o += sizes[a];
  }
  out.computeBoundingBox();
  out.computeBoundingSphere();
  mesh.geometry.dispose();
  mesh.geometry = out;
}

export const SHADOW_LAYER = 1;
const shadowProxyMaterial = new THREE.MeshBasicMaterial();

// Removes the buildings (connected pieces) whose bounding-box center is in
// one of the zones [minX, maxX, minZ, maxZ]. Same rule as tools/place_buildings.py.
// A zone is [minX, maxX, minZ, maxZ], or a polygon [[x, z], ...] (a
// building's rotated footprint), or { zone, except: [zone...] } (buildings
// in the exceptions are kept)
function inZone(zone, x, z) {
  if (!Array.isArray(zone[0])) {
    const [x0, x1, z0, z1] = zone;
    return x >= x0 && x <= x1 && z >= z0 && z <= z1;
  }
  let inside = false;
  for (let i = 0, j = zone.length - 1; i < zone.length; j = i++) {
    const [xi, zi] = zone[i];
    const [xj, zj] = zone[j];
    if ((zi > z) !== (zj > z) && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}

// Inside a zone or within margin m of its edge
function nearZone(zone, x, z, margin) {
  if (inZone(zone, x, z)) return true;
  const ring = Array.isArray(zone[0]) ? zone
    : [[zone[0], zone[2]], [zone[1], zone[2]], [zone[1], zone[3]], [zone[0], zone[3]]];
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, az] = ring[j];
    const ex = ring[i][0] - ax, ez = ring[i][1] - az;
    const t = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez || 1)));
    if (Math.hypot(x - ax - ex * t, z - az - ez * t) < margin) return true;
  }
  return false;
}

// Bounds of a zone: [minX, maxX, minZ, maxZ]
// (cached: the zones are checked for every building of every tile)
const zoneBoundsCache = new WeakMap();
function boundsOf(zone) {
  if (!Array.isArray(zone[0])) return zone;
  if (!zoneBoundsCache.has(zone)) zoneBoundsCache.set(zone, zoneBounds(zone));
  return zoneBoundsCache.get(zone);
}

function zoneBounds(zone) {
  if (!Array.isArray(zone[0])) return zone;
  const xs = zone.map((p) => p[0]);
  const zs = zone.map((p) => p[1]);
  return [Math.min(...xs), Math.max(...xs), Math.min(...zs), Math.max(...zs)];
}

// Removes the buildings whose middle is in a zone. Buildings side by side
// share corners and so make one piece: a piece mostly in the zone (seen at
// 3 x 3 points of its box) goes whole, otherwise only what lies in the zone
// (ZONE_MARGIN), so that a neighbor outside keeps its walls (the Marina
// Center lost them with the building replaced next to it).
const ZONE_MARGIN = 3;

// Share of a box's 3 x 3 sample points (x, z) for which test(x, z) holds
function boxShare(b, test) {
  let n = 0;
  for (const fx of [1 / 6, 1 / 2, 5 / 6]) {
    for (const fz of [1 / 6, 1 / 2, 5 / 6]) {
      if (test(b.min.x + (b.max.x - b.min.x) * fx, b.min.z + (b.max.z - b.min.z) * fz)) n++;
    }
  }
  return n / 9;
}
async function removeBuildingsInZones(mesh, zones) {
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  const pieces = trianglePieces(geo);
  const boxes = new Map();
  const v = new THREE.Vector3();
  for (let t = 0; t < pieces.length; t++) {
    let b = boxes.get(pieces[t]);
    if (!b) boxes.set(pieces[t], (b = new THREE.Box3()));
    for (let k = 0; k < 3; k++) b.expandByPoint(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
  }
  const inBox = (zone, x, z) => {
    const b = boundsOf(zone.zone ?? zone);
    return x >= b[0] && x <= b[1] && z >= b[2] && z <= b[3];
  };
  const inside = (zone, x, z) => inBox(zone, x, z) && (zone.zone
    ? inZone(zone.zone, x, z) && !zone.except.some((e) => inZone(e, x, z))
    : inZone(zone, x, z));
  // Zones { zone, faces: true } take every face whose middle is in them,
  // whatever building it belongs to (slivers of the map welded to a big one)
  const faceZones = zones.filter((zone) => zone.faces);
  zones = zones.filter((zone) => !zone.faces);
  const gone = new Map(); // piece -> the zones that take part of it, or true: all of it
  const soon = yieldSoon();
  for (const [piece, b] of boxes) {
    await soon();
    const cx = (b.min.x + b.max.x) / 2;
    const cz = (b.min.z + b.max.z) / 2;
    const hit = zones.filter((zone) => inside(zone, cx, cz));
    if (!hit.length) continue;
    gone.set(piece, boxShare(b, (x, z) => hit.some((zone) => inside(zone, x, z))) > 0.5 ? true : hit);
  }
  if (!gone.size && !faceZones.length) return;
  const c = new THREE.Vector3();
  keepTriangles(geo, (t) => {
    const hit = gone.get(pieces[t]);
    if (!hit && !faceZones.length) return true;
    if (hit === true) return false;
    c.set(0, 0, 0);
    for (let k = 0; k < 3; k++) c.add(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
    c.divideScalar(3);
    if (faceZones.some((zone) => inZone(zone.zone, c.x, c.z))) return false;
    if (!hit) return true;
    return !hit.some((zone) => nearZone(zone.zone ?? zone, c.x, c.z, ZONE_MARGIN));
  });
}

// Cuts the buildings (connected pieces) whose bounding-box center is in one
// of the zones at that zone's height above the ground: { zone, height }. The walls above go
// (flattened to nothing), the roofs come down.
function lowerBuildingsInZones(mesh, zones) {
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  const pieces = trianglePieces(geo);
  const boxes = new Map();
  const v = new THREE.Vector3();
  for (let t = 0; t < pieces.length; t++) {
    let b = boxes.get(pieces[t]);
    if (!b) boxes.set(pieces[t], (b = new THREE.Box3()));
    for (let k = 0; k < 3; k++) b.expandByPoint(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
  }
  const cap = new Map(); // piece -> height
  for (const [piece, b] of boxes) {
    const cx = (b.min.x + b.max.x) / 2;
    const cz = (b.min.z + b.max.z) / 2;
    const z = zones.find(({ zone }) => inZone(zone, cx, cz));
    if (z && b.max.y > z.height) cap.set(piece, z.height); // the city is flat: ground at 0
  }
  if (!cap.size) return;
  const inverse = mesh.matrixWorld.clone().invert();
  const done = new Uint8Array(pos.count);
  for (let t = 0; t < pieces.length; t++) {
    const top = cap.get(pieces[t]);
    if (top === undefined) continue;
    for (let k = 0; k < 3; k++) {
      const i = idx[t * 3 + k];
      if (done[i]) continue;
      done[i] = 1;
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      if (v.y <= top) continue;
      v.y = top;
      v.applyMatrix4(inverse);
      pos.setXYZ(i, v.x, v.y, v.z);
    }
  }
  pos.needsUpdate = true;
  // Walls squashed flat
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  keepTriangles(geo, (t) => {
    if (!cap.has(pieces[t])) return true;
    a.fromBufferAttribute(pos, idx[t * 3]);
    b.fromBufferAttribute(pos, idx[t * 3 + 1]);
    c.fromBufferAttribute(pos, idx[t * 3 + 2]);
    return b.sub(a).cross(c.sub(a)).lengthSq() > 1e-8;
  });
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
}

// Moves down by the zone's depth each building (connected piece) whose middle is in
// a zone: { zone, depth } (the ground there let down, see sinkZones)
function sinkBuildingsInZones(mesh, zones) {
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  const pieces = trianglePieces(geo);
  const boxes = new Map();
  const v = new THREE.Vector3();
  for (let t = 0; t < pieces.length; t++) {
    let b = boxes.get(pieces[t]);
    if (!b) boxes.set(pieces[t], (b = new THREE.Box3()));
    for (let k = 0; k < 3; k++) b.expandByPoint(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
  }
  const drop = new Map(); // piece -> depth
  for (const [piece, b] of boxes) {
    const z = zones.find(({ zone }) => inZone(zone, (b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2));
    if (z) drop.set(piece, z.depth);
  }
  if (!drop.size) return;
  const inverse = mesh.matrixWorld.clone().invert();
  const done = new Uint8Array(pos.count);
  for (let t = 0; t < pieces.length; t++) {
    const d = drop.get(pieces[t]);
    if (d === undefined) continue;
    for (let k = 0; k < 3; k++) {
      const i = idx[t * 3 + k];
      if (done[i]) continue;
      done[i] = 1;
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      v.y -= d;
      v.applyMatrix4(inverse);
      pos.setXYZ(i, v.x, v.y, v.z);
    }
  }
  pos.needsUpdate = true;
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
}

// A city triangle is replaced when the landmark covers it with something at
// least this high above the ground (not just its underground base).
const COVER_HEIGHT = 1.5;
const COVER_NEAR = 3;     // m around a covered spot (removeCoveredTriangles)
// Scan debris: small disconnected pieces of a landmark floating in the air.
const DEBRIS_SIZE = 30;
const DEBRIS_HEIGHT = 10;

// The ground let down along a line (src/groundWarp.js: the corniche by Anfa Place): the map's
// ground, its buildings and street props, and the landmarks there follow it (main.js sets it)

// Lets a city part down with the warped ground: the ground meshes vertex by vertex, each
// building (connected piece) by the warp at its middle
function warpCityMeshes(meshes, groundWarp, sinkZones = []) {
  const [bx0, bx1, bz0, bz1] = groundWarp.box;
  const v = new THREE.Vector3();
  for (const mesh of meshes) {
    const box = new THREE.Box3().setFromBufferAttribute(mesh.geometry.attributes.position).applyMatrix4(mesh.matrixWorld);
    if (box.max.x < bx0 || box.min.x > bx1 || box.max.z < bz0 || box.min.z > bz1) continue;
    const geo = mesh.geometry;
    const pos = geo.attributes.position;
    const inverse = mesh.matrixWorld.clone().invert();
    let drop = null;
    if (/buildings/.test(mesh.name)) {
      const idx = triangleIndices(geo);
      const pieces = trianglePieces(geo);
      const boxes = new Map();
      for (let t = 0; t < pieces.length; t++) {
        let b = boxes.get(pieces[t]);
        if (!b) boxes.set(pieces[t], (b = new THREE.Box3()));
        for (let k = 0; k < 3; k++) b.expandByPoint(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
      }
      const byPiece = new Map();
      for (const [piece, b] of boxes) {
        const cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2;
        // (the buildings let down with a pit: not the road's dip too)
        byPiece.set(piece, sinkZones.some(({ zone }) => inZone(zone, cx, cz)) ? 0 : groundWarp(cx, cz));
      }
      drop = new Float32Array(pos.count);
      for (let t = 0; t < pieces.length; t++) for (let k = 0; k < 3; k++) drop[idx[t * 3 + k]] = byPiece.get(pieces[t]);
    }
    let moved = false;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      const w = drop ? drop[i] : groundWarp(v.x, v.z);
      if (!w) continue;
      v.y -= w;
      v.applyMatrix4(inverse);
      pos.setXYZ(i, v.x, v.y, v.z);
      moved = true;
    }
    if (!moved) continue;
    pos.needsUpdate = true;
    geo.computeBoundingBox();
    geo.computeBoundingSphere();   // (normals kept: a few % of slope, curbs stay sharp)
  }
}

// A landmark on the warped ground: a model placed in Godot (its file may stand several times)
// goes down whole by the warp under its middle; one built in world coordinates follows it
// vertex by vertex (its own copy of the geometry). def.noWarp: done by its build script.
function warpLandmark(root, def) {
  const groundWarp = getGroundWarp();
  if (!groundWarp || def.noWarp) return;
  const box = new THREE.Box3().setFromObject(root);
  const [bx0, bx1, bz0, bz1] = groundWarp.box;
  if (box.isEmpty() || box.max.x < bx0 || box.min.x > bx1 || box.max.z < bz0 || box.min.z > bz1) return;
  if (def.matrix !== undefined) {
    const w = groundWarp((box.min.x + box.max.x) / 2, (box.min.z + box.max.z) / 2);
    if (w) { root.position.y -= w; root.updateMatrixWorld(true); }
    return;
  }
  const v = new THREE.Vector3();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const geo = o.geometry.clone();
    const pos = geo.attributes.position;
    const inverse = o.matrixWorld.clone().invert();
    let moved = false;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      const w = groundWarp(v.x, v.z);
      if (!w) continue;
      v.y -= w; v.applyMatrix4(inverse); pos.setXYZ(i, v.x, v.y, v.z); moved = true;
    }
    if (!moved) return;
    geo.computeBoundingBox(); geo.computeBoundingSphere();
    o.geometry = geo;
  });
}

// Loads a detailed model (e.g. a monument) and places it by matching one of
// its points to a point in the city:
//   { url, scale, rotationY, anchor: { model: [x, y, z], world: [x, y, z] },
//     replace: /building/i, keepDebris: false, reflections: { materials, intensity } }
// anchor.model is in the model's own units, before scale and rotation;
// anchor.world should be on the ground.
// Placed in the Godot project instead (assets/godot/edits.json, see main.js):
//   { url, matrix: [16 numbers, column-major] | null (as modeled), retexture?: rules }
// and parts hidden there: { hideNodes: [Godot node names] }
// Each file is loaded once: its copies (a model placed several times in
// Godot) share its geometry and textures
const loadedFiles = new Map();
const loadedFileRoots = new Map();
const cloneSources = new WeakMap();
const sourceMaterials = new WeakMap();
// Forgets a file loaded once (its copies' landmarks all freed): loaded
// again from the disk when a copy comes back
export function releaseFile(url, expectedScene = null) {
  // An invalidation can load a newer copy at the same URL while old instances
  // are still active. Disposing the old copy must not evict the newer source.
  if (expectedScene) {
    if (loadedFileRoots.get(url) !== expectedScene) return;
    loadedFiles.delete(url); loadedFileRoots.delete(url);
    return;
  }
  for (const key of new Set([url, url.replace(/\.glb$/, '.collision.glb')])) {
    loadedFiles.delete(key); loadedFileRoots.delete(key);
  }
}

export const getLoadedFileScene = (url) => loadedFileRoots.get(url) ?? null;

export function getLandmarkSources(root) {
  const sources = new Set();
  root.traverse((o) => { const source = cloneSources.get(o); if (source) sources.add(source); });
  return [...sources];
}
// Anisotropic filtering of the landmarks' textures (their walls seen at a
// grazing angle from the street stay sharp), set by graphics.setAA
export const textureQuality = { anisotropy: 16 };
const anisotropic = (gltf) => {
  gltf?.scene.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) {
      for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap']) if (m[k]) m[k].anisotropy = textureQuality.anisotropy;
    }
  });
  return gltf;
};

function loadShared(url, sharedMaterials = null) {
  if (!loadedFiles.has(url)) {
    const loader = new GLTFLoader();
    if (sharedMaterials) loader.register(sharedLodMaterials(sharedMaterials));
    const pending = loader.loadAsync(url).then(anisotropic).then(async (gltf) => {
      if (!sharedMaterials) sourceMaterials.set(gltf.scene, await sourceMaterialTable(gltf));
      if (loadedFiles.get(url) === pending) loadedFileRoots.set(url, gltf.scene);
      // Static landmarks use the scene only. Do not retain the parser, its
      // dependency cache and encoded buffers for the lifetime of the model.
      return { scene: gltf.scene };
    }).catch(() => null);
    loadedFiles.set(url, pending);
  }
  return loadedFiles.get(url).then((gltf) => {
    if (!gltf) return null;
    const root = gltf.scene.clone(true);
    cloneSources.set(root, { url, scene: gltf.scene });
    return root;
  });
}

// def.far: a lighter model; optional farDistance and farHysteresis tune its transition.
async function loadLandmark(def) {
  if (def.far) {
    const near = await loadLandmark({ ...def, far: null });
    const materials = def.farShareMaterials ? sourceMaterials.get(loadedFileRoots.get(def.url)) : null;
    if (def.farShareMaterials && !materials) return near;
    const far = await loadLandmark({ ...def, url: def.far, far: null, visualOnly: !!def.farShareMaterials, sharedMaterials: materials }).catch(() => null);
    if (!far) return near;
    return await createLandmarkLod(near, far, def);
  }
  const root = await loadShared(def.url, def.sharedMaterials);
  if (!root) throw new Error(`${def.url} could not be loaded`);
  if (def.hideNodes) hideNodes(root, def.hideNodes);
  if (def.matrix !== undefined) {
    if (def.matrix) new THREE.Matrix4().fromArray(def.matrix).decompose(root.position, root.quaternion, root.scale);
  } else {
    root.scale.setScalar(def.scale);
    root.rotation.y = def.rotationY ?? 0;
    const offset = new THREE.Vector3(...def.anchor.model)
      .multiplyScalar(def.scale)
      .applyAxisAngle(new THREE.Vector3(0, 1, 0), root.rotation.y);
    root.position.fromArray(def.anchor.world).sub(offset);
  }
  root.updateMatrixWorld(true);
  warpLandmark(root, def);
  const groundY = def.anchor && def.matrix === undefined ? def.anchor.world[1] : new THREE.Box3().setFromObject(root).min.y;
  // Map buildings moved in the Godot project: textured like the tiles
  if (def.retexture) {
    const meshes = [];
    root.traverse((o) => { if (o.isMesh) meshes.push(o); });
    for (const mesh of meshes) retexture(mesh, def.retexture);
  }
  // Glass, metal and weathered walls by the materials' names (landmarkLook.js)
  landmarkLook(root, groundY);
  if (def.shopWindows) shopWindows(root, groundY);
  flagWave(root);                                   // (drapeaux qui flottent : flagWave.js)
  // Scans have floating debris; built models (keepDebris) small floating details

  if (!def.keepDebris) root.traverse((o) => { if (o.isMesh) removeDebris(o, groundY); });
  // (the parts standing where the user placed other models: dropped, see godot_clear.json)
  if (def.clearZones?.length) {
    const v = new THREE.Vector3();
    const clearZones = new PolygonIndex(def.clearZones);
    root.traverse((o) => {
      if (!o.isMesh) return;
      const pos = o.geometry.attributes.position;
      const idx = triangleIndices(o.geometry);
      keepTriangles(o.geometry, (t) => {
        let x = 0, z = 0;
        for (let k = 0; k < 3; k++) { v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(o.matrixWorld); x += v.x; z += v.z; }
        return !clearZones.contains(x / 3, z / 3);
      });
    });
  }
  // Sky reflections on the model's materials (generated models with near
  // white textures wash out at full strength): { materials: /regex/, intensity }
  if (def.reflections) {
    root.traverse((o) => {
      if (o.isMesh && def.reflections.materials.test(o.material.name)) o.material.envMapIntensity = def.reflections.intensity;
    });
  }
  // Heavy scanned models have a light stand-in for colliding next to them
  // (<name>.collision.glb, tools/make_collisions.py): their millions of
  // triangles in the world collider exhaust the memory. Placed with the
  // model, never drawn.
  let colliders = null;
  const stand = def.visualOnly ? null : await loadShared(def.url.replace(/\.glb$/, '.collision.glb'));
  if (stand) {
    // (the parts hidden from the model are not collided with either: the McDonald's baseplate)
    if (def.hideNodes) hideNodes(stand, def.hideNodes);
    stand.visible = false;
    root.add(stand);
    root.updateMatrixWorld(true);
    colliders = [];
    stand.traverse((o) => { if (o.isMesh) colliders.push(o); });
  }
  return { root, replace: def.replace ?? /building/i, groundY, colliders };
}

// Removes the parts hidden in Godot, before colliders are built from the model.
// Godot and GLTFLoader clean up names differently ("Text.001" becomes
// "Text_001" or "Text001"): exact names first, then without "_" and ".".
function hideNodes(root, names) {
  const loose = (n) => n.replace(/[_.\s]/g, '');
  const exact = new Set(names);
  const found = [];
  root.traverse((o) => { if (o !== root && exact.has(o.name)) found.push(o); });
  const left = new Set(names.filter((n) => !found.some((o) => o.name === n)).map(loose));
  if (left.size) root.traverse((o) => { if (o !== root && left.has(loose(o.name))) found.push(o); });
  for (const o of found) o.removeFromParent();
}

// Removes small connected pieces whose lowest point floats well above the ground.
function removeDebris(mesh, groundY) {
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  const pieces = trianglePieces(geo);
  const boxes = new Map();
  const v = new THREE.Vector3();
  for (let t = 0; t < pieces.length; t++) {
    if (!boxes.has(pieces[t])) boxes.set(pieces[t], new THREE.Box3());
    for (let k = 0; k < 3; k++) {
      boxes.get(pieces[t]).expandByPoint(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
    }
  }
  const debris = new Set();
  for (const [piece, box] of boxes) {
    if (box.getSize(v).length() < DEBRIS_SIZE && box.min.y > groundY + DEBRIS_HEIGHT) debris.add(piece);
  }
  if (debris.size) keepTriangles(geo, (t) => !debris.has(pieces[t]));
}

// What a landmark covers, for rays straight down: its triangles facing up
// or slanted only (walls are never hit by those rays; half the memory)
// (index construit dans le fil des collisions, collisionBuilder : 2026-11-06, jusqu'à 150 ms sur le fil principal)
async function footprint(meshes) {
  return (await collisionBuilder.build(mergeSoups((await worldSoups(meshes)).map(upward)))).bvh;
}

function upward(tris) {
  const out = new Float32Array(tris.length);
  let n = 0;
  for (let i = 0; i < tris.length; i += 9) {
    const ux = tris[i + 3] - tris[i], uy = tris[i + 4] - tris[i + 1], uz = tris[i + 5] - tris[i + 2];
    const vx = tris[i + 6] - tris[i], vy = tris[i + 7] - tris[i + 1], vz = tris[i + 8] - tris[i + 2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    if (Math.abs(ny) > 0.1 * Math.hypot(nx, ny, nz)) { out.set(tris.subarray(i, i + 9), n); n += 9; }
  }
  return out.slice(0, n);
}

// Removes what the footprint covers (seen from above) with a surface higher
// than minY: whole pieces (buildings) when mostly covered, by area on the
// ground, and otherwise the single triangles that are covered.
function removeCoveredTriangles(mesh, bvh, minY, bounds = null) {
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  // (most landmarks near a tile cover none of a mesh: the triangles under
  // their box first, the rest skipped; nothing under it, nothing to do)
  const m = COVER_NEAR + 1;
  const under = new Uint8Array(idx.length / 3);
  let any = false;
  if (bounds) {
    const p = new THREE.Vector3();
    for (let t = 0; t < under.length; t++) {
      let x = 0, z = 0;
      for (let k = 0; k < 3; k++) { p.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld); x += p.x; z += p.z; }
      x /= 3; z /= 3;
      if (x > bounds.min.x - m && x < bounds.max.x + m && z > bounds.min.z - m && z < bounds.max.z + m) { under[t] = 1; any = true; }
    }
    if (!any) return;
  } else under.fill(1);
  const pieces = trianglePieces(geo);
  const ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const covered = new Uint8Array(pieces.length);
  const area = new Map();
  const coveredArea = new Map();
  for (let t = 0; t < pieces.length; t++) {
    a.fromBufferAttribute(pos, idx[t * 3]).applyMatrix4(mesh.matrixWorld);
    b.fromBufferAttribute(pos, idx[t * 3 + 1]).applyMatrix4(mesh.matrixWorld);
    c.fromBufferAttribute(pos, idx[t * 3 + 2]).applyMatrix4(mesh.matrixWorld);
    if (under[t]) {
      ray.origin.set((a.x + b.x + c.x) / 3, 1e4, (a.z + b.z + c.z) / 3);
      const hit = bvh.raycastFirst(ray, THREE.DoubleSide);
      covered[t] = hit && hit.point.y > minY ? 1 : 0;
    }
    // Area seen from above (walls count for nothing)
    const ground = Math.abs((b.x - a.x) * (c.z - a.z) - (c.x - a.x) * (b.z - a.z)) / 2;
    const p = pieces[t];
    area.set(p, (area.get(p) ?? 0) + ground);
    coveredArea.set(p, (coveredArea.get(p) ?? 0) + ground * covered[t]);
  }
  const mostlyCovered = (p) => area.get(p) > 0 && coveredArea.get(p) / area.get(p) > 0.5;
  // A mostly covered piece goes whole when its box is too (one building
  // under the landmark); otherwise (buildings side by side make one piece)
  // only what is near the cover (its walls at the edge)
  const boxes = new Map();
  const v = new THREE.Vector3();
  for (let t = 0; t < pieces.length; t++) {
    if (!mostlyCovered(pieces[t])) continue;
    let bx = boxes.get(pieces[t]);
    if (!bx) boxes.set(pieces[t], (bx = new THREE.Box3()));
    for (let k = 0; k < 3; k++) bx.expandByPoint(v.fromBufferAttribute(pos, idx[t * 3 + k]).applyMatrix4(mesh.matrixWorld));
  }
  const whole = new Set();
  for (const [p, bx] of boxes) {
    const share = boxShare(bx, (x, z) => {
      ray.origin.set(x, 1e4, z);
      const hit = bvh.raycastFirst(ray, THREE.DoubleSide);
      return Boolean(hit && hit.point.y > minY);
    });
    if (share > 0.5) whole.add(p);
  }
  const near = (t) => {
    a.fromBufferAttribute(pos, idx[t * 3]).applyMatrix4(mesh.matrixWorld);
    b.fromBufferAttribute(pos, idx[t * 3 + 1]).applyMatrix4(mesh.matrixWorld);
    c.fromBufferAttribute(pos, idx[t * 3 + 2]).applyMatrix4(mesh.matrixWorld);
    const x = (a.x + b.x + c.x) / 3, z = (a.z + b.z + c.z) / 3;
    for (const [dx, dz] of [[COVER_NEAR, 0], [-COVER_NEAR, 0], [0, COVER_NEAR], [0, -COVER_NEAR]]) {
      ray.origin.set(x + dx, 1e4, z + dz);
      const hit = bvh.raycastFirst(ray, THREE.DoubleSide);
      if (hit && hit.point.y > minY) return true;
    }
    return false;
  };
  // Of a piece partly covered, a triangle reaching under the landmark goes
  // too (a big roof triangle whose middle is outside would hang in the air
  // over the walls removed under it): its corners are tested, a little in
  const touched = new Set();
  for (let t = 0; t < pieces.length; t++) if (covered[t]) touched.add(pieces[t]);
  const reaches = (t) => {
    a.fromBufferAttribute(pos, idx[t * 3]).applyMatrix4(mesh.matrixWorld);
    b.fromBufferAttribute(pos, idx[t * 3 + 1]).applyMatrix4(mesh.matrixWorld);
    c.fromBufferAttribute(pos, idx[t * 3 + 2]).applyMatrix4(mesh.matrixWorld);
    const mx = (a.x + b.x + c.x) / 3, mz = (a.z + b.z + c.z) / 3;
    for (const p of [a, b, c]) {
      const d = Math.hypot(p.x - mx, p.z - mz) || 1;
      const k = Math.min(0.3, d) / d;                         // 0.3 m toward the middle
      ray.origin.set(p.x + (mx - p.x) * k, 1e4, p.z + (mz - p.z) * k);
      const hit = bvh.raycastFirst(ray, THREE.DoubleSide);
      if (hit && hit.point.y > minY) return true;
    }
    return false;
  };
  if (!touched.size && !boxes.size) return;
  keepTriangles(geo, (t) => !covered[t] && !whole.has(pieces[t]) && !(under[t] && mostlyCovered(pieces[t]) && near(t))
    && !(under[t] && touched.has(pieces[t]) && reaches(t)));
}

function removeStrayTriangles(mesh) {
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const n = new THREE.Vector3();
  const kept = [];
  for (let t = 0; t < idx.length; t += 3) {
    a.fromBufferAttribute(pos, idx[t]).applyMatrix4(mesh.matrixWorld);
    b.fromBufferAttribute(pos, idx[t + 1]).applyMatrix4(mesh.matrixWorld);
    c.fromBufferAttribute(pos, idx[t + 2]).applyMatrix4(mesh.matrixWorld);
    const longest = Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a));
    n.crossVectors(b.clone().sub(a), c.clone().sub(a));
    const area = n.length() / 2;
    const ny = Math.abs(n.normalize().y);
    const flat = ny > 0.9;
    const slanted = ny > 0.2 && !flat;
    const wall = ny < 0.01 && longest < WALL_SPAN && Math.max(a.y, b.y, c.y) - Math.min(a.y, b.y, c.y) < WALL_HEIGHT;
    if (longest > STRAY_EDGE && !flat && !wall) continue;
    if (longest > SLIVER_EDGE && slanted && area / (longest * longest) < SLIVER_THINNESS) continue;
    kept.push(idx[t], idx[t + 1], idx[t + 2]);
  }
  if (kept.length !== idx.length) geo.setIndex(kept);
}

// World-space positions of every triangle, flattened.
function* worldTriangleSteps(mesh) {
  const pos = mesh.geometry.attributes.position;
  const idx = triangleIndices(mesh.geometry);
  const out = new Float32Array(idx.length * 3);
  const v = new THREE.Vector3();
  for (let i = 0; i < idx.length; i++) {
    if ((i & 4095) === 0) yield;
    v.fromBufferAttribute(pos, idx[i]).applyMatrix4(mesh.matrixWorld);
    out[i * 3] = v.x;
    out[i * 3 + 1] = v.y;
    out[i * 3 + 2] = v.z;
  }
  return out;
}

async function worldSoups(meshes) {
  const soon = yieldSoon(), soups = [];
  for (const mesh of meshes) {
    const steps = worldTriangleSteps(mesh);
    let result;
    do { result = steps.next(); if (!result.done) await soon(); } while (!result.done);
    soups.push(result.value);
  }
  return soups;
}

export function mergeSoups(soups) {
  const total = soups.reduce((n, s) => n + s.length, 0);
  const all = new Float32Array(total);
  let offset = 0;
  for (const s of soups) {
    all.set(s, offset);
    offset += s.length;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(all, 3));
  return geo;
}
