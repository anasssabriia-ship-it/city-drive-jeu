import * as THREE from 'three';
import { smashables } from './props.js';
import { resolveCircleOBB } from './physics.js';

// Street furniture that cars knock over, after REDRIVER2's smashable objects
// (objcoll.c / bcollide.c, MIT, Copyright (c) 2020 SoapyMan): bins, benches
// and signs are not part of the collision mesh. A car hitting one hides its
// instance and throws a copy that tumbles and lies on the ground; it is put
// back once the player is far away. On foot they are obstacles. Also flies
// loose parts (hubcaps).

const CELL = 20;
const BACK_AFTER = 60;     // s before a knocked item can come back...
const BACK_DISTANCE = 80;  // ...when the player is at least this far
const GRAVITY = 20;
const hidden = new THREE.Matrix4().makeScale(0, 0, 0);
const v3 = new THREE.Vector3();
const q = new THREE.Quaternion();

// Is the object still in the scene (its city tile loaded)?
function attached(o) {
  while (o.parent) o = o.parent;
  return o.isScene === true;
}

export class Smashables {
  constructor(scene, world) {
    this.scene = scene;
    this.world = world;
    this.grid = new Map();
    this.indexed = 0;
    this.flying = []; // { mesh, vx, vy, vz, axis, angle, spin, item, age, rest }
    this.purgeT = 0;
  }

  key(x, z) {
    return `${Math.floor(x / CELL)},${Math.floor(z / CELL)}`;
  }

  // Index new items (tiles just loaded); forget the unloaded ones
  refresh(dt) {
    for (; this.indexed < smashables.length; this.indexed++) {
      const it = smashables[this.indexed];
      const e = new THREE.Euler().setFromRotationMatrix(it.matrix, 'YXZ');
      it.yaw = e.y;
      it.hw = it.size[0] / 2;
      it.hl = it.size[2] / 2;
      it.r = Math.max(it.hw, it.hl);
      const k = this.key(it.x, it.z);
      if (!this.grid.has(k)) this.grid.set(k, []);
      this.grid.get(k).push(it);
    }
    this.purgeT -= dt;
    if (this.purgeT > 0) return;
    this.purgeT = 3;
    const keep = smashables.filter((it) => attached(it.root));
    if (keep.length === smashables.length) return;
    smashables.length = 0;
    smashables.push(...keep);
    this.grid.clear();
    this.indexed = 0;
    for (const f of [...this.flying]) if (f.item && !attached(f.item.root)) this.removeFlyer(f);
  }

  *near(x, z, r) {
    const x0 = Math.floor((x - r) / CELL);
    const x1 = Math.floor((x + r) / CELL);
    const z0 = Math.floor((z - r) / CELL);
    const z1 = Math.floor((z + r) / CELL);
    for (let i = x0; i <= x1; i++) {
      for (let j = z0; j <= z1; j++) {
        for (const it of this.grid.get(`${i},${j}`) ?? []) {
          if (!it.down && Math.hypot(it.x - x, it.z - z) < r + it.r) yield it;
        }
      }
    }
  }

  // Cars driving into items: knocked over above walking pace, else pushed
  // back. Returns [{ item, car, speed }] for the knocked ones.
  hitByCars(cars) {
    const hits = [];
    for (const car of cars) {
      const fx = Math.sin(car.yaw);
      const fz = Math.cos(car.yaw);
      for (const it of this.near(car.position.x, car.position.z, car.halfLength + 1)) {
        if (Math.abs(it.y - car.position.y) > 2) continue;
        const dx = it.x - car.position.x;
        const dz = it.z - car.position.z;
        const along = dx * fx + dz * fz;
        const side = dx * fz - dz * fx;
        const r = Math.min(it.r, 0.6);
        if (Math.abs(along) > car.halfLength + r || Math.abs(side) > car.halfWidth + r) continue;
        const speed = Math.hypot(car.vel.x, car.vel.y);
        if (speed > 1.5) {
          this.smash(it, car.vel.x * 0.9, 2 + speed * 0.15, car.vel.y * 0.9);
          car.vel.multiplyScalar(0.95);
          hits.push({ item: it, car, speed });
        } else {
          const d = Math.hypot(dx, dz) || 1;
          car.hitObstacle(-dx / d, -dz / d, 0.05);
        }
      }
    }
    return hits;
  }

