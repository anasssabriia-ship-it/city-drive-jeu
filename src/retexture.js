import * as THREE from 'three';
import { trianglePieces } from './meshUtils.js';
import { facade, waveNormals } from './proceduralTextures.js';
import { wetGround, grime, roofWear, subtleWear } from './surfaceFx.js';

// Replaces the flat colors of a map-style city with tiling textures. Such
// models have no UVs, so they are generated in world space: floors are mapped
// from above, walls along their horizontal direction and the height.
//
// rules: [{ match: /regex/, ...look }] tested against "<mesh name> <material name>".
// { hide: true } hides the mesh (and removes it from collisions).
// A look is either a surface:
//   { texture: 'file.png' | facade: style (proceduralTextures.js facade()),
//     size: [u, v] meters, color?: tint,
//     layer?: n (drawn over lower layers where surfaces nearly coincide),
//     water?: true (animated waves),
//     zones?: [{ polygon: [[x, z], ...], ...surface }] (floor areas inside a
//             polygon get that surface instead) }
//   wall?: surface (vertical faces, e.g. curbs), v0?: m (texture starts at this height)
//   along?: true (floors: the texture's u runs along the nearest street of
//             setStreets(); across it, the texture is fitted to the street's
//             width, one band per ~7 m, its edges (gutters) on the curbs; at
//             crossings, only the middle of the texture, mirrored)
//   worldSpace?: true (floors: one affine world-space UV field across every
//             triangle, street and tile; along is retained for street details)
//   upward?: true (ground meshes: repair reversed horizontal triangles so
//             their visible/collidable face points up; vertical faces stay)
//   textureBand?: [min, max] (mirror this neutral vertical region of the colour
//             map per fragment, excluding photographed curb/lane bands)
//   fromCurb?: true (floors: u along the nearest street, v the distance
//             from its curb in meters, so a band at the texture's bottom
//             lies along the curb: sidewalks)
//   pbr?: { normal: strength, glass?: true, detail?: name, repeat?: [u, v] } the texture's relief and gloss maps
//         (tools/make_pbr_maps.py: <name>_n.jpg, <name>_orm.jpg; glass: <name>_c.jpg,
//         the color with its windows made glass, metallic and smooth in the ORM;
//         detail: assets/textures/pbr/<name>_n.jpg, _orm.jpg instead, repeat times a tile)
//         detail may also be a full assets/... prefix; colorDetail is an optional
//         linear greyscale map at that repeat scale, faded with camera distance.
//   fx?: 'wet' (damp ground with cracks and puddles) | 'grime' (dirty walls), see surfaceFx.js
//   ground?: with fx 'wet', the wear of that ground: 'asphalt' | 'bricks' | 'slabs' | 'plain'
// or a building, with one look picked per building:
//   { roofs: [surface...], shops: [surface...] (walls below groundFloor),
//     uppers: [surface...], towers: [surface...] (buildings above towerHeight),
//     parapet: surface (walls of the roof parapet), groundFloor: m, towerHeight: m }
//   An entry of these lists can be an array of variants: the building picks
//   the entry as if it were one surface, then one of its variants (adding
//   variants does not change which entry each building gets).
// Each building also gets its own tint, dirt and roughness (fxSeed attribute,
// surfaceFx.js), and generated facades start at a different bay and floor.

const loader = new THREE.TextureLoader();

