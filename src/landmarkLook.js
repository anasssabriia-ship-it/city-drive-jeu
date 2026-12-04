import * as THREE from 'three';
import { naturalMaterial } from './naturalMaterials.js';
import { landmarkWall, interiorGlass } from './surfaceFx.js';

// The materials of the models placed by hand (landmarks, Godot additions),
// sorted by their names (the build scripts name them: ic_glass, vh_stucco,
// cab_corten...), made less "clean CG" (the user, 2026-10-23: like GTA):
//   glass  : smooth, mirrors the sky; windows show a room behind them (interiorGlass);
//   metal  : keep the authored finish (paint is not exposed metal);
//   walls  : grime at their foot, rain streaks, a fine plaster / concrete
//            relief laid in world space (landmarkWall, surfaceFx.js);
// Plants, ground and scanned models (their photos have it all: pbr_material,
// rebuilt, murals) are left as they are. Once per loaded file (its copies
// share the materials).
const GLASS = /glass|_win_|window|vitre|_panes?$/i;
// (glass that is not a window: no room behind it)
const NO_ROOM = /hank_glass|rail|lamp|lantern|canopy|roof/i;
const METAL = /steel|iron|metal|bronze|corten|railing|_rail(cap)?$|_gate$|_pole$|chrome|alu/i;
const WALL = /wall|stucco|plaster|concrete|clad|stone|white|trim|pillar|fascia|plinth|soffit|kerb|stair|step|pale|frieze|capital|brick|ochre|portal|recess|parapet|duct|render|facade|_sem_|_post$/i;
const SKIP = /leaf|leaves|hedge|ivy|bamboo|shrub|lawn|turf|grass|petiole|croton|plant|banana|culm|trunk|soil|earth|sand|water|sail|floor|pave|walk|track|mural|sign|logo|letters|banner|flag|lamp|light/i;

// Shop interiors (tools/build_shop_interiors.py: the user's storefront pack, 4 x 2 one-point views)
let shops = null;
function shopsMap() {
  if (!shops) {
    shops = new THREE.TextureLoader().load('assets/interiors/shops_atlas.jpg');
    shops.colorSpace = THREE.SRGBColorSpace;
    shops.anisotropy = 4;
  }
  return shops;
}
// A model whose windows are found by its metalness map (one material for all of it, e.g. the McDonald's
// from Cities Skylines II): shop interiors seen through them (2026-11-02, the user's storefront pack)
const doneShops = new WeakSet();
export function shopWindows(root, groundY = 0) {
  if (OFF) return;
  root.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) {
      if (doneShops.has(m) || !m.isMeshStandardMaterial || !m.metalnessMap) continue;
      doneShops.add(m);
      m.envMapIntensity = 1.0;
      m.userData.fxGroundY = { value: groundY };
      // (one row of shops taller than the shop front (no second row seen at its top), 4.5 m wide, 5 m deep, lit brighter: shops by day)
      interiorGlass(m, shopsMap(), { mask: 'metal', room: [4.5, 5.6, 5.0], light: 1.8 });
    }
  });
}

let detail = null;
let rooms = null;
function roomsMap() {
  if (!rooms) {
    rooms = new THREE.TextureLoader().load('assets/textures/interiors/rooms.jpg');
    rooms.colorSpace = THREE.SRGBColorSpace;
    rooms.anisotropy = 4;
  }
  return rooms;
}
function detailMap() {
  if (!detail) {
    detail = new THREE.TextureLoader().load('assets/textures/pbr/concrete034_n.jpg');
    detail.wrapS = detail.wrapT = THREE.RepeatWrapping;
    detail.anisotropy = 4;
  }
  return detail;
}

// (?off=lm in the page address: left as modeled, to compare)
const OFF = new URLSearchParams(globalThis.location?.search ?? '').get('off')?.split(',').includes('lm');
const done = new WeakSet();
export function landmarkLook(root, groundY = 0) {
  if (OFF) return;
  root.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) {
      if (done.has(m) || !m.isMeshStandardMaterial) continue;
      done.add(m);
      const name = m.name ?? '';
      if (/leaf|leaves|foliage|bark|trunk/i.test(name)) {naturalMaterial(m);continue;}
      if (SKIP.test(name)) continue;
      if (GLASS.test(name) && !NO_ROOM.test(name)) {
        // windows: a room behind (interiorGlass), the sky mirrored at grazing angles
        m.roughness = Math.min(m.roughness, 0.05);
        if (!m.metalnessMap) m.metalness = 0;
        m.envMapIntensity = 1.0;
        m.userData.fxGroundY = { value: groundY };
        interiorGlass(m, roomsMap());
      } else if (GLASS.test(name)) {
        m.roughness = Math.min(m.roughness, 0.06);
        if (!m.metalnessMap) m.metalness = 0;
        m.envMapIntensity = 1.0;
      } else if (METAL.test(name)) {
        // Preserve paint, bare metal and authored masks. Classifying by name
        // alone used to turn even rough painted steel into shiny metal.
        m.envMapIntensity = 0.8;
      } else if (WALL.test(name)) {
        m.roughness = Math.max(m.roughness, 0.8);
        m.metalness = 0;
        m.userData.fxGroundY = { value: groundY };
        landmarkWall(m, detailMap(), { strength: 0.7, dirt: 2.0 });
      }
    }
  });
}