  // Explosion: everything around flies away
  blast(pos, radius) {
    for (const it of [...this.near(pos.x, pos.z, radius)]) {
      const dx = it.x - pos.x;
      const dz = it.z - pos.z;
      const d = Math.hypot(dx, dz) || 1;
      const k = 12 * (1 - d / radius);
      this.smash(it, (dx / d) * k, 3 + k * 0.5, (dz / d) * k);
    }
  }

  // The player on foot can't walk through items
  block(position, radius) {
    for (const it of this.near(position.x, position.z, radius + 1)) {
      if (position.y > it.y + it.size[1] || position.y + 1.8 < it.y) continue;
      resolveCircleOBB(position, radius, v3.set(it.x, it.y, it.z), it.yaw, it.hw, it.hl);
    }
  }

  smash(it, vx, vy, vz) {
    it.down = true;
    it.downT = 0;
    for (const p of it.parts) {
      p.inst.setMatrixAt(p.index, hidden);
      p.inst.instanceMatrix.needsUpdate = true;
    }
    const g = new THREE.Group();
    for (const p of it.parts) {
      const m = new THREE.Mesh(p.geometry, p.material);
      m.castShadow = true;
      g.add(m);
    }
    it.matrix.decompose(g.position, g.quaternion, g.scale);
    this.scene.add(g);
    this.throwMesh(g, vx, vy, vz, it);
  }

  // Loose part (hubcap...) flying off
  throwMesh(mesh, vx, vy, vz, item = null) {
    // Topples forward: around the horizontal axis across the motion
    const h = Math.hypot(vx, vz) || 1;
    const axis = new THREE.Vector3(vz / h, 0, -vx / h);
    this.flying.push({ mesh, vx, vy, vz, axis, angle: 0, spin: 2 + h * 0.6, item, age: 0, rest: false, base: mesh.quaternion.clone() });
  }

  removeFlyer(f) {
    this.scene.remove(f.mesh);
    this.flying.splice(this.flying.indexOf(f), 1);
  }

  update(dt, focus) {
    this.refresh(dt);
    for (const f of [...this.flying]) {
      f.age += dt;
      const m = f.mesh;
      if (!f.rest) {
        f.vy -= GRAVITY * dt;
        m.position.x += f.vx * dt;
        m.position.y += f.vy * dt;
        m.position.z += f.vz * dt;
        // Falls over until lying flat (a quarter turn)
        f.angle = Math.min(Math.PI / 2, f.angle + f.spin * dt);
        m.quaternion.copy(q.setFromAxisAngle(f.axis, f.angle)).multiply(f.base);
        const g = this.world.groundHeight(m.position.x, m.position.y + 0.5, m.position.z, 0.5);
        if (Number.isFinite(g) && m.position.y <= g) {
          m.position.y = g;
          if (Math.abs(f.vy) > 2) f.vy *= -0.3;
          else f.vy = 0;
          f.vx *= 0.7;
          f.vz *= 0.7;
          if (Math.hypot(f.vx, f.vz) < 0.2 && f.vy === 0 && f.angle >= Math.PI / 2) f.rest = true;
        }
        if (!Number.isFinite(g) && f.age > 5) f.rest = true;
      }
      // Back in place (or gone) after a while, out of sight
      const far = Math.hypot(m.position.x - focus.x, m.position.z - focus.z) > BACK_DISTANCE;
      if (f.age > BACK_AFTER && far) {
        this.removeFlyer(f);
        if (f.item) this.restore(f.item);
      }
    }
  }

  restore(it) {
    it.down = false;
    if (!attached(it.root)) return;
    for (const p of it.parts) {
      // The part matrices are the item matrix (no part offsets for these kinds)
      p.inst.setMatrixAt(p.index, it.matrix);
      p.inst.instanceMatrix.needsUpdate = true;
    }
  }
}

