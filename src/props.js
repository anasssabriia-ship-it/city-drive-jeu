import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { cachedPlant } from './vegetation.js';
import { finishStreetMaterial } from './streetPropMaterials.js';
import { cornicheTreeKind, CORNICHE_PALM_URL, CORNICHE_PALM_HEIGHT } from './cornicheVegetation.js';
import { triangleIndices, addChunkedInstances } from './meshUtils.js';

// Cases de regroupement du mobilier et des arbres (un dessin par case, type et matériau). 2026-11-06 :
// 200 -> 400 m : le jeu est limité par le processeur (nombre de dessins), pas par les triangles
export const PROP_CELL = 400;
import { curbDetailMatricesAsync } from './curbDetails.js';

// Street furniture and rooftop equipment, modeled in code and drawn as
// instanced meshes. Street props come from the city processing
// (tools/city_processing.py) as [kind, x, y, z, yaw]; each model faces +z
// (toward the road) with its base at the origin.

const TEX = 'assets/textures/v2/';
const loader = new THREE.TextureLoader();
const tex = (file) => {
  const t = loader.load(TEX + file);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
};

const std = (opts) => new THREE.MeshStandardMaterial({ roughness: 0.6, ...opts });
const M = {
  pole: std({ color: '#3b3f44', metalness: 0.6, roughness: 0.45 }),
  steel: std({ color: '#9aa0a6', metalness: 0.7, roughness: 0.35 }),
  lamp: std({ color: '#fff6dc', emissive: '#ffe9b0', emissiveIntensity: 1.2 }),
  housing: std({ color: '#1d1f22', roughness: 0.5 }),
  glass: std({ color: '#a9cbd8', transparent: true, opacity: 0.35, roughness: 0.05 }),
  shelterRoof: std({ color: '#2c5f86', metalness: 0.3 }),
  wood: std({ color: '#8a5a34', roughness: 0.8 }),
  bin: std({ color: '#2f6b3d', roughness: 0.55 }),
  soil: std({ color: '#3d2f22', roughness: 1 }),
  curbStone: std({ color: '#8d8a84', roughness: 0.9 }),
  ac: std({ map: tex('ac.jpg'), roughness: 0.7 }),
  acSide: std({ color: '#d9d6cf', roughness: 0.7 }),
  tank: std({ color: '#c9ccd0', metalness: 0.5, roughness: 0.4 }),
  acRusty: std({ map: tex('ac.jpg'), color: '#b9a690', roughness: 0.8 }),
  cable: std({ color: '#151515', roughness: 0.7 }),
  slab: std({ color: '#cfcac0', roughness: 0.9 }),
  coping: std({ color: '#e4e0d8', roughness: 0.85 }),
  barrier: std({ color: '#7d8287', metalness: 0.6, roughness: 0.5 }),
  sign: {},
};
for (const [name, profile] of [['wood','wood'],['pole','coat'],['steel','metal'],['bin','coat'],['barrier','coat']]) {
  finishStreetMaterial(M[name], profile);
}
for (const s of ['stop', 'speed', 'noparking', 'pedestrian', 'direction', 'bus']) {
  M.sign[s] = std({ map: tex(`sign_${s}.jpg`), roughness: 0.5 });
}

// Casabus stop totem (Casablanca's bus network): 4.4 m tall, dark grey base
// with the name written upward, white panel with the lines and timetable,
// orange cap with the CA mark. Front and back faces drawn here (0.55 x 4.4 m).
function casabusFace() {
  const c = document.createElement('canvas');
  c.width = 128;
  c.height = 1024;
  const g = c.getContext('2d');
  const CAP = 128;  // 0.55 m
  const BASE = 440; // 1.9 m
  g.fillStyle = '#f4f2ee';
  g.fillRect(0, 0, 128, 1024);
  // Cap
  g.fillStyle = '#f2a516';
  g.fillRect(0, 0, 128, CAP);
  g.fillStyle = '#ffffff';
  g.font = 'bold 58px sans-serif';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText('CA', 64, CAP / 2 + 4);
  // Panel: two recessed rails, line numbers, timetable, notices
  g.fillStyle = '#c9c7c2';
  g.fillRect(30, CAP + 40, 5, 330);
  g.fillRect(93, CAP + 40, 5, 330);
  g.fillStyle = '#8f9396';
  for (let k = 0; k < 18; k++) g.fillRect(42, CAP + 60 + k * 16, 44, 3);
  g.fillStyle = '#4a4f55';
  g.fillRect(14, CAP + 400, 100, 60);
  g.fillStyle = '#f2c230';
  g.fillRect(14, CAP + 470, 46, 30);
  g.fillStyle = '#2d6db5';
  g.fillRect(66, CAP + 470, 48, 30);
  // Base, with "casabus" written upward twice
  g.fillStyle = '#2f3337';
  g.fillRect(0, 1024 - BASE, 128, BASE);
  g.save();
  g.translate(64, 1024 - BASE / 2);
  g.rotate(-Math.PI / 2);
  g.fillStyle = '#ffffff';
  g.font = 'bold 44px sans-serif';
  g.fillText('casabus', 0, -20);
  g.font = '18px sans-serif';
  g.fillText('toujours plus proche', 0, 22);
  g.restore();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}
