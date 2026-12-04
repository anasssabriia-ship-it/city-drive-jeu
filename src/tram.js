import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WorldCollider } from './collision.js';
import { mergeSoups } from './city.js';
import { obbOverlap } from './traffic.js';
import { freeze } from './meshUtils.js';

// Casablanca tramway, lines T1-T4 on their real tracks and stops
// (tools/build_tram.py, from OpenStreetMap): track bed and grooved rails,
// overhead line on poles, a platform at every stop (shelter, green sign with
// the station's name, ticket machine, validators, railing) and the trams
// (Alstom Citadis in the Casablanca livery, tools/prepare_tram.py) running
// from stop to stop, waiting at the stations, turning back at the terminus.
// Its 7 modules follow the curves. They brake for what stands on the track;
// solid for the player and the cars, an obstacle for the traffic.

const GAUGE = 1.435;
const BED_HALF = 1.45;      // m: half width of the track bed
const BED_Y = 0.03;        // above the ground (each point's height in tram.json)
const RAIL_Y = 0.045;
const RAIL_W = 0.07;
const WIRE_Y = 5.8;
const POLE_SPACING = 40;
const CHUNK = 250;          // m
const VISIBLE = 650;        // m: chunks, stations and trams beyond are hidden
const PLATFORM = { length: 46, width: 3.0, height: 0.3, offset: 3.2 };

const V_MAX = 12.5;         // m/s (45 km/h)
const ACCEL = 1.1;
const BRAKE = 1.3;
const EMERGENCY = 3.0;
const DWELL = 20;           // s at a station
const TURN = 45;            // s at the terminus
const SPACING = 1600;       // m between trams on a line
const HALF_WIDTH = 1.33;
const POOL = 14;            // trams drawn at once

// A polyline (x, y, z in cm) with its arc length, for points along it
class Path {
  constructor(flat) {
    const n = flat.length / 3;
    this.x = new Float64Array(n);
    this.y = new Float64Array(n);
    this.z = new Float64Array(n);
    this.s = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      this.x[i] = flat[3 * i] / 100;
      this.y[i] = flat[3 * i + 1] / 100;
      this.z[i] = flat[3 * i + 2] / 100;
      if (i) this.s[i] = this.s[i - 1] + Math.hypot(this.x[i] - this.x[i - 1], this.z[i] - this.z[i - 1]);
    }
    this.length = this.s[n - 1];
  }

  // Point at arc length s (extended along the end segments beyond the ends)
  at(s, out) {
    const { x, z } = this;
    let lo = 0;
    let hi = this.s.length - 1;
    if (s <= 0) hi = 1;
    else if (s >= this.length) lo = hi - 1;
    else {
      while (hi - lo > 1) {
        const mid = (lo + hi) >> 1;
        if (this.s[mid] <= s) lo = mid; else hi = mid;
      }
    }
    const seg = this.s[hi] - this.s[lo] || 1;
    const t = (s - this.s[lo]) / seg;
    out.x = x[lo] + (x[hi] - x[lo]) * t;
    out.y = this.y[lo] + (this.y[hi] - this.y[lo]) * Math.min(1, Math.max(0, t));
    out.z = z[lo] + (z[hi] - z[lo]) * t;
    return out;
  }
}

