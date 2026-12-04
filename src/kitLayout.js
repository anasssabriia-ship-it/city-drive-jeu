import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WorldCollider } from './collision.js';
import { mergeSoups } from './city.js';

// Pieces cut out of a generated model (a kit, meshes and textures as in the
// model) placed many times: the école Mohamed Ibn Abdellah, its buildings and
// planted fence (tools/prepare_lycee_ibn_abdellah_kit.py,
// tools/build_lycee_ibn_abdellah.py). Each piece has three levels of detail
// (the model's mesh near, lighter ones farther), each kind and level one
// instanced mesh refilled by distance. Collisions: each piece's box.

const NEAR = 45;               // m from a piece's edge: the model's own meshes
const MID = 160;               // lighter meshes up to this, lightest beyond
const VISIBLE = 900;
const REFILL = 0.25;           // s between two refills

export class KitLayout {
  constructor(scene) {
    this.scene = scene;
    this.kinds = new Map(); // kind -> { levels: [InstancedMesh lod0..2], list }
    this.timer = 0;
  }

  async load(url, kitUrl, { reflections = 0.3 } = {}) {
    const [data, kit] = await Promise.all([
      fetch(url).then((r) => r.json()),
      new GLTFLoader().loadAsync(kitUrl),
    ]);
    kit.scene.updateMatrixWorld(true);
    const parts = new Map(); // kind -> [ { geometry, material, matrix } per level ]
    kit.scene.traverse((o) => {
      const m = o.isMesh && /^(.*)_lod(\d)$/.exec(o.name);
      if (!m) return;
      if (!parts.has(m[1])) parts.set(m[1], []);
      o.material.envMapIntensity = reflections;
      parts.get(m[1])[+m[2]] = { geometry: o.geometry, material: o.material, matrix: o.matrixWorld.clone() };
    });

    const soups = [];
    const box = new THREE.Box3();
    for (const [kind, x, y, z, yaw] of data.items) {
      const levels = parts.get(kind);
      if (!levels) continue;
      const matrix = new THREE.Matrix4().makeRotationY(yaw).setPosition(x, y, z);
      const geo = levels[0].geometry;
      if (!geo.boundingBox) geo.computeBoundingBox();
      box.copy(geo.boundingBox).applyMatrix4(levels[0].matrix);
      const size = box.getSize(new THREE.Vector3());
      const radius = Math.hypot(size.x, size.z) / 2;
      // Collision box of the piece (its trees and planters included)
      const center = box.getCenter(new THREE.Vector3());
      const g = new THREE.BoxGeometry(size.x, size.y, size.z).translate(center.x, center.y, center.z)
        .applyMatrix4(matrix).toNonIndexed();
      soups.push(g.attributes.position.array);
      // Distance measured from the piece's center in the world
      const c = center.clone().applyMatrix4(matrix);
      if (!this.kinds.has(kind)) this.kinds.set(kind, { list: [] });
      this.kinds.get(kind).list.push({ x: c.x, z: c.z, radius, matrix });
    }
    for (const [kind, entry] of this.kinds) {
      entry.levels = parts.get(kind).map((p, lod) => {
        const inst = new THREE.InstancedMesh(p.geometry, p.material, entry.list.length);
        inst.userData.local = p.matrix;
        inst.count = 0;
        inst.castShadow = lod < 2;
        inst.receiveShadow = true;
        inst.frustumCulled = false;
        this.scene.add(inst);
        return inst;
      });
    }
    const geo = mergeSoups(soups);
    geo.computeBoundingBox();
    const b = geo.boundingBox;
    this.part = { collider: new WorldCollider(geo), minX: b.min.x, maxX: b.max.x, minZ: b.min.z, maxZ: b.max.z, landmark: true };
    return this;
  }

  // Each piece drawn with the level of detail of its distance
  update(position, dt = 0) {
    this.timer -= dt;
    if (this.timer > 0) return;
    this.timer = REFILL;
    const m = new THREE.Matrix4();
    for (const { levels, list } of this.kinds.values()) {
      for (const inst of levels) inst.count = 0;
      for (const it of list) {
        const d = Math.max(0, Math.hypot(it.x - position.x, it.z - position.z) - it.radius);
        if (d > VISIBLE) continue;
        const inst = levels[d < NEAR ? 0 : d < MID ? 1 : 2] ?? levels[levels.length - 1];
        inst.setMatrixAt(inst.count++, m.multiplyMatrices(it.matrix, inst.userData.local));
      }
      for (const inst of levels) inst.instanceMatrix.needsUpdate = true;
    }
  }
}