// Street middle lines (the traffic's roads.json: coordinates in dm), in a
// grid of cells, for textures laid along the streets (surface.along)
const STREET_CELL = 40;
let streets = null;
let crossings = null;
export function setStreets(data) {
  streets = new Map();
  crossings = new Map();
  const degree = new Map();
  const widest = new Map();
  for (const [a, b, w] of data.edges) {
    for (const n of [a, b]) {
      degree.set(n, (degree.get(n) ?? 0) + 1);
      widest.set(n, Math.max(widest.get(n) ?? 0, w / 10));
    }
  }
  for (const [n, d] of degree) {
    if (d < 3) continue;
    const [x, z] = data.nodes[n];
    const c = { x: x / 10, z: z / 10, r: widest.get(n) * 0.75 + 2 };
    const key = Math.floor(c.x / STREET_CELL) * 100003 + Math.floor(c.z / STREET_CELL);
    if (!crossings.has(key)) crossings.set(key, []);
    crossings.get(key).push(c);
  }
  for (const [, , w, , , ...flat] of data.edges) {
    const width = Math.max(3, w / 10);
    const bands = Math.max(1, Math.round(width / 7));
    for (let i = 0; i + 3 < flat.length; i += 2) {
      const ax = flat[i] / 10, az = flat[i + 1] / 10, bx = flat[i + 2] / 10, bz = flat[i + 3] / 10;
      let dx = bx - ax, dz = bz - az;
      const len = Math.hypot(dx, dz);
      if (len < 0.01) continue;
      dx /= len; dz /= len;
      // One orientation per line, so that segments in a row share their UVs
      if (dx < 0 || (dx === 0 && dz < 0)) { dx = -dx; dz = -dz; }
      const seg = { ax, az, bx, bz, dx, dz, band: width / bands, odd: bands % 2, half: width / 2 };
      const m = 20; // reach of a street's surface from its middle line
      for (let cx = Math.floor((Math.min(ax, bx) - m) / STREET_CELL); cx <= Math.floor((Math.max(ax, bx) + m) / STREET_CELL); cx++) {
        for (let cz = Math.floor((Math.min(az, bz) - m) / STREET_CELL); cz <= Math.floor((Math.max(az, bz) + m) / STREET_CELL); cz++) {
          const key = cx * 100003 + cz;
          if (!streets.has(key)) streets.set(key, []);
          streets.get(key).push(seg);
        }
      }
    }
  }
}

function atCrossing(x, z) {
  const list = crossings?.get(Math.floor(x / STREET_CELL) * 100003 + Math.floor(z / STREET_CELL));
  return Boolean(list?.some((c) => (x - c.x) ** 2 + (z - c.z) ** 2 < c.r * c.r));
}

// Nearest street segment to (x, z), or null
function nearestStreet(x, z) {
  const list = streets?.get(Math.floor(x / STREET_CELL) * 100003 + Math.floor(z / STREET_CELL));
  if (!list) return null;
  let best = null;
  let bestD = Infinity;
  for (const s of list) {
    const ex = s.bx - s.ax, ez = s.bz - s.az;
    const t = Math.max(0, Math.min(1, ((x - s.ax) * ex + (z - s.az) * ez) / (ex * ex + ez * ez)));
    const d = (x - s.ax - ex * t) ** 2 + (z - s.az - ez * t) ** 2;
    if (d < bestD) { bestD = d; best = s; }
  }
  return best;
}
const textures = new Map();
const materials = new Map();
let waves = null;

// A loaded texture, or the { map, orm, normal } set of a generated facade;
// made once and shared by every material and tile using it.
function texture(surface) {
  const key = surface.texture ? surface.texture + (surface.pbr ? JSON.stringify(surface.pbr) : '') : JSON.stringify([surface.facade, surface.seed ?? 1]);
  if (!textures.has(key)) {
    let set;
    if (surface.texture) {
      const base = surface.texture.replace(/\.jpg$/, '');
      const map = loader.load(surface.pbr?.glass ? base + '_c.jpg' : surface.texture);
      map.colorSpace = THREE.SRGBColorSpace;
      set = { map };
      if (surface.pbr?.detail) {
        // a photographed material's relief and gloss (assets/textures/pbr, CC0) as fine
        // detail: repeated `repeat` times over one tile of the color texture
        const d = surface.pbr.detail.startsWith('assets/')
          ? surface.pbr.detail : 'assets/textures/pbr/' + surface.pbr.detail;
        set.normal = loader.load(d + '_n.jpg');
        set.orm = loader.load(d + '_orm.jpg');
      } else if (surface.pbr) {
        if (surface.pbr.normal !== 0) set.normal = loader.load(base + '_n.jpg');
        set.orm = loader.load(base + '_orm.jpg');
      }
      // Linear greyscale modulation, not a second sRGB colour photograph.
      if (surface.pbr?.colorDetail) set.colorDetail = loader.load(surface.pbr.colorDetail);
    } else {
      set = facade(surface.facade, surface.seed ?? 1); // color sRGB, data maps linear
    }
    for (const t of Object.values(set)) {
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = surface.pbr?.anisotropy ?? 8;
    }
    if (surface.pbr?.repeat) for (const t of [set.normal, set.orm]) t?.repeat.fromArray(surface.pbr.repeat);
    textures.set(key, set);
  }
  return textures.get(key);
}