M.casabusFace = std({ map: casabusFace(), roughness: 0.45 });
M.casabusBase = std({ color: '#2f3337', roughness: 0.5, metalness: 0.2 });
M.casabusPanel = std({ color: '#f4f2ee', roughness: 0.45 });
M.casabusCap = std({ color: '#f2a516', roughness: 0.45 });

// Traffic lights: two groups (crossing directions) alternate.
const LIGHTS = {};
for (const g of ['A', 'B']) {
  LIGHTS[g] = {
    red: std({ color: '#3a0505', emissive: '#ff2020', emissiveIntensity: 0 }),
    amber: std({ color: '#3a2a05', emissive: '#ffb020', emissiveIntensity: 0 }),
    green: std({ color: '#053a10', emissive: '#20ff60', emissiveIntensity: 0 }),
  };
}

// Street lamps glow brighter as the night falls (night: 0 day .. 1 night)
export function setStreetLights(night) {
  M.lamp.emissiveIntensity = 1.2 + 8 * night;
}

// Call every frame.
export function updateTrafficLights(time) {
  for (const g of ['A', 'B']) {
    const state = trafficLightState(g, time);
    for (const c of ['red', 'amber', 'green']) LIGHTS[g][c].emissiveIntensity = c === state ? 2.5 : 0;
  }
}

// State of a light group: 'A' lights face north/south, 'B' east/west
// (see buildStreetProps). Used by the traffic.
export function trafficLightState(group, time) {
  const cycle = 24;
  const t = (time + (group === 'A' ? 0 : cycle / 2)) % cycle;
  return t < 10 ? 'green' : t < 12 ? 'amber' : 'red';
}

// --- Geometry helpers ---------------------------------------------------------
function box(w, h, d, x = 0, y = 0, z = 0) {
  return new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z);
}
function cyl(r, h, x = 0, y = 0, z = 0, seg = 10, rTop = r) {
  return new THREE.CylinderGeometry(rTop, r, h, seg).translate(x, y + h / 2, z);
}
function disc(r, seg, x, y, z, rotZ = 0) {
  // Sign plate facing +z
  return new THREE.CircleGeometry(r, seg).rotateZ(rotZ).translate(x, y, z);
}
function merge(...geos) {
  return mergeGeometries(geos.map((g) => g.toNonIndexed()));
}

// Eight-point cross section: small bevels catch the existing lighting while
// retaining the band's dimensions, material and number of instances.
function beveledBand(height, depth, centerY = 0) {
  const bevel = Math.min(.018, height / 5), y = height / 2, z = depth / 2;
  const shape = new THREE.Shape();
  [[-z+bevel,-y],[z-bevel,-y],[z,-y+bevel],[z,y-bevel],
    [z-bevel,y],[-z+bevel,y],[-z,y-bevel],[-z,-y+bevel]].forEach(([a,b],i)=>i?shape.lineTo(a,b):shape.moveTo(a,b));
  shape.closePath();
  return new THREE.ExtrudeGeometry(shape,{depth:1,bevelEnabled:false,steps:1})
    .rotateY(Math.PI/2).translate(-.5,centerY,0);
}

