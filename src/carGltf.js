import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { vehicleFinish } from './vehicleFinish.js';
import { smoothBodyNormals } from './bodyNormals.js';
import {soundProfileForUrl} from './engineProfiles.js';

// Loads a car from a glTF/GLB file and returns the same structure as
// buildCarModel().
//
// Wheels are found in one of two ways:
//  - by node names (WheelFL, wheel_RR, bone_wheel_BL_steer...): the model is
//    then also turned so the front faces +z, and calipers/brakes steer
//    without spinning;
//  - otherwise as disconnected round mesh islands. The front is then found
//    from the headlights (materials/nodes named head...) vs the rear lights.
// Skinned parts (wheels bound to a bone in some game models) are baked in
// the pose they're drawn in. Lights modeled twice (off and lit versions):
// the lit ones are hidden, brake ones only show when braking.
// The model is centered, put on the ground, and rescaled if its size isn't
// plausible for a car. Light halos (nodes named *glow*) are drawn additively;
// the ones named brake/reverse only show when braking/reversing.

const CORNER_RE = /(?:wheel|caliper|brake)[\s_-]*([fbr])[\s_-]*([lr])(?![a-z])/i;
const FIXED_RE = /caliper|brake/i;
const GLOW_RE = /glow|flare/i;
const CAR_LENGTH = 4.6;