// One material per surface, shared by all meshes and tiles using it.
function material(surface) {
  if (materials.has(surface)) return materials.get(surface);
  let m;
  if (surface.water) {
    if (!waves) {
      waves = waveNormals();
      waves.wrapS = waves.wrapT = THREE.RepeatWrapping;
    }
    m = new THREE.MeshStandardMaterial({
      color: surface.color ?? '#2c6e78',
      roughness: 0.15,
      metalness: 0.1,
      normalMap: waves,
      normalScale: new THREE.Vector2(0.6, 0.6),
    });
  } else if (!surface.texture && !surface.facade) {
    // Plain color (road markings)
    m = new THREE.MeshStandardMaterial({
      color: surface.color, roughness: surface.roughness ?? 0.8,
      polygonOffset: true, polygonOffsetFactor: -(surface.layer ?? 1), polygonOffsetUnits: -4 * (surface.layer ?? 1),
    });
  } else if (surface.facade) {
    // Generated facade: relief, glossy glass and metal rails from its maps
    const { map, orm, normal } = texture(surface);
    m = new THREE.MeshStandardMaterial({
      map,
      aoMap: orm,
      roughnessMap: orm,
      metalnessMap: orm,
      normalMap: normal,
      normalScale: new THREE.Vector2(0.45, 0.45),   // (full: the render bumpy up close)
      envMapIntensity: 0.45,
      color: new THREE.Color(surface.color ?? '#ffffff').multiplyScalar(surface.brightness ?? 1),
      roughness: 1,
      metalness: 1,
    });
  } else if (surface.pbr) {
    // Photo texture with its relief and gloss maps (glass: windows that mirror the sky)
    const { map, orm, normal } = texture(surface);
    const k = surface.pbr.normal ?? 1;
    m = new THREE.MeshStandardMaterial({
      map,
      roughnessMap: orm,
      metalnessMap: orm,
      normalMap: k ? normal : null,
      normalScale: new THREE.Vector2(k, k),
      envMapIntensity: surface.pbr.glass ? 0.9 : 0.45,
      color: new THREE.Color(surface.color ?? '#ffffff').multiplyScalar(surface.brightness ?? 1),
      roughness: surface.roughness ? surface.roughness / 0.87 : 1,
      metalness: 1,
      polygonOffset: Boolean(surface.layer),
      polygonOffsetFactor: -(surface.layer ?? 0),
      polygonOffsetUnits: -4 * (surface.layer ?? 0),
    });
  } else {
    m = new THREE.MeshStandardMaterial({
      map: texture(surface).map,
      envMapIntensity: 0.45,
      color: new THREE.Color(surface.color ?? '#ffffff').multiplyScalar(surface.brightness ?? 1),
      roughness: surface.roughness ?? 0.9,
      metalness: surface.metalness ?? 0,
      polygonOffset: Boolean(surface.layer),
      polygonOffsetFactor: -(surface.layer ?? 0),
      polygonOffsetUnits: -4 * (surface.layer ?? 0),
    });
  }
  if (surface.fx === 'wet') wetGround(m, surface.ground, Boolean(surface.worldSpace));
  if (surface.fx === 'grime') grime(m, surface.vary);
  if (surface.fx === 'roof') roofWear(m);
  if (surface.wear) subtleWear(m, surface.wear);
  if (surface.pbr?.colorDetail) {
    // Keep large photographed friezes in the original UV field; supply stone
    // grain and thin joints at their own physical scale near the camera.
    const before = m.onBeforeCompile;
    const cacheKey = m.customProgramCacheKey.bind(m);
    m.onBeforeCompile = (shader, renderer) => {
      before.call(m, shader, renderer);
      shader.uniforms.pavingColorDetail = { value: texture(surface).colorDetail };
      shader.uniforms.pavingDetailRepeat = { value: new THREE.Vector2(...(surface.pbr.repeat ?? [1,1])) };
      shader.uniforms.pavingDetailStrength = { value: surface.pbr.colorDetailStrength ?? 0.5 };
      shader.uniforms.pavingDetailFade = { value: new THREE.Vector2(...(surface.pbr.colorDetailFade ?? [12,60])) };
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>
        uniform sampler2D pavingColorDetail;
        uniform vec2 pavingDetailRepeat, pavingDetailFade;
        uniform float pavingDetailStrength;`);
      shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
        #ifdef USE_MAP
          float pavingNear = 1.0 - smoothstep(pavingDetailFade.x, pavingDetailFade.y, length(vViewPosition));
          float pavingFine = texture2D(pavingColorDetail, vMapUv * pavingDetailRepeat).r;
          diffuseColor.rgb *= 1.0 + (pavingFine - 0.5) * pavingDetailStrength * pavingNear;
        #endif`);
    };
    m.customProgramCacheKey = () => cacheKey() + '|paving-colour-detail-v1';
  }
  if (surface.worldSpace && surface.textureBand) {
    // Evaluate the mirrored region per pixel, not per triangle vertex. A
    // mirrored UV baked at the vertices would stretch differently on each
    // tessellation and create seams again at road junctions and tile borders.
    const [lo, hi] = surface.textureBand;
    const before = m.onBeforeCompile;
    const cacheKey = m.customProgramCacheKey.bind(m);
    m.onBeforeCompile = (shader, renderer) => {
      before.call(m, shader, renderer);
      shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `
        #ifdef USE_MAP
          vec2 fxContinuousMapUv = vec2(vMapUv.x,
            mix(${Number(lo).toFixed(6)}, ${Number(hi).toFixed(6)},
              1.0 - abs(mod(vMapUv.y, 2.0) - 1.0)));
          ${THREE.ShaderChunk.map_fragment.replace(/\bvMapUv\b/g, 'fxContinuousMapUv')}
        #endif`);
    };
    m.customProgramCacheKey = () => cacheKey() + `|world-ground-band:${lo}:${hi}`;
  }
  m.userData.shared = true;
  if (surface.facade && surface.facade.family !== 'glass') {
    m.userData.facadeRelief = { family: surface.facade.family, trim: surface.facade.trim };
  }
  if (surface.photoRelief) m.userData.photoRelief = surface.photoRelief;
  materials.set(surface, m);
  return m;
}