// kind -> { parts: [{ geometry, material }], collider: [w, h, d] | null }
const MODELS = {
  streetlight: {
    parts: [
      { geometry: merge(cyl(0.09, 8, 0, 0, 0, 10, 0.06), box(0.08, 0.08, 1.9, 0, 7.85, 0.95)), material: M.pole },
      { geometry: box(0.35, 0.12, 0.6, 0, 7.75, 1.85), material: M.lamp },
    ],
    collider: [0.3, 3, 0.3],
  },
  trafficlight: {
    parts: [
      // Pole, and an arm reaching over the road with a second head
      { geometry: merge(cyl(0.1, 6), box(0.1, 0.1, 4.2, 0, 5.8, 2.1)), material: M.pole },
      { geometry: merge(box(0.34, 1.0, 0.26, 0, 2.3, 0.18), box(0.34, 1.0, 0.26, 0, 4.8, 4.0)), material: M.housing },
    ],
    // lenses added per group (see lights())
    collider: [0.35, 3, 0.35],
  },
  busstop: {
    parts: [
      { geometry: merge(cyl(0.05, 2.5, -1.7, 0, -0.6), cyl(0.05, 2.5, 1.7, 0, -0.6), cyl(0.05, 2.5, -1.7, 0, 0.6), cyl(0.05, 2.5, 1.7, 0, 0.6)), material: M.steel },
      { geometry: box(3.8, 0.12, 1.7, 0, 2.5, 0), material: M.shelterRoof },
      { geometry: merge(box(3.4, 1.9, 0.03, 0, 0.4, -0.65), box(0.03, 1.9, 1.1, -1.7, 0.4, -0.05)), material: M.glass },
      { geometry: box(2.4, 0.06, 0.4, 0, 0.45, -0.4), material: M.wood },
      { geometry: merge(cyl(0.04, 2.6, 2.3, 0, 0.5)), material: M.pole },
      { geometry: box(0.5, 0.5, 0.02, 2.3, 2.15, 0.53), material: M.sign.bus },
    ],
    collider: [3.8, 2.5, 1.6],
  },
  casabus: {
    parts: [
      { geometry: merge(box(0.55, 1.9, 0.3), box(0.7, 0.08, 0.42)), material: M.casabusBase },
      { geometry: box(0.55, 1.95, 0.3, 0, 1.9), material: M.casabusPanel },
      { geometry: box(0.56, 0.55, 0.31, 0, 3.85), material: M.casabusCap },
      // Both faces (front toward the road, back toward the sidewalk)
      { geometry: merge(new THREE.PlaneGeometry(0.55, 4.4).translate(0, 2.2, 0.157),
        new THREE.PlaneGeometry(0.55, 4.4).rotateY(Math.PI).translate(0, 2.2, -0.157)), material: M.casabusFace },
    ],
    collider: [0.6, 3, 0.4],
  },
  bench: {
    parts: [
      { geometry: merge(box(1.7, 0.05, 0.45, 0, 0.45, 0), box(1.7, 0.4, 0.05, 0, 0.55, -0.22)), material: M.wood },
      { geometry: merge(box(0.06, 0.45, 0.4, -0.75, 0, 0), box(0.06, 0.45, 0.4, 0.75, 0, 0)), material: M.pole },
    ],
    collider: [1.7, 0.9, 0.5],
  },
  // Grey metal crowd barrier (2.2 m) along the curb, by the crossings
  barrier: {
    parts: [{
      geometry: merge(
        box(2.2, 0.045, 0.045, 0, 1.0), box(2.2, 0.045, 0.045, 0, 0.12),
        box(0.05, 1.05, 0.05, -1.08), box(0.05, 1.05, 0.05, 1.08),
        box(0.06, 0.04, 0.55, -1.08), box(0.06, 0.04, 0.55, 1.08),
        ...Array.from({ length: 11 }, (_, i) => box(0.022, 0.86, 0.022, -0.9 + i * 0.18, 0.15)),
      ),
      material: M.barrier,
    }],
    collider: [2.2, 1.05, 0.3],
  },
  bin: {
    parts: [
      { geometry: cyl(0.26, 0.9, 0, 0, 0, 12), material: M.bin },
      { geometry: cyl(0.28, 0.06, 0, 0.9, 0, 12), material: M.pole },
    ],
    collider: [0.55, 1, 0.55],
  },
  tree_pit: {
    parts: [
      { geometry: box(1.3, 0.06, 1.3), material: M.curbStone },
      { geometry: box(1.1, 0.07, 1.1), material: M.soil },
    ],
    collider: [0.4, 2.5, 0.4],
  },
};
function sign(material, plate) {
  return {
    parts: [
      { geometry: cyl(0.04, 2.7, 0, 0, -0.05), material: M.pole },
      { geometry: plate, material },
    ],
    collider: [0.15, 2.5, 0.15],
  };
}
MODELS.sign_stop = sign(M.sign.stop, disc(0.38, 8, 0, 2.3, 0, Math.PI / 8));
MODELS.sign_speed = sign(M.sign.speed, disc(0.35, 32, 0, 2.35, 0));
MODELS.sign_noparking = sign(M.sign.noparking, disc(0.35, 32, 0, 2.35, 0));
MODELS.sign_pedestrian = sign(M.sign.pedestrian, disc(0.45, 3, 0, 2.3, 0, Math.PI / 2));
MODELS.sign_direction = sign(M.sign.direction, new THREE.PlaneGeometry(1.4, 0.7).translate(0, 2.4, 0));

// Geometries of the per-tile instanced props, made once and shared by all
// tiles (tiles.js does not dispose instanced geometries when unloading)
const shared = new Map();
const once = (key, make) => {
  if (!shared.has(key)) shared.set(key, make());
  return shared.get(key);
};