// length: the car's real length (m), when the file's scale is wrong but plausible
export async function loadCarModel(url, envMap, { length = null, finish = {} } = {}) {
  const gltf = await new GLTFLoader().loadAsync(url);
  const source = gltf.scene;
  source.updateMatrixWorld(true);

  // Bake transforms so every geometry is in model space
  const parts = [];
  source.traverse((m) => {
    if (!m.isMesh) return;
    // The lite GLBs store their alternative LODs as additional scene roots (LOD1_*, LOD2_*, LOD3_*): kept apart
    // from the near model below (lodParts, returned as lods) — merged into it they superimposed the coarse shells
    // over the detailed car.
    let geo = m.isSkinnedMesh ? bakeSkinned(m) : dequantize(m.geometry.clone()).applyMatrix4(m.matrixWorld);
    if (!geo.index) geo.setIndex([...Array(geo.attributes.position.count).keys()]);
    // Scanned models often use unlit materials (lighting baked in the texture):
    // make them lit so they get the sun, shadows and reflections like the rest
    m.material = [].concat(m.material).map((mat) => (mat.isMeshBasicMaterial
      ? new THREE.MeshStandardMaterial({ map: mat.map, color: mat.color, roughness: 0.55, metalness: 0.1, envMapIntensity: 0.7 })
      : mat));
    if (m.material.length === 1) m.material = m.material[0];
    for (const mat of [].concat(m.material)) {
      // Physical refraction (KHR_materials_transmission: the Civic, Fusion and A45 glass) makes three.js draw the
      // whole opaque scene a second time each frame while one such car is visible (etude_blocages_codex.md, P0):
      // plain alpha glass instead, same tint, a little more see-through than before
      if (mat.transmission > 0) {
        mat.opacity = Math.min(mat.opacity ?? 1, 1 - 0.6 * mat.transmission);
        mat.transmission = 0;
        mat.transparent = true;
        mat.depthWrite = false;
      }
      vehicleFinish(mat, finish);
      if (envMap && 'envMap' in mat) mat.envMap = envMap;
    }
    if ([].concat(m.material).every(mat => finish.smooth?.includes(mat.name))) geo = smoothBodyNormals(geo);
    const part = { geo, material: m.material, ...classify(m) };
    // "Lit" duplicates of lights: brake lights shown when braking, others hidden
    const matName = [].concat(m.material).map((x) => x.name ?? '').join(' ');
    if (/lit(?!off)/i.test(matName) && !/split/i.test(matName)) {
      if (/brake/i.test(matName)) Object.assign(part, { glow: true, light: 'brake', keepMaterial: true });
      else return;
    }
    parts.push(part);
  });

  // (2026-11-11) levels of detail made by tools/voiture_legere: nodes LOD1_*, LOD2_*, LOD3_* set apart (not in the
  // car itself), transformed with it; returned as lods[level - 1] = [{ geometry, material }]
  const lodLevel = (p) => { const m = p.nodeName?.match(/(?:^|\s)LOD([1-9])_/); return m ? +m[1] : 0; };
  const lodParts = parts.filter((p) => lodLevel(p));
  const glows = parts.filter((p) => p.glow && !lodLevel(p));
  const solid = parts.filter((p) => !p.glow && !lodLevel(p));

  const named = new Set(solid.filter((p) => p.corner && !p.fixed).map((p) => p.corner));
  const useNames = named.size === 4;
  normalize(solid, [...glows, ...lodParts], useNames, length);

  const root = new THREE.Group();
  const wheels = new THREE.Group();
  let wheelSets = null;
  const lights = { brake: [], reverse: [] };
  for (const p of glows) {
    const mesh = new THREE.Mesh(p.geo, p.keepMaterial ? p.material : glowMaterial(p.material));
    mesh.renderOrder = 1;
    if (p.light) {
      mesh.visible = false;
      lights[p.light].push(mesh);
    }
    root.add(mesh);
  }

  if (useNames) {
    wheelSets = [...named].map((corner) => {
      const pieces = solid.filter((p) => p.corner === corner && !p.fixed);
      const tire = pieces
        .map((p) => ({ p, box: bounds(p.geo) }))
        .reduce((a, b) => (b.box.max.y - b.box.min.y > a.box.max.y - a.box.min.y ? b : a));
      return {
        center: tire.box.getCenter(new THREE.Vector3()),
        radius: (tire.box.max.y - tire.box.min.y) / 2,
        pieces,
        fixed: solid.filter((p) => p.corner === corner && p.fixed),
      };
    });
    for (const p of solid.filter((q) => !q.corner)) root.add(shadowed(new THREE.Mesh(p.geo, p.material)));
  } else {
    const islands = [];
    for (const part of solid) {
      const { body, wheelIslands } = splitWheels(part.geo);
      root.add(shadowed(new THREE.Mesh(body, part.material)));
      for (const island of wheelIslands) islands.push({ ...island, material: part.material });
    }
    wheelSets = groupWheels(islands);
    if (!wheelSets) {
      // Wheels not found: keep them in the body, they just won't animate
      for (const p of islands) root.add(shadowed(new THREE.Mesh(p.geo, p.material)));
    }
  }

  const frontPivots = [];
  const spinners = [];
  for (const w of wheelSets ?? []) {
    const pivot = new THREE.Group();
    pivot.position.copy(w.center);
    const spin = new THREE.Group();
    for (const p of w.pieces) spin.add(offsetMesh(p, w.center));
    pivot.add(spin);
    const front = w.center.z > 0;
    // Calipers follow the steering but don't spin
    for (const p of w.fixed ?? []) (front ? pivot : root).add(front ? offsetMesh(p, w.center) : shadowed(new THREE.Mesh(p.geo, p.material)));
    wheels.add(pivot);
    spinners.push(spin);
    if (front) frontPivots.push(pivot);
  }

  // One mesh per material in the body and in each wheel (a model of a
  // hundred parts is otherwise a hundred draw calls, twice with the shadows)
  mergeByMaterial(root);
  for (const spin of spinners) mergeByMaterial(spin);
  for (const pivot of frontPivots) mergeByMaterial(pivot);

  const size = new THREE.Box3();
  for (const p of solid) size.union(bounds(p.geo));
  size.getSize(size.max);
  const front = wheelSets?.find((w) => w.center.z > 0);
  const rear = wheelSets?.find((w) => w.center.z < 0);

  const lods = [];
  for (const p of lodParts) (lods[lodLevel(p) - 1] ??= []).push({ geometry: p.geo, material: p.material });
  return {
    lods: lods.length ? lods : null,
    body: root,
    soundProfile:soundProfileForUrl(url),
    wheels,
    frontPivots,
    spinners,
    tailMaterial: null,
    lights,
    wheelRadius: wheelSets ? wheelSets[0].radius : 0.35,
    wheelBase: front && rear ? front.center.z - rear.center.z : 2.7,
    halfWidth: Math.min(size.max.x / 2, 1.2),
    halfLength: size.max.z / 2,
  };
}

