import * as THREE from 'three';
import { WorldCollider } from './collision.js';
import { mergeSoups } from './city.js';
import { getGroundWarp } from './groundWarp.js';
import { freeze } from './meshUtils.js';

// Iron railing along the sea front (corniche, around the Hassan II Mosque),
// on lines traced by tools/build_railings.py: a low concrete curb, posts,
// top and bottom rails and close vertical bars, painted dark. Drawn as
// instanced boxes in chunks (hidden far away) and solid for the player and
// the car.

const POST_SPACING = 2.4;  // m
const BAR_SPACING = 0.14;  // m
const CURB_HEIGHT = 0.22;
const CURB_WIDTH = 0.34;
const RAIL_HEIGHT = 1.0;   // above the curb
const CHUNK = 150;         // m
const VISIBLE = 420;       // m: chunks beyond are hidden

export class Railings {
  constructor(scene) {
    this.scene = scene;
    this.chunks = [];
  }

  async load(url, envMap) {
    const data = await (await fetch(url)).json();
    const iron = new THREE.MeshStandardMaterial({ color: '#262c2b', metalness: 0.75, roughness: 0.42, envMap, envMapIntensity: 0.8 });
    const concrete = new THREE.MeshStandardMaterial({ color: '#d9d2c4', roughness: 0.9, envMap, envMapIntensity: 0.3 });
    const box = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0); // base at y = 0, length along z

    // Pieces, as oriented boxes: [x, y, z, yaw, width, height, length]
    const byChunk = new Map();
    const chunkOf = (x, z) => {
      const key = `${Math.floor(x / CHUNK)},${Math.floor(z / CHUNK)}`;
      if (!byChunk.has(key)) byChunk.set(key, { posts: [], bars: [], rails: [], curbs: [] });
      return byChunk.get(key);
    };
    const soups = [];
    for (const flat of data.lines) {
      const p = [];
      // (down with the ground where it was let down: the corniche by Anfa Place)
      const warp = getGroundWarp();
      for (let i = 0; i < flat.length; i += 3) p.push(new THREE.Vector3(flat[i] / 100, flat[i + 1] / 100 - (warp?.(flat[i] / 100, flat[i + 2] / 100) ?? 0), flat[i + 2] / 100));
      for (let i = 0; i + 1 < p.length; i++) {
        const a = p[i];
        const b = p[i + 1];
        const dx = b.x - a.x;
        const dz = b.z - a.z;
        const len = Math.hypot(dx, dz);
        if (len < 0.05) continue;
        const yaw = Math.atan2(dx, dz);
        const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
        const c = chunkOf(mid.x, mid.z);
        const top = CURB_HEIGHT;
        // Curb and rails overlap a little at the corners
        c.curbs.push([mid.x, mid.y, mid.z, yaw, CURB_WIDTH, CURB_HEIGHT, len + CURB_WIDTH * 0.5]);
        c.rails.push([mid.x, mid.y + top + RAIL_HEIGHT - 0.05, mid.z, yaw, 0.06, 0.05, len + 0.06]);
        c.rails.push([mid.x, mid.y + top + 0.1, mid.z, yaw, 0.04, 0.04, len + 0.04]);
        const posts = Math.max(1, Math.round(len / POST_SPACING));
        for (let k = 0; k < posts; k++) {
          const t = k / posts;
          chunkOf(a.x + dx * t, a.z + dz * t).posts.push([a.x + dx * t, a.y + top, a.z + dz * t, yaw, 0.07, RAIL_HEIGHT, 0.07]);
        }
        const bars = Math.floor(len / BAR_SPACING);
        for (let k = 1; k < bars; k++) {
          const t = k / bars;
          c.bars.push([a.x + dx * t, a.y + top + 0.1, a.z + dz * t, yaw, 0.022, RAIL_HEIGHT - 0.15, 0.022]);
        }
        // Collision: one solid box along the segment
        const solid = new THREE.BoxGeometry(CURB_WIDTH, CURB_HEIGHT + RAIL_HEIGHT, len).translate(0, (CURB_HEIGHT + RAIL_HEIGHT) / 2, 0)
          .applyMatrix4(new THREE.Matrix4().makeRotationY(yaw).setPosition(mid.x, mid.y, mid.z)).toNonIndexed();
        soups.push(solid.attributes.position.array);
      }
      // Post at the end of the line
      const last = p[p.length - 1];
      chunkOf(last.x, last.z).posts.push([last.x, last.y + CURB_HEIGHT, last.z, 0, 0.07, RAIL_HEIGHT, 0.07]);
    }

    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const up = new THREE.Vector3(0, 1, 0);
    const pos = new THREE.Vector3();
    const scale = new THREE.Vector3();
    const instanced = (list, material, shadows) => {
      const mesh = new THREE.InstancedMesh(box, material, list.length);
      list.forEach(([x, y, z, yaw, w, h, l], i) => {
        mesh.setMatrixAt(i, m.compose(pos.set(x, y, z), q.setFromAxisAngle(up, yaw), scale.set(w, h, l)));
      });
      mesh.castShadow = shadows;
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      return mesh;
    };
    for (const c of byChunk.values()) {
      const group = new THREE.Group();
      for (const [list, material] of [[c.curbs, concrete], [c.rails, iron], [c.posts, iron], [c.bars, iron]]) {
        if (list.length) group.add(instanced(list, material, true));
      }
      const sphere = new THREE.Box3().setFromObject(group).getBoundingSphere(new THREE.Sphere());
      this.scene.add(freeze(group));
      this.chunks.push({ group, sphere });
    }

    const geo = mergeSoups(soups);
    geo.computeBoundingBox();
    const b = geo.boundingBox;
    this.part = { collider: new WorldCollider(geo), minX: b.min.x, maxX: b.max.x, minZ: b.min.z, maxZ: b.max.z, landmark: true };
    return this;
  }

  // Far chunks hidden
  update(position) {
    for (const c of this.chunks) {
      const d = Math.hypot(c.sphere.center.x - position.x, c.sphere.center.z - position.z) - c.sphere.radius;
      c.group.visible = d < VISIBLE;
    }
  }
}