// Traffic light lenses for a light group, on both heads (pole head centered
// at y = 2.8, z = 0.18; arm head at y = 5.3, z = 4.0)
function lenses(group) {
  return once('lenses' + group, () => makeLenses(group));
}

function makeLenses(group) {
  const L = LIGHTS[group];
  const lens = (dy) => merge(
    new THREE.CircleGeometry(0.1, 14).translate(0, 2.8 + dy, 0.315),
    new THREE.CircleGeometry(0.1, 14).translate(0, 5.3 + dy, 4.135),
  );
  return [
    { geometry: lens(0.3), material: L.red },
    { geometry: lens(0), material: L.amber },
    { geometry: lens(-0.3), material: L.green },
  ];
}

// --- Placement ----------------------------------------------------------------

const TREE_KINDS = [
  // Leafy street tree and royal palm (tools/prepare_plants.py, their own textures)
  { url: 'assets/plants/urban_tree.glb', height: 9, weight: 3 },
  { url: 'assets/plants/palm_tree_tall.glb', height: 11, weight: 2 },
  { url: 'assets/plants/palm_tree_tall.glb', height: 5.5, weight: 1 },
  { url: 'assets/plants/palm_tree_tall.glb', height: 17, weight: 0 },   // the corniche's tall palms
  // The villa quarter: the user's ficus (tools/prepare_villa_tree.py) and the
  // tall Washingtonia « LA » palm of the user's Ain Diab villa (tools/prepare_aindiab.py)
  { url: 'assets/plants/ficus_villa.glb', height: 9.5, weight: 0 },
  { url: 'assets/plants/ficus_villa.glb', height: 7, weight: 0 },
  { url: 'assets/plants/palm_la.glb', height: 19, weight: 0 },
  { url: 'assets/plants/palm_la.glb', height: 25, weight: 0 },
  // the date palm of the corniche to the Aksal mall, its scaly trunk (tools/prepare_plantcatalog.py)
  { url: 'assets/plants/date_palm.glb', height: 11, weight: 0 },
  // the flowering shrubs over the same corniche's sea-side hedge (an Ixora, its buds in bloom)
  { url: 'assets/plants/ixora.glb', height: 1.4, weight: 0 },
  // the same corniche's green walls, 2 m pieces of hedge made of that Ixora's leaves (tools/build_hedge_ixora.py),
  // as modelled (no height), turned along the hedge (yaw: the placed prop's own, not a random turn)
  { url: 'assets/plants/haie_basse.glb', weight: 0, yaw: true },
  { url: 'assets/plants/haie_haute.glb', weight: 0, yaw: true },
  // the coastal villa kit (2026-11-07, the user's sheet, tools/villa_cotiere/plants.py): Canary palms in 4 sizes
  // and the Norfolk pine, as modelled
  { url: 'assets/plants/palmier_canaries_jeune.glb', weight: 0 },
  { url: 'assets/plants/palmier_canaries_petit.glb', weight: 0 },
  { url: 'assets/plants/palmier_canaries_moyen.glb', weight: 0 },
  { url: 'assets/plants/palmier_canaries_grand.glb', weight: 0 },
  { url: 'assets/plants/pin_norfolk.glb', weight: 0 },
  { url: CORNICHE_PALM_URL, height: CORNICHE_PALM_HEIGHT, weight: 0 },
  { url: CORNICHE_PALM_URL, height: 25, weight: 0 },
];
// Street trees turned into a given kind (see treeZones in city.js)
const TREE_KIND = { ficus: 'tree_0', palm: 'tree_1', palm_small: 'tree_2', palm_tall: 'tree_3',
  ficus_villa: 'tree_4', ficus_villa_small: 'tree_5', palm_la: 'tree_6', palm_la_tall: 'tree_7', palm_date: 'tree_8', bush_ixora: 'tree_9', hedge_low: 'tree_10', hedge_high: 'tree_11',
  palm_canary_jeune: 'tree_12', palm_canary_petit: 'tree_13', palm_canary_moyen: 'tree_14', palm_canary_grand: 'tree_15', pine_norfolk: 'tree_16' };
// 'ficus_free', 'palm_free', 'palm_small_free', 'palm_tall_free' (and the villa
// quarter's 'ficus_villa_free'...): the same, placed by hand
export const PLACED_TREE = /^(ficus|palm|palm_small|palm_tall|ficus_villa|ficus_villa_small|palm_la|palm_la_tall|palm_date|bush_ixora|hedge_low|hedge_high|palm_canary_(?:jeune|petit|moyen|grand)|pine_norfolk)_free$/;
// Street furniture placed by hand on a landmark's grounds (extraProps), e.g.
// 'streetlight_free': kept there, as the placed trees (see city.js)
export const PLACED_PROP = /^(streetlight|bench|bin)_free$/;

