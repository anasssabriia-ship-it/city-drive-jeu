import * as THREE from 'three';
import { FX } from './surfaceFx.js';

const DAMP = 0;   // ground wetness in dry weather

// Weather, after REDRIVER2's debris.c (DoWeather, DoLightning, DoThunder;
// MIT, Copyright (c) 2020 SoapyMan, OpenDriver2): clear, rain or storm,
// changing now and then. Rain falls around the camera (streaks moved by the
// GPU), splashes on the ground, makes the sky overcast, the ground wet
// (glossier and darker, so it reflects the sky) and the roads slippery.
// Storms add lightning, then thunder a few seconds later.

const DROPS = 7000;
const BOX = 50;           // m around the camera (x, z)
const HEIGHT = 30;        // m
const FALL = 18;          // m/s
const KINDS = [
  { name: 'clear', rain: 0, weight: 5 },
  // just after the rain: no drops, the ground soaked and the sky still grey,
  // drying slowly
  { name: 'after', rain: 0, weight: 2, wet: 1 },
  { name: 'rain', rain: 0.7, weight: 2 },
  { name: 'storm', rain: 1, weight: 1 },
];
const SPELL = [180, 480]; // s a weather lasts
const WET_GRIP = 0.75;    // tire grip on soaked roads

const vertexShader = /* glsl */ `
  attribute vec3 offset;
  attribute float tip;
  uniform float time;
  uniform vec3 center;
  uniform vec2 wind;
  void main() {
    // Fixed in the world, wrapped around the camera
    vec3 p;
    p.x = center.x + mod(offset.x + wind.x * time - center.x, ${BOX.toFixed(1)}) - ${(BOX / 2).toFixed(1)};
    p.z = center.z + mod(offset.z + wind.y * time - center.z, ${BOX.toFixed(1)}) - ${(BOX / 2).toFixed(1)};
    p.y = center.y + mod(offset.y - ${FALL.toFixed(1)} * time - center.y, ${HEIGHT.toFixed(1)}) - ${(HEIGHT / 3).toFixed(1)};
    // Streak: the upper end trails along the motion
    p -= vec3(wind.x, -${FALL.toFixed(1)}, wind.y) * 0.035 * tip;
    gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
  }`;
const fragmentShader = /* glsl */ `
  uniform vec3 color;
  uniform float opacity;
  void main() { gl_FragColor = vec4(color, opacity); }`;

