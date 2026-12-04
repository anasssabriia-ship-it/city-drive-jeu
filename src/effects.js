import * as THREE from 'three';
import {TireTracks} from './tireTracks.js';

// Pooled visual effects: tracer lines, particle bursts, smoke, one flash
// light. Everything is preallocated, nothing is created per frame (the flash
// light always stays in the scene so the light count, and the shaders, never
// change). After OVERDRIVE CITY's effects.js (MIT, Copyright (c) 2026
// appleweiping, github.com/appleweiping/overdrive-city).

const MAX_TRACERS = 24;
const MAX_FIREBALLS = 4;
const color = new THREE.Color();

// Round soft dot (white, alpha fading to the edge), drawn once
function softDot(hardness) {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grad.addColorStop(0, 'rgba(255,255,255,1)');
  grad.addColorStop(hardness, 'rgba(255,255,255,0.8)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// One cloud of same-size particles, simulated on the CPU
class Particles {
  constructor(scene, count, size, opacity, map, blending = THREE.NormalBlending) {
    this.geometry = new THREE.BufferGeometry();
    this.pos = new Float32Array(count * 3);
    this.col = new Float32Array(count * 3);
    this.geometry.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    this.geometry.setAttribute('color', new THREE.BufferAttribute(this.col, 3));
    this.points = new THREE.Points(this.geometry, new THREE.PointsMaterial({
      size, map, vertexColors: true, transparent: true, opacity, depthWrite: false, blending,
    }));
    this.points.frustumCulled = false;
    scene.add(this.points);
    this.parts = []; // { i, vx, vy, vz, life, gravity, floor }
    this.free = [];
    for (let i = count - 1; i >= 0; i--) {
      this.free.push(i);
      this.pos[i * 3 + 1] = -1e4;
    }
  }

  spawn(x, y, z, vx, vy, vz, hex, life, gravity, floor) {
    if (!this.free.length) return;
    const i = this.free.pop();
    this.pos[i * 3] = x;
    this.pos[i * 3 + 1] = y;
    this.pos[i * 3 + 2] = z;
    color.set(hex);
    this.col[i * 3] = color.r;
    this.col[i * 3 + 1] = color.g;
    this.col[i * 3 + 2] = color.b;
    this.parts.push({ i, vx, vy, vz, life, gravity, floor });
  }

  update(dt) {
    for (let k = this.parts.length - 1; k >= 0; k--) {
      const p = this.parts[k];
      p.life -= dt;
      const i = p.i * 3;
      if (p.life <= 0) {
        this.pos[i + 1] = -1e4;
        this.free.push(p.i);
        this.parts[k] = this.parts[this.parts.length - 1];
        this.parts.pop();
        continue;
      }
      p.vy += p.gravity * dt;
      this.pos[i] += p.vx * dt;
      this.pos[i + 1] = Math.max(p.floor, this.pos[i + 1] + p.vy * dt);
      this.pos[i + 2] += p.vz * dt;
    }
    this.geometry.attributes.position.needsUpdate = true;
    this.geometry.attributes.color.needsUpdate = true;
  }
}

export class Effects {
  constructor(scene) {
    this.scene = scene;
    this.tracks=new TireTracks(scene);
    // Small particles (sparks, dust, skid marks) and big puffs (smoke, fire)
    const dot = softDot(0.5);
    const puff = softDot(0.15);
    this.small = new Particles(scene, 800, 0.3, 0.95, dot);
    this.big = new Particles(scene, 300, 2.2, 0.55, puff);
    this.flames = new Particles(scene, 200, 1.4, 0.9, puff, THREE.AdditiveBlending);

    // Fireballs: one big glowing point each, swelling and fading (points,
    // unlike sprites, are left out of the ambient occlusion pass)
    this.fireballs = [];
    for (let i = 0; i < MAX_FIREBALLS; i++) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3), 3));
      const m = new THREE.Points(g, new THREE.PointsMaterial({
        map: puff, color: '#ffb347', size: 1, transparent: true, opacity: 0, depthWrite: false,
        blending: THREE.AdditiveBlending, toneMapped: false,
      }));
      m.frustumCulled = false;
      m.visible = false;
      scene.add(m);
      this.fireballs.push({ mesh: m, life: 0 });
    }

    // Tracers: pooled 2-point lines
    this.tracers = [];
    for (let i = 0; i < MAX_TRACERS; i++) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(6), 3));
      const line = new THREE.Line(g, new THREE.LineBasicMaterial({ color: '#ffe9a0', transparent: true, opacity: 0 }));
      line.frustumCulled = false;
      scene.add(line);
      this.tracers.push({ line, life: 0 });
    }

    // One reusable flash (muzzle, explosions)
    // (created with the scene in main.js, before the shaders are precompiled: see the headlights there)
    this.flash = scene.userData.flashLight ?? new THREE.PointLight('#ffc060', 0, 25, 1.5);
    if (!this.flash.parent) scene.add(this.flash);
    this.flashT = 0;
  }

  spawn(x, y, z, vx, vy, vz, hex, life, gravity = -9, floor = y - 5) {
    this.small.spawn(x, y, z, vx, vy, vz, hex, life, gravity, floor);
  }

  sparks(x, y, z, n = 6) {
    for (let k = 0; k < n; k++) {
      const a = Math.random() * Math.PI * 2;
      const s = 2 + Math.random() * 5;
      this.spawn(x, y, z, Math.cos(a) * s, 2 + Math.random() * 4, Math.sin(a) * s,
        Math.random() < 0.5 ? '#ffd873' : '#ffa040', 0.4 + Math.random() * 0.3, -9, y - 2);
    }
  }

  smoke(x, y, z, hex = '#777777') {
    this.big.spawn(x, y, z, (Math.random() - 0.5) * 0.6, 1.6 + Math.random(), (Math.random() - 0.5) * 0.6,
      hex, 1.2 + Math.random() * 0.8, 1.5, y);
  }

  fire(x, y, z) {
    this.flames.spawn(x + (Math.random() - 0.5), y, z + (Math.random() - 0.5), 0, 2 + Math.random() * 1.5, 0,
      Math.random() < 0.5 ? '#ff8a2a' : '#ffcf4a', 0.35 + Math.random() * 0.3, 0, y);
  }

  // Cartoon dust when someone goes down (no gore); ground: floor height
  poof(x, y, z) {
    for (let k = 0; k < 10; k++) {
      const a = Math.random() * Math.PI * 2;
      this.spawn(x, y + 0.4, z, Math.cos(a) * 1.6, 1 + Math.random() * 2, Math.sin(a) * 1.6,
        '#d8d2c0', 0.5 + Math.random() * 0.3, -2, y + 0.05);
    }
  }

  explosion(x, y, z) {
    const palette = ['#ffdd55', '#ff8833', '#ff4422', '#333333'];
    for (let k = 0; k < 60; k++) {
      const a = Math.random() * Math.PI * 2;
      const s = 3 + Math.random() * 9;
      this.spawn(x, y + 0.6, z, Math.cos(a) * s, 3 + Math.random() * 8, Math.sin(a) * s,
        palette[k % 4], 0.6 + Math.random() * 0.8, -9, y + 0.05);
    }
    for (let k = 0; k < 40; k++) {
      const a = Math.random() * Math.PI * 2;
      const s = 1 + Math.random() * 4;
      const cloud = k < 20 ? this.flames : this.big;
      cloud.spawn(x, y + 1, z, Math.cos(a) * s, 2 + Math.random() * 5, Math.sin(a) * s,
        k < 20 ? palette[k % 3] : '#2a2a2a', 0.8 + Math.random() * 1.2, -1, y + 0.3);
    }
    const f = this.fireballs.find((b) => b.life <= 0) ?? this.fireballs[0];
    f.life = 0.7;
    f.mesh.position.set(x, y + 1.2, z);
    f.mesh.visible = true;
    this.flash.position.set(x, y + 2, z);
    this.flash.color.set('#ff9040');
    this.flash.intensity = 400;
    this.flashT = 0.3;
  }

  muzzle(x, y, z) {
    this.flash.position.set(x, y, z);
    this.flash.color.set('#ffe0a0');
    this.flash.intensity = 40;
    this.flashT = 0.05;
  }

  tracer(x0, y0, z0, x1, y1, z1) {
    const t = this.tracers.find((q) => q.life <= 0) ?? this.tracers[0];
    const a = t.line.geometry.attributes.position;
    a.setXYZ(0, x0, y0, z0);
    a.setXYZ(1, x1, y1, z1);
    a.needsUpdate = true;
    t.life = 0.09;
    t.line.material.opacity = 0.9;
  }

  update(dt) {
    this.tracks.update(dt);
    this.small.update(dt);
    this.big.update(dt);
    this.flames.update(dt);
    for (const f of this.fireballs) {
      if (f.life <= 0) continue;
      f.life -= dt;
      const t = 1 - f.life / 0.7; // 0 -> 1
      f.mesh.material.size = 3 + 10 * Math.sqrt(t);
      f.mesh.material.opacity = Math.max(0, 1 - t);
      f.mesh.material.color.setRGB(1, 0.75 - 0.45 * t, 0.3 - 0.25 * t);
      if (f.life <= 0) f.mesh.visible = false;
    }

    for (const t of this.tracers) {
      if (t.life <= 0) continue;
      t.life -= dt;
      t.line.material.opacity = Math.max(0, t.life / 0.09) * 0.9;
    }
    if (this.flashT > 0) {
      this.flashT -= dt;
      this.flash.intensity = this.flashT <= 0 ? 0 : this.flash.intensity * 0.8;
    }
  }
}