// Builds the street props of a tile under parent. Returns world triangles
// for collisions.
// Small street furniture knocked over by cars (smashables.js): not in the
// collision mesh; every item is registered here
const SMASHABLE = /^(bin|bench|sign_|barrier)/;
export const smashables = [];

export async function buildStreetProps(parent, list) {
  const byKind = new Map();
  const add = (kind, item) => {
    if (!byKind.has(kind)) byKind.set(kind, []);
    byKind.get(kind).push(item);
  };
  const addTree = (kind, item, pit = false) => {
    kind = cornicheTreeKind(kind, item.x, item.z);
    if (!kind) return;
    if (pit) add('tree_pit', item);
    add(kind, item);
  };
  const random = mulberry32(list.length + 3);
  for (const [kind, x, y, z, yaw] of list) {
    const item = { x, y, z, yaw };
    if (kind === 'trafficlight') {
      // Lights facing roughly north/south vs east/west alternate
      add(Math.abs(Math.cos(yaw)) > 0.707 ? 'trafficlight_A' : 'trafficlight_B', item);
      add('trafficlight', item);
      // Barriers along the curb beside it (the arm reaches over the road: +z)
      if (random() < 0.6) {
        const side = random() < 0.5 ? -1 : 1;
        for (let k = 0; k < 1 + Math.floor(random() * 2); k++) {
          const along = side * (2.0 + k * 2.3);
          add('barrier', { x: x + along * Math.cos(yaw) - 0.3 * Math.sin(yaw), y, z: z - along * Math.sin(yaw) - 0.3 * Math.cos(yaw), yaw });
        }
      }
    } else if (kind === 'tree') {
      addTree(random() * 5 < 3 ? 'tree_0' : 'tree_1', item, true);
    } else if (kind === 'tree_free') {
      // Real tree off the sidewalks (lawns, squares): no tree pit
      addTree(random() * 5 < 3 ? 'tree_0' : 'tree_1', item);
    } else if (TREE_KIND[kind]) {
      addTree(TREE_KIND[kind], item, true);
    } else if (PLACED_PROP.test(kind)) {
      add(kind.slice(0, -5), item);
    } else if (PLACED_TREE.test(kind)) {
      // Tree placed by hand in a yard or a garden (extraProps): no tree pit
      addTree(TREE_KIND[kind.slice(0, -5)], item);
    } else {
      add(kind, item);
    }
  }

  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0);
  const one = new THREE.Vector3(1, 1, 1);
  const soups = [];
  addFallenLeaves(parent, byKind.get('tree_0') ?? [], random);
  let last = performance.now();
  for (const [kind, items] of byKind) {
    // (a frame drawn now and then: tiles load as one plays)
    if (performance.now() - last > 8) { await new Promise((r) => setTimeout(r, 0)); last = performance.now(); }
    let parts;
    let collider = null;
    let scale = 1;
    if (kind.startsWith('trafficlight_')) parts = lenses(kind.slice(-1));
    else if (/^tree_\d+$/.test(kind)) {
      const plant = await cachedPlant(TREE_KINDS[+kind.slice(5)]);
      parts = plant.parts;
      scale = plant.scale;
    } else {
      ({ parts, collider } = MODELS[kind]);
    }
    const matrices = items.map((it) => {
      q.setFromAxisAngle(up, /^tree_\d+$/.test(kind) && !TREE_KINDS[+kind.slice(5)].yaw ? it.x * 7.1 + it.z : it.yaw);
      return new THREE.Matrix4().compose(new THREE.Vector3(it.x, it.y, it.z), q, one.clone().multiplyScalar(scale));
    });
    // (export vers Unreal, tools/unreal/export_ville.mjs : positions et pièces de chaque sorte)
    globalThis.__exportStreetProps?.(kind, matrices, parts);
    const smash = SMASHABLE.test(kind);
    const entries = smash ? items.map((it, i) => ({ kind, x: it.x, y: it.y, z: it.z, matrix: matrices[i], parts: [], root: parent, size: collider })) : null;
    for (const part of parts) {
      const placed = addChunkedInstances(parent, part.geometry, part.material,
        matrices.map((mat) => (part.matrix ? mat.clone().multiply(part.matrix) : mat)), PROP_CELL, { receiveShadow: true, lod: part.lod });
      if (smash) placed.forEach((p, i) => entries[i].parts.push({ ...p, geometry: part.geometry, material: part.material }));
    }
    if (smash) {
      smashables.push(...entries);
      continue; // no collision mesh: handled by smashables.js
    }
    if (collider) {
      const [w, h, d] = collider;
      const geo = box(w, h, d).toNonIndexed();
      for (const mat of matrices) soups.push(geo.clone().applyMatrix4(mat).attributes.position.array);
    }
  }
  return soups;
}