export class Weather {
  constructor(scene, world, graphics, audio, effects) {
    this.scene = scene;
    this.world = world;
    this.graphics = graphics;
    this.audio = audio;
    this.effects = effects;
    this.kind = KINDS[0];
    this.spellT = SPELL[0] + Math.random() * (SPELL[1] - SPELL[0]);
    this.rain = 0;   // current amount, eases toward the kind's
    this.wet = 0;    // ground wetness, follows the rain slowly
    this.time = 0;
    this.boltT = 10;
    this.flash = 0;
    this.thunderT = -1;
    this.wetApplied = -1;
    this.wetScanT = 0;
    this.onChange = null; // (name) => void

    const offsets = new Float32Array(DROPS * 2 * 3);
    const tips = new Float32Array(DROPS * 2);
    for (let i = 0; i < DROPS; i++) {
      const x = Math.random() * BOX * 10;
      const y = Math.random() * HEIGHT * 10;
      const z = Math.random() * BOX * 10;
      offsets.set([x, y, z, x, y, z], i * 6);
      tips[i * 2 + 1] = 1;
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(DROPS * 2 * 3), 3));
    geometry.setAttribute('offset', new THREE.BufferAttribute(offsets, 3));
    geometry.setAttribute('tip', new THREE.BufferAttribute(tips, 1));
    this.uniforms = {
      time: { value: 0 },
      center: { value: new THREE.Vector3() },
      wind: { value: new THREE.Vector2(2.5, 1) },
      color: { value: new THREE.Color('#b9c3cf') },
      opacity: { value: 0 },
    };
    this.lines = new THREE.LineSegments(geometry, new THREE.ShaderMaterial({
      vertexShader, fragmentShader, uniforms: this.uniforms, transparent: true, depthWrite: false,
    }));
    this.lines.frustumCulled = false;
    this.lines.visible = false;
    scene.add(this.lines);
  }

  // name: 'clear' | 'rain' | 'storm'
  set(name) {
    this.kind = KINDS.find((k) => k.name === name) ?? KINDS[0];
    if (this.kind.wet) this.wet = Math.max(this.wet, this.kind.wet);
    this.spellT = SPELL[0] + Math.random() * (SPELL[1] - SPELL[0]);
    this.onChange?.(this.kind.name);
  }

  pick() {
    let r = Math.random() * KINDS.reduce((s, k) => s + k.weight, 0);
    for (const k of KINDS) if ((r -= k.weight) <= 0) return k.name;
    return 'clear';
  }

  // camera: where the rain falls around; cars: their grip follows the wetness
  update(dt, camera, cars) {
    this.time += dt;
    this.spellT -= dt;
    if (this.spellT <= 0) this.set(this.pick());
    const target = this.kind.rain;
    this.rain += Math.sign(target - this.rain) * Math.min(Math.abs(target - this.rain), dt / 20);
    // Wet in a minute of rain, dry in three
    // dries in 6 minutes once the rain stops
    this.wet = THREE.MathUtils.clamp(this.wet + (this.rain > 0.1 ? dt / 60 : -dt / 360), 0, 1);
    // Ground shader (surfaceFx.js): damp when dry, soaked in the rain
    FX.uniforms.uWet.value = DAMP + (1 - DAMP) * this.wet;

    const u = this.uniforms;
    u.time.value = this.time;
    u.center.value.copy(camera.position);
    u.opacity.value = 0.35 * Math.min(1, this.rain * 1.4);
    this.lines.visible = this.rain > 0.01;
    this.lines.geometry.setDrawRange(0, Math.floor(DROPS * this.rain) * 2);
    this.audio.rain(this.rain);
    // the sky stays grey while the ground is wet, clearing as it dries
    this.graphics.cloud = Math.min(1, Math.max(this.rain * 1.3, this.wet * 0.7));

    // Splashes on the ground near the camera
    for (let k = 0; k < Math.floor(this.rain * 5); k++) {
      const x = camera.position.x + (Math.random() - 0.5) * 40;
      const z = camera.position.z + (Math.random() - 0.5) * 40;
      if (Math.hypot(x - camera.position.x, z - camera.position.z) < 6) continue; // not in the face
      const y = this.world.groundHeight(x, camera.position.y + 2, z, 5);
      if (Number.isFinite(y)) this.effects.spawn(x, y + 0.03, z, 0, 0.8, 0, '#9aa4ae', 0.08, -9, y);
    }

    // Lightning (storms), thunder after a delay
    this.flash = Math.max(0, this.flash - dt * 6);
    if (this.kind.name === 'storm' && this.rain > 0.6) {
      this.boltT -= dt;
      if (this.boltT <= 0) {
        this.boltT = 8 + Math.random() * 14;
        this.flash = 1;
        this.flash2 = 0.12; // a second flicker
        this.thunderT = 0.8 + Math.random() * 3;
        this.thunderVol = 1.2 - this.thunderT / 4;
      }
    }
    if (this.flash2 > 0) {
      this.flash2 -= dt;
      if (this.flash2 <= 0) this.flash = Math.max(this.flash, 0.7);
    }
    if (this.thunderT > 0) {
      this.thunderT -= dt;
      if (this.thunderT <= 0) this.audio.thunder(this.thunderVol);
    }
    this.graphics.flash = this.flash;

    for (const c of cars) c.gripScale = 1 - (1 - WET_GRIP) * this.wet;
    this.applyWetness(dt);
  }

  // Wet ground: lower roughness, a bit darker. Materials keep their dry
  // values; new city tiles get picked up by the periodic rescan.
  applyWetness(dt) {
    this.wetScanT -= dt;
    const changed = Math.abs(this.wet - this.wetApplied) > 0.04;
    if (!changed && this.wetScanT > 0) return;
    if (this.wet === 0 && this.wetApplied === 0 && this.wetScanT > 0) return;
    this.wetScanT = 5;
    this.wetApplied = this.wet;
    const w = this.wet;
    const seen = new Set();
    this.scene.traverse((o) => {
      if (!o.isMesh || o === this.lines) return;
      for (const m of [].concat(o.material)) {
        // Not glass, foliage (cut-out leaves) or the like
        if (!m?.isMeshStandardMaterial || seen.has(m) || m.transparent || m.alphaTest > 0 || m.alphaMap) continue;
        seen.add(m);
        const d = (m.userData.dry ??= { roughness: m.roughness, color: m.color.clone() });
        // Only rough, outdoor-looking surfaces get the wet sheen
        if (d.roughness < 0.5) continue;
        m.roughness = d.roughness * (1 - 0.6 * w);
        m.color.copy(d.color).multiplyScalar(1 - 0.25 * w);
      }
    });
  }
}