// Call every frame: moves the sea's waves.
export function animateWater(time) {
  if (waves) waves.offset.set(time * 0.012, time * 0.007);
}

export function retexture(mesh, rules) {
  const label = `${mesh.name} ${mesh.material?.name ?? ''}`;
  const rule = rules.find((r) => r.match.test(label));
  if (!rule) return;
  if (rule.hide) {
    // Replaced by something else (the sea by the animated ocean)
    mesh.visible = false;
    return;
  }

  const isBuilding = Boolean(rule.shops);
  const geo = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone();
  const pos = geo.attributes.position;
  const triCount = pos.count / 3;
  const world = mesh.matrixWorld;
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const n = new THREE.Vector3();

  // Material slots
  let surfaces;
  let pickFloor;
  let pickWall;
  let seedOf = null;
  let offsetOf = null;
  if (isBuilding) {
    const { roofs, shops, uppers, towers = uppers, parapet } = rule;
    for (const wall of [...shops, ...uppers, ...towers, parapet].flat()) {
      wall.fx ??= 'grime';
      wall.vary ??= true;
    }
    for (const r of roofs.flat()) r.fx ??= 'roof';
    const groundFloor = rule.groundFloor ?? 4.2;
    // Material slots: every surface of the lists, variants included
    surfaces = [];
    const slotIndex = (surface) => (surfaces.includes(surface) ? surfaces.indexOf(surface) : surfaces.push(surface) - 1);
    const slots = (list) => list.map((entry) => [].concat(entry).map(slotIndex));
    const sRoofs = slots(roofs);
    const sShops = slots(shops);
    const sUppers = slots(uppers);
    const sTowers = slots(towers);
    const iParapet = slots([parapet])[0][0];
    // An entry by one hash (as before variants), a variant by another
    const pick = (list, piece, h) => {
      const variants = list[h % list.length];
      return variants[hash(piece * 13 + 29) % variants.length];
    };
    // One look per building (connected piece)
    const pieces = trianglePieces(mesh.geometry);
    const tops = pieceTops(pieces, pos, world);
    pickFloor = (t) => pick(sRoofs, pieces[t], hash(pieces[t]));
    seedOf = (t) => (hash(pieces[t] * 31 + 7) % 4096) / 4096;
    // Generated facades: start at another bay (1/4 tile) and floor
    offsetOf = (t) => [(hash(pieces[t] * 11 + 1) % 4) * 0.25, (hash(pieces[t] * 17 + 5) % 4) * 0.25];
    pickWall = (t, minY, maxY) => {
      const piece = pieces[t];
      const top = tops.get(piece);
      const h = hash(piece * 7 + 3);
      if (minY > top - 1.2 && top > groundFloor + 1) return iParapet;
      if (maxY <= groundFloor + 0.05) return pick(sShops, piece, h);
      if (top > (rule.towerHeight ?? 30)) return pick(sTowers, piece, h);
      return pick(sUppers, piece, h);
    };
  } else {
    const zones = rule.zones ?? [];
    surfaces = [rule, rule.wall ?? rule, ...zones];
    pickFloor = (t, cx, cz) => {
      const z = zones.findIndex((zone) => {
        // Large local paving outlines must not cost a polygon walk on every
        // triangle of the rest of the city. Bounds are [minX,maxX,minZ,maxZ].
        const b = zone.bounds;
        return (!b || (cx >= b[0] && cx <= b[1] && cz >= b[2] && cz <= b[3]))
          && insidePolygon(zone.polygon, cx, cz);
      });
      return z < 0 ? 0 : 2 + z;
    };
    pickWall = () => 1;
  }

  const uv = new Float32Array(pos.count * 2);
  // Streets: each point's signed distance from the street's middle line, the
  // street's two edges and its nominal half width, in m (surfaceFx.js
  // 'street': manholes, grates)
  const across = isBuilding ? null : new Float32Array(pos.count * 4);
  const segOf = across ? new Array(pos.count) : null;
  const seeds = seedOf ? new Float32Array(pos.count) : null;
  const slotOf = new Uint16Array(triCount);
  // UVs come from world positions so tiles have the same size everywhere
  for (let t = 0; t < triCount; t++) {
    a.fromBufferAttribute(pos, t * 3).applyMatrix4(world);
    b.fromBufferAttribute(pos, t * 3 + 1).applyMatrix4(world);
    c.fromBufferAttribute(pos, t * 3 + 2).applyMatrix4(world);
    n.crossVectors(b.clone().sub(a), c.clone().sub(a)).normalize();
    if (rule.upward && n.y < -0.7) {
      // Reorder complete vertex records, including interleaved attributes.
      // Flipping normals alone would leave back-face culling and raycasts wrong.
      for (const attribute of Object.values(geo.attributes)) {
        const interleaved = attribute.isInterleavedBufferAttribute;
        const array = interleaved ? attribute.data.array : attribute.array;
        const stride = interleaved ? attribute.data.stride : attribute.itemSize;
        const offset = interleaved ? attribute.offset : 0;
        const left = (t*3+1)*stride+offset, right = (t*3+2)*stride+offset;
        for (let k=0;k<attribute.itemSize;k++) {
          const value=array[left+k];array[left+k]=array[right+k];array[right+k]=value;
        }
      }
      // The UV and material decisions below must use the repaired order too.
      const x=b.x,y=b.y,z=b.z;b.copy(c);c.set(x,y,z);n.negate();
    }
    const floor = Math.abs(n.y) > 0.7;
    const slot = floor
      ? pickFloor(t, (a.x + b.x + c.x) / 3, (a.z + b.z + c.z) / 3)
      : pickWall(t, Math.min(a.y, b.y, c.y), Math.max(a.y, b.y, c.y));
    slotOf[t] = slot;
    const [su, sv] = surfaces[slot].size ?? [10, 10];
    const v0 = surfaces[slot].v0 ?? 0;
    const [du, dv] = !floor && surfaces[slot].facade && offsetOf ? offsetOf(t) : [0, 0];
    if (seeds) seeds.fill(seedOf(t), t * 3, t * 3 + 3);
    // Horizontal direction along the wall
    const len = Math.hypot(n.x, n.z) || 1;
    const tx = -n.z / len;
    const tz = n.x / len;
    const along = floor && surfaces[slot].along;
    const worldSpace = floor && surfaces[slot].worldSpace;
    const cxz = [(a.x + b.x + c.x) / 3, (a.z + b.z + c.z) / 3];
    const curbStreet = floor && surfaces[slot].fromCurb ? nearestStreet(...cxz) : null;
    const crossing = along && atCrossing(...cxz);
    const street = along && !crossing ? nearestStreet(...cxz) : null;
    for (let k = 0; k < 3; k++) {
      const v = k === 0 ? a : k === 1 ? b : c;
      const i = (t * 3 + k) * 2;
      if (worldSpace) {
        uv[i] = v.x / su;
        uv[i + 1] = v.z / sv;
      } else if (curbStreet) {
        const s = curbStreet;
        uv[i] = (v.x * s.dx + v.z * s.dz) / su;
        // distance to the segment itself, not its line: beyond its ends (on
        // the line's extension) the line's distance stays 0 and the texture streaks
        const ex = s.bx - s.ax, ez = s.bz - s.az;
        const k = Math.max(0, Math.min(1, ((v.x - s.ax) * ex + (v.z - s.az) * ez) / (ex * ex + ez * ez)));
        const across = Math.hypot(v.x - s.ax - ex * k, v.z - s.az - ez * k);
        // not clamped at the curb: sidewalks inside the street's nominal width
        // (wider than the real one in places) keep their pavers instead of
        // one row of the texture stretched into streaks
        uv[i + 1] = (across - s.half) / sv;
      } else if (crossing) {
        // middle of the texture (no gutters), mirrored back and forth
        const w = Math.abs(((v.z / sv) % 2 + 2) % 2 - 1);
        uv[i] = v.x / su;
        uv[i + 1] = 0.3 + 0.4 * w;
      } else if (street) {
        // along the street; across it in bands of the street's width, an
        // edge of the texture on each curb
        uv[i] = (v.x * street.dx + v.z * street.dz) / su;
        const off = (v.z - street.az) * street.dx - (v.x - street.ax) * street.dz;
        uv[i + 1] = off / street.band + (street.odd ? 0.5 : 0);
        across[(t * 3 + k) * 4] = off;
        segOf[t * 3 + k] = street;
      } else if (floor) {
        uv[i] = v.x / su;
        uv[i + 1] = v.z / sv;
      } else {
        uv[i] = (v.x * tx + v.z * tz) / su + du;
        uv[i + 1] = (v.y - v0) / sv + dv;
      }
    }
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  if (seeds) geo.setAttribute('fxSeed', new THREE.BufferAttribute(seeds, 1));
  if (across && surfaces.some((surface) => surface.along)) {
    // The street's real edges here, each side's farthest curb in this mesh
    // (the street data's middle line is off center and its width often wider)
    const lo = new Map(), hi = new Map();
    segOf.forEach((s, i) => {
      if (!s) return;
      lo.set(s, Math.min(lo.get(s) ?? Infinity, across[i * 4]));
      hi.set(s, Math.max(hi.get(s) ?? -Infinity, across[i * 4]));
    });
    segOf.forEach((s, i) => {
      if (!s) return;
      across[i * 4 + 1] = lo.get(s);
      across[i * 4 + 2] = hi.get(s);
      across[i * 4 + 3] = s.half;
    });
    geo.setAttribute('fxStreet', new THREE.BufferAttribute(across, 4));
  }
  geo.computeVertexNormals();

  // Group triangles by material slot
  const index = [];
  geo.clearGroups();
  for (let slot = 0; slot < surfaces.length; slot++) {
    const start = index.length;
    for (let t = 0; t < triCount; t++) {
      if (slotOf[t] === slot) index.push(t * 3, t * 3 + 1, t * 3 + 2);
    }
    if (index.length > start) geo.addGroup(start, index.length - start, slot);
  }
  geo.setIndex(index);

  mesh.geometry.dispose();
  mesh.geometry = geo;
  mesh.material = surfaces.map(material);
}

function pieceTops(pieces, pos, world) {
  const tops = new Map();
  const v = new THREE.Vector3();
  for (let t = 0; t < pieces.length; t++) {
    for (let k = 0; k < 3; k++) {
      const y = v.fromBufferAttribute(pos, t * 3 + k).applyMatrix4(world).y;
      if (!(tops.get(pieces[t]) >= y)) tops.set(pieces[t], y);
    }
  }
  return tops;
}

// Point in polygon (even-odd rule), polygon as [[x, z], ...].
export function insidePolygon(polygon, x, z) {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [xi, zi] = polygon[i];
    const [xj, zj] = polygon[j];
    if ((zi > z) !== (zj > z) && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}

function hash(n) {
  let h = n | 0;
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  return (h ^ (h >>> 16)) >>> 0;
}