function glowMaterial(source) {
  const src = Array.isArray(source) ? source[0] : source;
  return new THREE.MeshBasicMaterial({
    map: src.map,
    color: src.color,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
}

function classify(mesh) {
  let corner = null;
  let fixed = false;
  let glow = false;
  let light = null;
  for (let o = mesh; o; o = o.parent) {
    const name = o.name ?? '';
    if (GLOW_RE.test(name)) glow = true;
    if (!light && /brake/i.test(name)) light = 'brake';
    if (!light && /reverse/i.test(name)) light = 'reverse';
    if (FIXED_RE.test(name)) fixed = true;
    const m = !corner && name.match(CORNER_RE);
    if (m) corner = (m[1].toUpperCase() === 'F' ? 'F' : 'R') + m[2].toUpperCase();
  }
  const names = [];
  for (let o = mesh; o; o = o.parent) names.push(o.name ?? '');
  const nodeName = names.join(' ');
  if (glow) return { glow, light, corner: null, fixed: false, nodeName };
  return { corner, fixed: corner ? fixed : false, nodeName };
}

function bounds(geo) {
  geo.computeBoundingBox();
  return geo.boundingBox.clone();
}

// Turns (when wheel names tell where the front is), rescales, centers and
// grounds all parts. Only solid parts are measured.
function normalize(parts, extra, useNames, realLength = null) {
  const m = new THREE.Matrix4();
  if (!useNames) {
    // Front from the headlights: turn the long axis so they are toward +z
    const center = (re) => {
      const v = new THREE.Vector3();
      let n = 0;
      for (const p of [...parts, ...extra]) {
        const name = `${p.nodeName} ${[].concat(p.material).map((x) => x.name ?? '').join(' ')}`;
        if (re.test(name)) { v.add(bounds(p.geo).getCenter(new THREE.Vector3())); n++; }
      }
      return n ? v.divideScalar(n) : null;
    };
    const front = center(/head/i);
    const rear = center(/brake|tail|rear/i);
    if (front && rear) {
      const dir = front.sub(rear);
      m.makeRotationY(-Math.atan2(dir.x, dir.z));
      for (const p of [...parts, ...extra]) p.geo.applyMatrix4(m);
    }
  }
  if (useNames) {
    const avg = (letter) => {
      const v = new THREE.Vector3();
      const list = parts.filter((p) => p.corner?.[0] === letter && !p.fixed);
      for (const p of list) v.add(bounds(p.geo).getCenter(new THREE.Vector3()));
      return v.divideScalar(list.length);
    };
    const dir = avg('F').sub(avg('R'));
    m.makeRotationY(-Math.atan2(dir.x, dir.z));
    for (const p of [...parts, ...extra]) p.geo.applyMatrix4(m);
  }

  const box = new THREE.Box3();
  for (const p of parts) box.union(bounds(p.geo));
  const length = box.max.z - box.min.z;
  const scale = realLength ? realLength / length : length > 2.5 && length < 8 ? 1 : CAR_LENGTH / length;
  const center = box.getCenter(new THREE.Vector3());
  m.makeScale(scale, scale, scale).multiply(new THREE.Matrix4().makeTranslation(-center.x, -box.min.y, -center.z));
  for (const p of [...parts, ...extra]) p.geo.applyMatrix4(m);
}

// Geometry of a skinned mesh in the pose it's drawn in, in world space
// Quantized attributes (KHR_mesh_quantization: normalized 16-bit integers, as in the Mercedes reduced by Codex,
// tools/mercedes_3mb) turned back into floats: transforming them in place would clamp every position to [-1, 1]
function dequantize(geo) {
  for (const [name, attr] of Object.entries(geo.attributes)) {
    if (attr.array instanceof Float32Array && !attr.normalized && !attr.isInterleavedBufferAttribute) continue;
    const out = new Float32Array(attr.count * attr.itemSize);
    const get = ['getX', 'getY', 'getZ', 'getW'];
    for (let i = 0; i < attr.count; i++) for (let k = 0; k < attr.itemSize; k++) out[i * attr.itemSize + k] = attr[get[k]](i);
    geo.setAttribute(name, new THREE.BufferAttribute(out, attr.itemSize));
  }
  return geo;
}

function bakeSkinned(mesh) {
  mesh.skeleton.update();
  const geo = dequantize(mesh.geometry.clone());
  const pos = geo.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    mesh.applyBoneTransform(i, v);
    v.applyMatrix4(mesh.matrixWorld);
    pos.setXYZ(i, v.x, v.y, v.z);
  }
  geo.deleteAttribute('skinIndex');
  geo.deleteAttribute('skinWeight');
  geo.computeVertexNormals();
  return geo;
}

// Merges the plain meshes directly in `group` that share a material and an
// offset (indexed, so dents still bend them smoothly, see Car.dent). Lights
// (drawn after, shown on demand) are left alone.
function mergeByMaterial(group) {
  const sets = new Map();
  for (const m of group.children) {
    if (!m.isMesh || Array.isArray(m.material) || m.renderOrder !== 0 || !m.visible || !m.geometry.index) continue;
    const key = m.material.uuid + ' ' + m.position.toArray().join(',');
    if (!sets.has(key)) sets.set(key, []);
    sets.get(key).push(m);
  }
  for (const list of sets.values()) {
    if (list.length < 2) continue;
    const geos = list.map((m) => {
      const g = m.geometry.clone();
      for (const name of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(name)) g.deleteAttribute(name);
      for (const name of Object.keys(g.morphAttributes)) delete g.morphAttributes[name];
      if (!g.attributes.normal) g.computeVertexNormals();
      if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
      for (const name of ['position', 'normal', 'uv']) {
        const a = g.attributes[name];
        if (a.isInterleavedBufferAttribute || a.normalized || !(a.array instanceof Float32Array)) {
          const f = new Float32Array(a.count * a.itemSize);
          const get = [a.getX, a.getY, a.getZ, a.getW].slice(0, a.itemSize).map((fn) => fn.bind(a));
          for (let i = 0; i < a.count; i++) get.forEach((fn, c) => { f[i * a.itemSize + c] = fn(i); });
          g.setAttribute(name, new THREE.BufferAttribute(f, a.itemSize));
        }
      }
      g.clearGroups();
      return g;
    });
    const merged = mergeGeometries(geos);
    if (!merged) continue;
    const mesh = shadowed(new THREE.Mesh(merged, list[0].material));
    mesh.position.copy(list[0].position);
    for (const m of list) group.remove(m);
    group.add(mesh);
  }
}

function offsetMesh(part, center) {
  const mesh = shadowed(new THREE.Mesh(part.geo, part.material));
  mesh.position.copy(center).negate();
  return mesh;
}

function shadowed(mesh) {
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

// Splits a geometry into connected islands and pulls out the round ones that
// look like wheel parts (tire, rim, hub...).
function splitWheels(geo) {
  const pos = geo.attributes.position;
  const index = geo.index.array;
  const triCount = index.length / 3;

  // Weld vertices by position so UV seams don't break islands apart
  const weld = new Int32Array(pos.count);
  const keys = new Map();
  for (let i = 0; i < pos.count; i++) {
    const k = `${pos.getX(i).toFixed(4)},${pos.getY(i).toFixed(4)},${pos.getZ(i).toFixed(4)}`;
    if (!keys.has(k)) keys.set(k, keys.size);
    weld[i] = keys.get(k);
  }

  const parent = new Int32Array(keys.size).map((_, i) => i);
  const find = (a) => {
    while (parent[a] !== a) a = parent[a] = parent[parent[a]];
    return a;
  };
  for (let t = 0; t < triCount; t++) {
    const a = find(weld[index[t * 3]]);
    parent[find(weld[index[t * 3 + 1]])] = a;
    parent[find(weld[index[t * 3 + 2]])] = a;
  }

  const islands = new Map();
  for (let t = 0; t < triCount; t++) {
    const r = find(weld[index[t * 3]]);
    if (!islands.has(r)) islands.set(r, { tris: [], box: new THREE.Box3() });
    const isl = islands.get(r);
    isl.tris.push(t);
    for (let k = 0; k < 3; k++) {
      const v = index[t * 3 + k];
      isl.box.expandByPoint(new THREE.Vector3(pos.getX(v), pos.getY(v), pos.getZ(v)));
    }
  }

  const bodyIdx = [];
  const wheelIslands = [];
  for (const isl of islands.values()) {
    const s = isl.box.getSize(new THREE.Vector3());
    const c = isl.box.getCenter(new THREE.Vector3());
    const round = s.y > 0.3 && s.y < 1.3 && Math.abs(s.y - s.z) < 0.05 * s.y && s.x < 0.7 && Math.abs(c.x) > 0.4;
    const idx = isl.tris.flatMap((t) => [index[t * 3], index[t * 3 + 1], index[t * 3 + 2]]);
    if (round) {
      const g = new THREE.BufferGeometry();
      for (const name in geo.attributes) g.setAttribute(name, geo.attributes[name]);
      g.setIndex(idx);
      wheelIslands.push({ geo: g, center: c, radius: s.y / 2 });
    } else {
      bodyIdx.push(...idx);
    }
  }

  const body = new THREE.BufferGeometry();
  for (const name in geo.attributes) body.setAttribute(name, geo.attributes[name]);
  body.setIndex(bodyIdx);
  return { body, wheelIslands };
}

// Groups wheel pieces into the 4 corners. Returns null unless all 4 are found.
function groupWheels(pieces) {
  const corners = new Map();
  for (const p of pieces) {
    const key = `${Math.sign(p.center.x)},${Math.sign(p.center.z)}`;
    if (!corners.has(key)) corners.set(key, []);
    corners.get(key).push(p);
  }
  if (corners.size !== 4) return null;

  return [...corners.values()].map((list) => {
    // The tire is the biggest piece: use it for the center and radius
    const tire = list.reduce((a, b) => (b.radius > a.radius ? b : a));
    return { center: tire.center.clone(), radius: tire.radius, pieces: list };
  });
}