// Fallen leaves around the leafy street trees (tree_0): a few flat cards on
// the ground in the tree's shade, four leaf shapes (assets/textures/leaves.png,
// drawn by tools: our own), one instanced mesh per shape. Cheap: two
// triangles a leaf, drawn in a handful of calls per tile.
const LEAVES_PER_TREE = 14;
const LEAF_SIZE = 0.16;   // m
function addFallenLeaves(parent, trees, random) {
  if (!trees.length) return;
  const byShape = [[], [], [], []];
  const q = new THREE.Quaternion();
  const tilt = new THREE.Quaternion();
  const flat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
  const up = new THREE.Vector3(0, 1, 0);
  for (const t of trees) {
    for (let k = 0; k < LEAVES_PER_TREE; k++) {
      // more near the trunk, a few drifted farther
      const r = 0.3 + 1.5 * Math.sqrt(random());
      const a = random() * Math.PI * 2;
      const s = LEAF_SIZE * (0.75 + 0.5 * random());
      q.setFromAxisAngle(up, random() * Math.PI * 2).multiply(flat);
      tilt.setFromAxisAngle(new THREE.Vector3(random() - 0.5, 0, random() - 0.5).normalize(), 0.15 * random());
      byShape[Math.floor(random() * 4)].push(new THREE.Matrix4().compose(
        new THREE.Vector3(t.x + Math.cos(a) * r, t.y + 0.012 + 0.004 * random(), t.z + Math.sin(a) * r),
        tilt.clone().multiply(q), new THREE.Vector3(s, s, s)));
    }
  }
  const material = once('leafMaterial', () => {
    const map = loader.load('assets/textures/leaves.png');
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = 4;
    return new THREE.MeshStandardMaterial({ map, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.85,
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  });
  byShape.forEach((list, i) => {
    if (!list.length) return;
    const geometry = once('leaf' + i, () => {
      const g = new THREE.PlaneGeometry(1, 1);
      const uv = g.attributes.uv;
      const u0 = (i % 2) * 0.5, v0 = i < 2 ? 0.5 : 0;     // the atlas: row 0 at the top
      for (let k = 0; k < uv.count; k++) uv.setXY(k, u0 + uv.getX(k) * 0.5, v0 + uv.getY(k) * 0.5);
      return g;
    });
    addChunkedInstances(parent, geometry, material, list, 500, { receiveShadow: true });   // (large cells: few draw calls)
  });
}

// Rooftop equipment (AC units, water tanks) on the flat roofs of buildings.
// Facade clutter on the map buildings: air conditioners on the upper floors
// (a bit rusty) and a bundle of black cables along the street walls, above
// the shops. Instanced.
export function buildFacadeProps(parent, meshes, { density = 1 / 70, max = 1500, cableHeight = 4.6 } = {}) {
  const random = mulberry32(meshes.length * 17 + 5);
  const units = [];
  const cables = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  for (const mesh of meshes) {
    const pos = mesh.geometry.attributes.position;
    const idx = triangleIndices(mesh.geometry);
    for (let t = 0; t < idx.length && units.length < max; t += 3) {
      a.fromBufferAttribute(pos, idx[t]).applyMatrix4(mesh.matrixWorld);
      b.fromBufferAttribute(pos, idx[t + 1]).applyMatrix4(mesh.matrixWorld);
      c.fromBufferAttribute(pos, idx[t + 2]).applyMatrix4(mesh.matrixWorld);
      n.crossVectors(b.clone().sub(a), c.clone().sub(a));
      const area = n.length() / 2;
      if (area < 4 || Math.abs(n.normalize().y) > 0.15) continue;
      const lo = Math.min(a.y, b.y, c.y);
      const hi = Math.max(a.y, b.y, c.y);
      const yaw = Math.atan2(n.x, n.z);
      // Cables along the bottom edge of walls standing on the street
      const low = [a, b, c].filter((p) => p.y < lo + 0.05);
      if (low.length === 2 && lo < 0.6 && hi > cableHeight + 1 && random() < 0.6) {
        const [p, q] = low;
        const len = p.distanceTo(q);
        if (len > 4) {
          const mid = p.clone().add(q).multiplyScalar(0.5).addScaledVector(n, 0.08);
          mid.y = cableHeight + random() * 0.4;
          cables.push(new THREE.Matrix4().compose(mid, new THREE.Quaternion().setFromAxisAngle(up, yaw), new THREE.Vector3(len, 1, 1)));
        }
      }
      // Air conditioners on the floors above the shops
      if (hi < 8) continue;
      let count = area * density;
      while (count > 0 && units.length < max) {
        if (random() < count) {
          let u = random(), v = random();
          if (u + v > 1) { u = 1 - u; v = 1 - v; }
          const p = a.clone().addScaledVector(b.clone().sub(a), u).addScaledVector(c.clone().sub(a), v);
          if (p.y > 5.5 && p.y < hi - 1.5) {
            p.addScaledVector(n, 0.32);
            units.push(new THREE.Matrix4().compose(p, new THREE.Quaternion().setFromAxisAngle(up, yaw), new THREE.Vector3(1, 1, 1)));
          }
        }
        count -= 1;
      }
    }
  }
  // An air conditioner: 0.85 x 0.6 x 0.6 m box; a cable bundle: 1 m long, scaled
  if (units.length) addChunkedInstances(parent, once('facadeAc', () => merge(box(0.85, 0.6, 0.6))), M.acRusty, units);
  if (cables.length) addChunkedInstances(parent, once('cables', () => merge(box(1, 0.05, 0.05), box(1, 0.04, 0.04, 0, -0.09, 0.03))), M.cable, cables);
}

// Relief of the map's box buildings (step 4 of the look, 2026-10-24): a
// concrete slab over the shops (the walls are cut at the ground floor's
// height, groundFloor), standing out 0.6 m and shading the shop fronts, and
// a coping along the roof edge. Instanced boxes scaled to each wall's length.
export function buildFacadeBands(parent, meshes, { groundFloor = 4.2 } = {}) {
  const slabs = [];
  const copings = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  for (const mesh of meshes) {
    const pos = mesh.geometry.attributes.position;
    const idx = triangleIndices(mesh.geometry);
    for (let t = 0; t < idx.length; t += 3) {
      a.fromBufferAttribute(pos, idx[t]).applyMatrix4(mesh.matrixWorld);
      b.fromBufferAttribute(pos, idx[t + 1]).applyMatrix4(mesh.matrixWorld);
      c.fromBufferAttribute(pos, idx[t + 2]).applyMatrix4(mesh.matrixWorld);
      n.crossVectors(b.clone().sub(a), c.clone().sub(a)).normalize();
      if (Math.abs(n.y) > 0.15) continue;
      const lo = Math.min(a.y, b.y, c.y);
      const hi = Math.max(a.y, b.y, c.y);
      // The triangle's top edge (two corners at its top)
      const top = [a, b, c].filter((p) => p.y > hi - 0.05);
      if (top.length !== 2) continue;
      const [p, q] = top;
      const len = Math.hypot(p.x - q.x, p.z - q.z);
      if (len < 1.5) continue;
      const yaw = Math.atan2(n.x, n.z);
      const mid = p.clone().add(q).multiplyScalar(0.5);
      const rot = new THREE.Quaternion().setFromAxisAngle(up, yaw);
      if (Math.abs(hi - groundFloor) < 0.05 && lo < 0.6) {
        slabs.push(new THREE.Matrix4().compose(mid.addScaledVector(n, 0.3), rot, new THREE.Vector3(len + 0.6, 1, 1)));
      } else if (hi > groundFloor + 1) {
        copings.push(new THREE.Matrix4().compose(mid.addScaledVector(n, 0.12), rot, new THREE.Vector3(len + 0.24, 1, 1)));
      }
    }
  }
  // A slab: 1 m long, 0.6 m out, 0.25 m thick, its top at the cut; a
  // coping: 0.24 m out, 0.3 m high, its top 5 cm over the roof edge
  if (slabs.length) addChunkedInstances(parent, once('slab', () => beveledBand(.25,.6)), M.slab, slabs, 300, { receiveShadow: true });
  if (copings.length) addChunkedInstances(parent, once('coping', () => beveledBand(.3,.24,.05)), M.coping, copings, 300, { receiveShadow: true });
}

// Along the curbs (the sidewalks' 15 cm walls, their foot on the street):
// a cast-iron gutter grate every ~25 m and the dust and sand the gutter
// gathers, a soft band fading away from the curb. Drawn from canvas
// textures, instanced.
export async function buildCurbDetails(parent, meshes, roadMeshes = []) {
  const random = mulberry32(meshes.length * 13 + 11);
  const { dust, grates, stats } = await curbDetailMatricesAsync(meshes, roadMeshes, random);
  parent.userData.curbDetails = { ...stats, dust: dust.length, grates: grates.length };
  // (flat on the street: x along the curb, z away from it)
  if (dust.length) addChunkedInstances(parent, once('gutterDust', () => new THREE.PlaneGeometry(1, 0.6).rotateX(-Math.PI / 2)), curbMaterials().dust, dust, 300, { castShadow: false, receiveShadow: true });
  if (grates.length) addChunkedInstances(parent, once('grate', () => merge(
    box(.9,.018,.035,0,0,-.1925),box(.9,.018,.035,0,0,.1925),
    box(.035,.018,.35,-.4325),box(.035,.018,.35,.4325),
    ...Array.from({length:9},(_,i)=>box(.032,.012,.35,-.35+i*.0875)),
  )), curbMaterials().grate, grates, 300, { castShadow: false, receiveShadow: true });
}

let curbMats = null;
function curbMaterials() {
  if (curbMats) return curbMats;
  // Grate: an iron frame, bars across the flow, dark gaps between them
  const g = document.createElement('canvas');
  g.width = 128; g.height = 64;
  const x = g.getContext('2d');
  x.fillStyle = '#2f2c29'; x.fillRect(0, 0, 128, 64);
  x.fillStyle = '#0b0a09';
  for (let i = 0; i < 9; i++) x.fillRect(10 + i * 12, 9, 6, 46);
  x.strokeStyle = '#47423c'; x.lineWidth = 3; x.strokeRect(2, 2, 124, 60);
  const grateMap = new THREE.CanvasTexture(g);
  grateMap.colorSpace = THREE.SRGBColorSpace;
  grateMap.anisotropy = 8;
  // Dust: thick against the curb (v = 1 at the curb side, z < 0), fading out
  const d = document.createElement('canvas');
  d.width = 4; d.height = 64;
  const y = d.getContext('2d');
  const grad = y.createLinearGradient(0, 0, 0, 64);
  // (an alphaMap reads the green channel: grey levels, not the canvas' alpha)
  grad.addColorStop(0, 'rgb(115,115,115)');
  grad.addColorStop(0.35, 'rgb(50,50,50)');
  grad.addColorStop(1, 'rgb(0,0,0)');
  y.fillStyle = grad; y.fillRect(0, 0, 4, 64);
  const dustMap = new THREE.CanvasTexture(d);
  const decal = { polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -16 };
  curbMats = {
    grate: std({ map: grateMap, roughness: 0.6, metalness: 0.1, ...decal }),
    dust: std({ color: '#6e675c', alphaMap: dustMap, transparent: true, depthWrite: false, roughness: 1, ...decal }),
  };
  return curbMats;
}

export function buildRoofProps(parent, meshes, { density = 1 / 140, max = 800, minHeight = 6 } = {}) {
  const random = mulberry32(meshes.length * 31 + 7);
  const spots = [];
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const n = new THREE.Vector3();
  for (const mesh of meshes) {
    const pos = mesh.geometry.attributes.position;
    const idx = triangleIndices(mesh.geometry);
    for (let t = 0; t < idx.length && spots.length < max; t += 3) {
      a.fromBufferAttribute(pos, idx[t]).applyMatrix4(mesh.matrixWorld);
      b.fromBufferAttribute(pos, idx[t + 1]).applyMatrix4(mesh.matrixWorld);
      c.fromBufferAttribute(pos, idx[t + 2]).applyMatrix4(mesh.matrixWorld);
      if (a.y < minHeight) continue;
      n.crossVectors(b.clone().sub(a), c.clone().sub(a));
      const area = n.length() / 2;
      if (n.normalize().y < 0.95 || area < 3) continue;
      // Away from the parapet: shrink the triangle toward its center
      const center = a.clone().add(b).add(c).divideScalar(3);
      let count = area * density;
      while (count > 0 && spots.length < max) {
        if (random() < count) {
          let u = random();
          let v = random();
          if (u + v > 1) { u = 1 - u; v = 1 - v; }
          const p = a.clone().addScaledVector(b.clone().sub(a), u).addScaledVector(c.clone().sub(a), v).lerp(center, 0.35);
          spots.push(p);
        }
        count -= 1;
      }
    }
  }
  if (!spots.length) return;
  const ac = once('roofAc', () => merge(box(1.2, 0.9, 0.7)));
  const tank = once('tank', () => merge(cyl(0.75, 1.5, 0, 0.5, 0, 14), cyl(0.06, 0.5, -0.5, 0, 0), cyl(0.06, 0.5, 0.5, 0, 0)));
  const kinds = [[ac, [M.ac]], [tank, [M.tank]]];
  const lists = [[], []];
  for (const p of spots) lists[random() < 0.7 ? 0 : 1].push(p);
  const q = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0);
  kinds.forEach(([geo, [mat]], k) => {
    if (!lists[k].length) return;
    addChunkedInstances(parent, geo, mat, lists[k].map((p) => {
      q.setFromAxisAngle(up, Math.floor(random() * 4) * (Math.PI / 2));
      return new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1));
    }));
  });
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