function noiseTexture(base, size = 256, amount = 0.12) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  g.fillStyle = base;
  g.fillRect(0, 0, size, size);
  const img = g.getImageData(0, 0, size, size);
  for (let i = 0; i < img.data.length; i += 4) {
    const k = 1 + (Math.random() - 0.5) * amount;
    img.data[i] *= k; img.data[i + 1] *= k; img.data[i + 2] *= k;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

// Perforated screen of the shelters: grey with square holes
function screenTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  g.fillStyle = '#4b4f52';
  g.fillRect(0, 0, 128, 128);
  g.clearRect(0, 0, 0, 0);
  for (let y = 0; y < 128; y += 16) for (let x = 0; x < 128; x += 16) g.clearRect(x + 4, y + 4, 9, 9);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// Green station sign: line badges and the name, as on the platforms
function signTexture(name, lines, colours) {
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 64;
  const g = c.getContext('2d');
  g.fillStyle = '#1d7a43';
  g.fillRect(0, 0, 1024, 64);
  let x = 18;
  for (const l of lines) {
    g.fillStyle = colours[l] ?? '#e33';
    g.beginPath();
    g.arc(x + 22, 32, 22, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = '#fff';
    g.font = 'bold 24px sans-serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(l, x + 22, 33);
    x += 54;
  }
  g.fillStyle = '#fff';
  g.font = 'bold 34px sans-serif';
  g.textAlign = 'left';
  g.textBaseline = 'middle';
  g.fillText(name, x + 12, 34, 1000 - x);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

export class Trams {
  constructor(scene) {
    this.scene = scene;
    this.chunks = [];
    this.stations = [];
    this.trams = [];
    this.visuals = [];
  }

  async load(url, modelUrl, envMap) {
    const [data, gltf] = await Promise.all([fetch(url).then((r) => r.json()), new GLTFLoader().loadAsync(modelUrl)]);
    this.mats = {
      bed: new THREE.MeshStandardMaterial({ map: noiseTexture('#b5a38a'), roughness: 0.95, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }),
      rail: new THREE.MeshStandardMaterial({ color: '#6f6f6c', metalness: 0.5, roughness: 0.45, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6 }),
      pole: new THREE.MeshStandardMaterial({ color: '#5d6266', metalness: 0.6, roughness: 0.5, envMap }),
      wire: new THREE.LineBasicMaterial({ color: '#2a2c2e' }),
      slab: new THREE.MeshStandardMaterial({ map: noiseTexture('#a9a7a1', 256, 0.18), roughness: 0.9 }),
      edge: new THREE.MeshStandardMaterial({ color: '#e8e4d8', roughness: 0.7 }),
      roof: new THREE.MeshStandardMaterial({ color: '#34383b', metalness: 0.4, roughness: 0.55, envMap }),
      steel: new THREE.MeshStandardMaterial({ color: '#7d8387', metalness: 0.7, roughness: 0.4, envMap }),
      screen: new THREE.MeshStandardMaterial({ map: screenTexture(), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.6, metalness: 0.4 }),
      machine: new THREE.MeshStandardMaterial({ color: '#8e9396', metalness: 0.5, roughness: 0.45, envMap }),
      orange: new THREE.MeshStandardMaterial({ color: '#e8641e', emissive: '#7a2a05', roughness: 0.4 }),
    };
    this.colours = Object.fromEntries(data.routes.map((r) => [r.ref, r.colour]));
    const soups = [];
    this.buildTracks(data.tracks);
    for (const p of data.platforms) this.buildStation(p, soups);
    const geo = mergeSoups(soups);
    geo.computeBoundingBox();
    const b = geo.boundingBox;
    this.part = { collider: new WorldCollider(geo), minX: b.min.x, maxX: b.max.x, minZ: b.min.z, maxZ: b.max.z, landmark: true };

    // The tram model: one node per module (a group of meshes, one per
    // material), its place along the tram in its extras
    this.modules = [];
    gltf.scene.traverse((o) => {
      if (!/^module_\d+$/.test(o.name) || o.userData.center === undefined) return;
      o.traverse((m) => {
        if (!m.isMesh) return;
        m.castShadow = m.receiveShadow = true;
        for (const mat of [m.material].flat()) if (!mat.envMap) { mat.envMap = envMap; mat.envMapIntensity = 0.9; }
      });
      this.modules.push({ mesh: o, center: o.userData.center, length: o.userData.length });
    });
    this.modules.sort((a, b) => a.center - b.center);
    this.halfLength = Math.max(...this.modules.map((m) => Math.abs(m.center) + m.length / 2));
    for (let i = 0; i < POOL; i++) {
      const group = new THREE.Group();
      for (const m of this.modules) {
        const mesh = m.mesh.clone();
        mesh.position.set(0, 0, 0);
        mesh.rotation.set(0, 0, 0);
        group.add(mesh);
      }
      group.visible = false;
      this.scene.add(group);
      this.visuals.push({ group, tram: null });
    }

    // Lines and trams, spread along each line
    this.routes = data.routes.map((r) => ({ ...r, path: new Path(r.path) }));
    for (const r of this.routes) r.partner = this.routes.find((o) => o !== r && o.ref === r.ref) ?? r;
    for (const r of this.routes) {
      const n = Math.max(2, Math.floor(r.path.length / SPACING));
      for (let k = 0; k < n; k++) {
        const s = ((k + 0.5) / n) * r.path.length;
        this.trams.push({ route: r, s, v: 0, wait: 0, next: r.stops.findIndex((st) => st.s > s), boxes: [] });
      }
    }
    return this;
  }

  // --- Tracks ------------------------------------------------------------------------------------
  buildTracks(tracks) {
    const byChunk = new Map();
    const chunkOf = (x, z) => {
      const key = `${Math.floor(x / CHUNK)},${Math.floor(z / CHUNK)}`;
      if (!byChunk.has(key)) byChunk.set(key, { bed: [], rails: [], wires: [], poles: [], arms: [] });
      return byChunk.get(key);
    };
    // Points of every track every few m, to find the track next to another
    const grid = new Map();
    const cell = (x, z) => `${Math.floor(x / 20)},${Math.floor(z / 20)}`;
    const paths = tracks.map((t) => new Path(t));
    paths.forEach((p, id) => {
      const q = {};
      for (let s = 0; s <= p.length; s += 4) {
        p.at(s, q);
        const k = cell(q.x, q.z);
        if (!grid.has(k)) grid.set(k, []);
        grid.get(k).push([q.x, q.z, id]);
      }
    });
    const otherTrack = (x, z, id) => {
      let best = null;
      let bd = 12;
      for (let i = -1; i <= 1; i++) {
        for (let j = -1; j <= 1; j++) {
          for (const [px, pz, pid] of grid.get(`${Math.floor(x / 20) + i},${Math.floor(z / 20) + j}`) ?? []) {
            const d = Math.hypot(px - x, pz - z);
            if (pid !== id && d < bd) { bd = d; best = [px, pz]; }
          }
        }
      }
      return best;
    };

    const strip = (list, ax, ay, az, bx, by, bz, nax, naz, nbx, nbz, o0, o1, s0, s1) => {
      // quad between offsets o0..o1 (along the miter normals) from a to b
      list.push(
        ax + nax * o0, ay, az + naz * o0, 0, s0, bx + nbx * o0, by, bz + nbz * o0, 0, s1, bx + nbx * o1, by, bz + nbz * o1, 1, s1,
        ax + nax * o0, ay, az + naz * o0, 0, s0, bx + nbx * o1, by, bz + nbz * o1, 1, s1, ax + nax * o1, ay, az + naz * o1, 1, s0);
    };
    paths.forEach((p, id) => {
      const n = p.x.length;
      // miter normals (left of the direction), limited on sharp corners
      const nx = new Float64Array(n);
      const nz = new Float64Array(n);
      for (let i = 0; i < n; i++) {
        const a = Math.max(0, i - 1);
        const b = Math.min(n - 1, i + 1);
        let dx = p.x[b] - p.x[a];
        let dz = p.z[b] - p.z[a];
        const l = Math.hypot(dx, dz) || 1;
        dx /= l; dz /= l;
        let mx = dz;
        let mz = -dx;
        if (i > 0 && i < n - 1) {
          const sx = p.x[i] - p.x[i - 1];
          const sz = p.z[i] - p.z[i - 1];
          const sl = Math.hypot(sx, sz) || 1;
          const dot = (sz / sl) * mx + (-sx / sl) * mz;
          const k = 1 / Math.max(0.5, dot);
          mx *= k; mz *= k;
        }
        nx[i] = mx; nz[i] = mz;
      }
      for (let i = 0; i + 1 < n; i++) {
        const ax = p.x[i], ay = p.y[i], az = p.z[i], bx = p.x[i + 1], by = p.y[i + 1], bz = p.z[i + 1];
        const c = chunkOf((ax + bx) / 2, (az + bz) / 2);
        const s0 = p.s[i] / 4;
        const s1 = p.s[i + 1] / 4;
        strip(c.bed, ax, ay + BED_Y, az, bx, by + BED_Y, bz, nx[i], nz[i], nx[i + 1], nz[i + 1], -BED_HALF, BED_HALF, s0, s1);
        for (const side of [-1, 1]) {
          const o = side * GAUGE / 2;
          strip(c.rails, ax, ay + RAIL_Y, az, bx, by + RAIL_Y, bz, nx[i], nz[i], nx[i + 1], nz[i + 1], o - RAIL_W / 2, o + RAIL_W / 2, s0, s1);
        }
        c.wires.push(ax, ay + WIRE_Y, az, bx, by + WIRE_Y, bz);
      }
      // Poles on the side away from the other track (center line of the corridor kept clear)
      const q = {};
      const r = {};
      for (let s = POLE_SPACING / 2; s < p.length; s += POLE_SPACING) {
        p.at(s, q);
        p.at(s + 1, r);
        const dl = Math.hypot(r.x - q.x, r.z - q.z) || 1;
        let lx = (r.z - q.z) / dl;
        let lz = -(r.x - q.x) / dl;
        const o = otherTrack(q.x, q.z, id);
        if (o && (o[0] - q.x) * lx + (o[1] - q.z) * lz > 0) { lx = -lx; lz = -lz; }
        else if (!o) { lx = -lx; lz = -lz; }
        const px = q.x + lx * 2.3;
        const pz = q.z + lz * 2.3;
        const c = chunkOf(px, pz);
        c.poles.push([px, q.y, pz]);
        c.arms.push([px - lx * 1.15, q.y, pz - lz * 1.15, Math.atan2(lx, lz)]);  // from the pole over its track
      }
    });

    const pole = new THREE.CylinderGeometry(0.11, 0.14, 7.2, 8).translate(0, 3.6, 0);
    const arm = new THREE.BoxGeometry(0.08, 0.1, 2.5).translate(0, 6.1, 0);
    const m = new THREE.Matrix4();
    for (const c of byChunk.values()) {
      const group = new THREE.Group();
      const ribbon = (arr, material) => {
        const g = new THREE.BufferGeometry();
        const a = new Float32Array(arr);
        const inter = new THREE.InterleavedBuffer(a, 5);
        g.setAttribute('position', new THREE.InterleavedBufferAttribute(inter, 3, 0));
        g.setAttribute('uv', new THREE.InterleavedBufferAttribute(inter, 2, 3));
        const count = arr.length / 5;
        const normals = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) normals[i * 3 + 1] = 1;
        g.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
        const mesh = new THREE.Mesh(g, material);
        mesh.receiveShadow = true;
        return mesh;
      };
      group.add(ribbon(c.bed, this.mats.bed), ribbon(c.rails, this.mats.rail));
      const wires = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(c.wires, 3));
      group.add(new THREE.LineSegments(wires, this.mats.wire));
      if (c.poles.length) {
        const poles = new THREE.InstancedMesh(pole, this.mats.pole, c.poles.length);
        const arms = new THREE.InstancedMesh(arm, this.mats.pole, c.arms.length);
        c.poles.forEach(([x, y, z], i) => poles.setMatrixAt(i, m.makeTranslation(x, y, z)));
        c.arms.forEach(([x, y, z, yaw], i) => arms.setMatrixAt(i, m.makeRotationY(yaw).setPosition(x, y, z)));
        poles.castShadow = arms.castShadow = true;
        poles.computeBoundingSphere();
        arms.computeBoundingSphere();
        group.add(poles, arms);
      }
      const sphere = new THREE.Box3().setFromObject(group).getBoundingSphere(new THREE.Sphere());
      this.scene.add(freeze(group));
      this.chunks.push({ group, sphere });
    }
  }

  // --- Stations ----------------------------------------------------------------------------------
  buildStation(p, soups) {
    const { length: L, width: W, height: H, offset } = PLATFORM;
    const group = new THREE.Group();
    // Frame: x across (toward the platform's back), z along the track
    const fx = Math.sin(p.yaw);
    const fz = Math.cos(p.yaw);
    const lx = fz * p.side;    // from the track toward the platform
    const lz = -fx * p.side;
    group.position.set(p.x + lx * offset, p.y ?? 0, p.z + lz * offset);
    group.rotation.y = Math.atan2(-lz, lx);  // local +x = toward the back, +z along the track
    const box = (w, h, d, x, y, z, material, solid = true) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z), material);
      mesh.castShadow = mesh.receiveShadow = true;
      group.add(mesh);
      if (solid) {
        group.updateMatrixWorld(true);
        soups.push(mesh.geometry.clone().applyMatrix4(group.matrixWorld).toNonIndexed().attributes.position.array);
      }
      return mesh;
    };
    box(W, H, L, 0, -0.05, 0, this.mats.slab);
    box(0.25, 0.006, L, -W / 2 + 0.2, H - 0.05, 0, this.mats.edge, false);       // edge line
    // Railing along the back, open at both ends
    const back = W / 2 - 0.08;
    box(0.06, 0.05, L - 8, back, H + 1.0, 0, this.mats.steel, false);
    for (let z = -L / 2 + 4; z <= L / 2 - 4 + 0.01; z += 2.5) box(0.06, 1.0, 0.06, back, H, z, this.mats.steel, false);
    box(0.06, 1.05, L - 8, back, H, 0, this.mats.steel, true).visible = false;      // its collision
    // Shelter: posts at the back, canopy, perforated screen, sign
    const SL = 14;
    for (const z of [-SL / 2 + 0.5, 0, SL / 2 - 0.5]) box(0.16, 2.9, 0.16, back - 0.2, H, z, this.mats.roof);
    box(W + 0.2, 0.2, SL, 0.1, H + 2.9, 0, this.mats.roof, false);
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(SL - 2, 2.1), this.mats.screen);
    screen.material = this.mats.screen;
    screen.position.set(back - 0.25, H + 0.35 + 1.05, 0);
    screen.rotation.y = Math.PI / 2;
    screen.geometry.attributes.uv.array.forEach((v, i, a) => { a[i] = i % 2 === 0 ? v * (SL - 2) / 1.6 : v * 2.1 / 1.6; });
    group.add(screen);
    const sign = new THREE.MeshStandardMaterial({ map: signTexture(p.name, p.lines, this.colours), roughness: 0.5 });
    for (const side of [-1, 1]) {
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(SL * 0.8, 0.55), sign);
      plane.position.set(-W / 2 - 0.02 + (side > 0 ? 0 : 0.04), H + 2.6, 0);
      plane.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2;
      if (side < 0) plane.position.x = -W / 2 + 0.06;
      group.add(plane);
    }
    box(0.04, 0.55, SL * 0.8, -W / 2 + 0.02, H + 2.325, 0, this.mats.roof, false);
    // Ticket machine and validators by the entrance
    box(0.5, 1.7, 0.7, back - 0.45, H, SL / 2 + 2.0, this.mats.machine);
    box(0.02, 0.35, 0.4, back - 0.71, H + 1.1, SL / 2 + 2.0, this.mats.orange, false);
    for (const z of [SL / 2 + 4.0, -SL / 2 - 2.5]) {
      box(0.18, 1.2, 0.25, back - 0.6, H, z, this.mats.machine);
      box(0.02, 0.16, 0.16, back - 0.7, H + 1.0, z, this.mats.orange, false);
    }
    this.scene.add(freeze(group));
    const sphere = new THREE.Sphere(group.position.clone(), L / 2 + 2);
    this.stations.push({ group, sphere, name: p.name });
  }

  // --- Trams -------------------------------------------------------------------------------------
  // obstacles: [{ pos, radius }] (player, cars) the trams brake for
  update(dt, focus, obstacles = []) {
    dt = Math.min(dt, 0.1);
    const q = {};
    const r = {};
    for (const t of this.trams) {
      const path = t.route.path;
      if (t.wait > 0) {
        t.wait -= dt;
        if (t.wait <= 0 && t.turning) {
          // terminus: back the other way
          t.turning = false;
          t.route = t.route.partner;
          t.s = Math.min(this.halfLength, t.route.path.length);
          t.next = t.route.stops.findIndex((st) => st.s > t.s - 1);
        }
        continue;
      }
      // Where to stop: the next station, or the end of the line
      const stop = t.next >= 0 && t.next < t.route.stops.length ? t.route.stops[t.next].s : path.length - this.halfLength;
      let room = stop - t.s;
      // The tram ahead on the same line
      for (const o of this.trams) {
        if (o !== t && o.route === t.route && o.s > t.s) room = Math.min(room, o.s - t.s - 2 * this.halfLength - 15);
      }
      // Something on the track ahead (only near the player)
      let emergency = false;
      const near = Math.hypot(path.at(t.s, q).x - focus.x, q.z - focus.z) < 300;
      if (near) {
        for (let d = 0; d <= 40; d += 4) {
          path.at(t.s + this.halfLength + d, r);
          for (const o of obstacles) {
            if (Math.hypot(o.pos.x - r.x, o.pos.z - r.z) < HALF_WIDTH + (o.radius ?? 1)) {
              if (d - 3 < room) { room = d - 3; emergency = true; }
              break;
            }
          }
          if (emergency) break;
        }
      }
      const brake = emergency ? EMERGENCY : BRAKE;
      const target = Math.min(V_MAX, Math.sqrt(2 * brake * Math.max(0, room)));
      t.v = target > t.v ? Math.min(target, t.v + ACCEL * dt) : Math.max(target, t.v - (emergency ? EMERGENCY * 2 : brake * 1.5) * dt);
      t.s += t.v * dt;
      t.ring = emergency && t.v > 0.5;
      // At the station / the terminus
      if (t.v < 0.05 && stop - t.s < 1.0) {
        t.v = 0;
        if (t.next >= 0 && t.next < t.route.stops.length) {
          t.wait = DWELL;
          t.next++;
        } else {
          t.wait = TURN;
          t.turning = true;
        }
      }
    }
    this.place(focus);
    // Far chunks and stations hidden
    for (const list of [this.chunks, this.stations]) {
      for (const c of list) {
        const d = Math.hypot(c.sphere.center.x - focus.x, c.sphere.center.z - focus.z) - c.sphere.radius;
        c.group.visible = d < VISIBLE;
      }
    }
  }

  // The closest trams get a model; its modules along the curve
  place(focus) {
    const q = {};
    const a = {};
    const b = {};
    const near = [];
    for (const t of this.trams) {
      t.route.path.at(t.s, q);
      t.x = q.x;
      t.z = q.z;
      t.dist = Math.hypot(q.x - focus.x, q.z - focus.z);
      t.boxes.length = 0;
      if (t.dist < VISIBLE) near.push(t);
    }
    near.sort((u, v) => u.dist - v.dist);
    const shown = new Set(near.slice(0, POOL));
    for (const v of this.visuals) {
      if (v.tram && !shown.has(v.tram)) { v.tram.visual = null; v.tram = null; v.group.visible = false; }
      v.group.matrixWorldAutoUpdate = v.group.visible;   // (idle ones skipped)
    }
    for (const t of shown) {
      if (!t.visual) {
        const v = this.visuals.find((u) => !u.tram);
        v.tram = t;
        t.visual = v;
      }
      const v = t.visual;
      v.group.visible = true;
      v.group.matrixWorldAutoUpdate = true;
      const path = t.route.path;
      this.modules.forEach((m, i) => {
        const s = t.s + m.center;
        path.at(s - m.length / 2, a);
        path.at(s + m.length / 2, b);
        const yaw = Math.atan2(b.x - a.x, b.z - a.z);
        const mesh = v.group.children[i];
        mesh.position.set((a.x + b.x) / 2, (a.y + b.y) / 2 + RAIL_Y, (a.z + b.z) / 2);
        mesh.rotation.y = yaw - Math.PI / 2;
        if (t.dist < 150) t.boxes.push({ position: mesh.position, yaw, halfWidth: HALF_WIDTH, halfLength: m.length / 2 + 0.3, speed: t.v });
      });
    }
  }

  // Boxes of the modules of the trams near the player (traffic's convention:
  // yaw from +z, forward = (sin yaw, cos yaw))
  boxes() {
    return this.trams.flatMap((t) => t.boxes);
  }

  // The player's car against the trams (they don't give way)
  collideCar(car) {
    let impact = 0;
    for (const b of this.boxes()) {
      if (b.position.distanceTo(car.position) > 12) continue;
      const push = obbOverlap(car.position, car.yaw, car.halfWidth, car.halfLength, b.position, b.yaw, b.halfWidth, b.halfLength);
      if (!push) continue;
      impact = Math.max(impact, car.hitObstacle(push.nx, push.nz, push.depth, b.speed * Math.sin(b.yaw), b.speed * Math.cos(b.yaw)));
    }
    return impact;
  }
}
