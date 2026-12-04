import * as THREE from 'three';
import { waveNormals } from './proceduralTextures.js';

// Animated sea: a grid that follows the camera, displaced by the waves of
// « Animated Ocean Scene » (a seamless 27 m patch, baked frame by frame into
// assets/ocean/waves.png by tools/build_ocean_waves.py) repeated over the sea.
// Waves fade out near the coast and break into foam lines, using the
// distance-to-shore image made by tools/build_map.py
// (assets/map/shore.png: 1 gray level = 1 m, up to 255 m).
// Where a beach lies lower than the sea's level (the Ain Diab beach clubs,
// tools/build_corniche_ain_diab.py), the sea is let down there by a drop
// map (addDrop: metres over a rectangle, fading out offshore and along it).
// Where the land lies far below the sea (Anfa Place sunk 12 m, tools/touche_claude/
// anfa_place_enterre), no sea is drawn at all: a dry mask (addDry), its fragments discarded.

const SIZE = 2400;     // m, side of the grid
const SEGMENTS = 400;  // vertices 1 m apart near the camera, ~21 m at the edges
const DENSE = 1 / 6;   // share of the linear part in the vertex spacing
const LEVEL = -0.35;   // below the land (terrain at -0.02), so the coast hides it
// A second, turned and larger copy of the waves hides the repetition
const SECOND = { angle: 0.9, scale: 1.7, weight: 0.35, phase: 0.43 };

export class Ocean {
  // map: { url } of the city map (map.json + shore.png)
  constructor(scene, map) {
    this.uniforms = {
      uTime: { value: 0 },
      uShore: { value: null },
      uMapMin: { value: new THREE.Vector2() },
      uMapSize: { value: 1 },
      uLoadRadius: { value: 850 },
      // Inland area where the ground has a hole (underpass): no sea under it
      uHole: { value: new THREE.Vector4(0, 0, -1, -1) },
      uHole2: { value: new THREE.Vector4(0, 0, -1, -1) },
      uHole3: { value: new THREE.Vector4(0, 0, -1, -1) },
      // Sea let down locally (m): image over the rectangle (minX, minZ, sizeX, sizeZ), none at first
      uDrop: { value: Object.assign(new THREE.DataTexture(new Uint8Array(4), 1, 1), { needsUpdate: true }) },
      uDropBox: { value: new THREE.Vector4(0, 0, 1, 1) },
      uDropMax: { value: 0 },
      // No sea at all (white): image over the rectangle (minX, minZ, sizeX, sizeZ), none at first
      uDry: { value: Object.assign(new THREE.DataTexture(new Uint8Array(4), 1, 1), { needsUpdate: true }) },
      uDryBox: { value: new THREE.Vector4(0, 0, -1, -1) },
      uWaves: { value: null },
      uWaveFrames: { value: 1 },
      uWavePeriod: { value: 27 },
      uWaveFps: { value: 12 },
      uWaveSlope: { value: 1 },
      uWaveHeight: { value: 1 },
    };
    const ripples = waveNormals();
    ripples.wrapS = ripples.wrapT = THREE.RepeatWrapping;
    ripples.repeat.set(SIZE / 24, SIZE / 24);
    this.ripples = ripples;

    const material = new THREE.MeshStandardMaterial({
      color: '#1f5a66',
      roughness: 0.12,
      metalness: 0.05,
      normalMap: ripples,
      normalScale: new THREE.Vector2(0.35, 0.35),
    });
    material.onBeforeCompile = (shader) => this.patch(shader);
    material.customProgramCacheKey = () => 'ocean';

    const geometry = new THREE.PlaneGeometry(SIZE, SIZE, SEGMENTS, SEGMENTS).rotateX(-Math.PI / 2);
    // Denser near the middle: x = half * (a t + (1 - a) t^4), t = |x| / half
    const pos = geometry.attributes.position;
    const half = SIZE / 2;
    const warp = (v) => { const t = Math.abs(v) / half; return Math.sign(v) * half * (DENSE * t + (1 - DENSE) * t ** 4); };
    for (let i = 0; i < pos.count; i++) pos.setXYZ(i, warp(pos.getX(i)), 0, warp(pos.getZ(i)));
    this.mesh = new THREE.Mesh(geometry, material);
    this.mesh.position.y = LEVEL;
    this.mesh.frustumCulled = false;
    // Drawn after the city: its costly pixels under the land are skipped
    this.mesh.renderOrder = 1;
    this.mesh.receiveShadow = true;
    this.ready = this.load(map.url).then(() => scene.add(this.mesh));
  }

  async load(base) {
    const info = await (await fetch(base + 'map.json')).json();
    const shore = await new THREE.TextureLoader().loadAsync(base + 'shore.png');
    shore.flipY = false; // image rows go along +z
    shore.colorSpace = THREE.NoColorSpace;
    shore.wrapS = shore.wrapT = THREE.ClampToEdgeWrapping;
    shore.needsUpdate = true;
    this.uniforms.uShore.value = shore;
    this.uniforms.uMapMin.value.set(info.minX, info.minZ);
    this.uniforms.uMapSize.value = info.size;
    await this.loadWaves('assets/ocean/');
  }

  // Drop map { image, minX, minZ, sizeX, sizeZ, maxDrop } (json next to its image)
  async addDry(url) {
    const info = await (await fetch(url)).json();
    const tex = await new THREE.TextureLoader().loadAsync(url.replace(/[^/]*$/, '') + info.image);
    tex.flipY = false; // image rows go along +z
    tex.colorSpace = THREE.NoColorSpace;
    tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.minFilter = tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    tex.needsUpdate = true;
    this.uniforms.uDry.value = tex;
    this.uniforms.uDryBox.value.set(info.minX, info.minZ, info.sizeX, info.sizeZ);
  }

  async addDrop(url) {
    const info = await (await fetch(url)).json();
    const tex = await new THREE.TextureLoader().loadAsync(url.replace(/[^/]*$/, '') + info.image);
    tex.flipY = false; // image rows go along +z
    tex.colorSpace = THREE.NoColorSpace;
    tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.minFilter = tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    tex.needsUpdate = true;
    this.uniforms.uDrop.value = tex;
    this.uniforms.uDropBox.value.set(info.minX, info.minZ, info.sizeX, info.sizeZ);
    this.uniforms.uDropMax.value = info.maxDrop;
  }

  // Atlas of frames (R, G: slopes along x and z, B: height) → texture array
  async loadWaves(base) {
    const info = await (await fetch(base + 'waves.json')).json();
    const image = await new THREE.ImageLoader().loadAsync(base + 'waves.png');
    const canvas = document.createElement('canvas');
    canvas.width = image.width;
    canvas.height = image.height;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(image, 0, 0);
    const pixels = ctx.getImageData(0, 0, image.width, image.height).data;
    const { resolution: res, columns, frames } = info;
    const data = new Uint8Array(res * res * 4 * frames);
    for (let f = 0; f < frames; f++) {
      const x0 = (f % columns) * res;
      const y0 = Math.floor(f / columns) * res;
      for (let y = 0; y < res; y++) {
        const from = ((y0 + y) * image.width + x0) * 4;
        data.set(pixels.subarray(from, from + res * 4), (f * res + y) * res * 4);
      }
    }
    const waves = new THREE.DataArrayTexture(data, res, res, frames);
    waves.wrapS = waves.wrapT = THREE.RepeatWrapping;
    waves.magFilter = THREE.LinearFilter;
    waves.minFilter = THREE.LinearMipmapLinearFilter;
    waves.generateMipmaps = true;
    waves.colorSpace = THREE.NoColorSpace;
    waves.needsUpdate = true;
    const u = this.uniforms;
    u.uWaves.value = waves;
    u.uWaveFrames.value = frames;
    u.uWavePeriod.value = info.period;
    u.uWaveFps.value = info.fps;
    u.uWaveSlope.value = info.slope;
    u.uWaveHeight.value = info.height;
    // Moving the grid by whole patches leaves the surface unchanged
    this.snap = info.period;
  }

  update(time, cameraPosition) {
    this.uniforms.uTime.value = time;
    const p = this.mesh.position;
    const snap = this.snap ?? 27;
    p.x = Math.round(cameraPosition.x / snap) * snap;
    p.z = Math.round(cameraPosition.z / snap) * snap;
    // Ripples stay fixed in the world and drift slowly
    const cell = SIZE / this.ripples.repeat.x;
    this.ripples.offset.set(p.x / cell + time * 0.01, -p.z / cell + time * 0.006);
  }

  patch(shader) {
    Object.assign(shader.uniforms, this.uniforms);
    const waveCode = `
      uniform highp sampler2DArray uWaves;
      uniform float uTime;
      uniform float uWaveFrames;
      uniform float uWavePeriod;
      uniform float uWaveFps;
      uniform float uWaveSlope;
      uniform float uWaveHeight;
      // Slopes (x, z) and height of one copy of the waves at a point
      vec3 waveLayer(vec2 xz, float phase) {
        float f = mod(uTime * uWaveFps + phase * uWaveFrames, uWaveFrames);
        float f0 = floor(f);
        vec2 uv = xz / uWavePeriod;
        vec3 a = texture(uWaves, vec3(uv, f0)).rgb;
        vec3 b = texture(uWaves, vec3(uv, mod(f0 + 1.0, uWaveFrames))).rgb;
        vec3 s = mix(a, b, f - f0) * 2.0 - 1.0;
        return vec3(s.xy * uWaveSlope, s.z * uWaveHeight);
      }
      vec3 waves(vec2 xz) {
        const vec2 c = vec2(${Math.cos(SECOND.angle).toFixed(4)}, ${Math.sin(SECOND.angle).toFixed(4)});
        const float k = ${SECOND.scale.toFixed(2)};
        vec2 q = vec2(c.x * xz.x + c.y * xz.y, -c.y * xz.x + c.x * xz.y) / k;
        vec3 w = waveLayer(q, ${SECOND.phase.toFixed(2)});
        // Back to world axes; heights grow with the size so the steepness stays
        vec2 slope = vec2(c.x * w.x - c.y * w.y, c.y * w.x + c.x * w.y);
        return waveLayer(xz, 0.0) + ${SECOND.weight.toFixed(2)} * vec3(slope, w.z * k);
      }`;

    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
      uniform sampler2D uShore;
      uniform vec2 uMapMin;
      uniform float uMapSize;
      uniform sampler2D uDrop;
      uniform vec4 uDropBox;
      uniform float uDropMax;
      varying float vShore;
      varying float vCrest;
      varying vec3 vWorld;
      ${waveCode}`)
      .replace('#include <beginnormal_vertex>', `
      vec2 xz = (modelMatrix * vec4(position, 1.0)).xz;
      vShore = texture2D(uShore, (xz - uMapMin) / uMapSize).r * 255.0;
      // Big waves only offshore; calm water along the coast
      float calm = smoothstep(4.0, 90.0, vShore);
      vec3 w = waves(xz) * calm;
      // Let down where a beach lies low (the image's edges are 0)
      vec2 dropUv = clamp((xz - uDropBox.xy) / uDropBox.zw, 0.0, 1.0);
      vec3 offset = vec3(0.0, w.z - texture2D(uDrop, dropUv).r * uDropMax, 0.0);
      vCrest = w.z;
      vec3 objectNormal = normalize(vec3(-w.x, 1.0, -w.y));`)
      .replace('#include <begin_vertex>', `vec3 transformed = position + offset;`)
      .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
      vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;`);

    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
      uniform float uLoadRadius;
      uniform vec4 uHole;
      uniform vec4 uHole2;
      uniform vec4 uHole3;
      uniform sampler2D uDry;
      uniform vec4 uDryBox;
      varying float vShore;
      varying float vCrest;
      varying vec3 vWorld;
      float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) {
        vec2 i = floor(p), f = fract(p);
        vec2 u = f * f * (3.0 - 2.0 * f);
        return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
      }
      ${waveCode}`)
      // Surface normal per pixel from the wave slopes (finer than the grid)
      .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
      float calmF = smoothstep(4.0, 90.0, vShore);
      vec3 ws = waves(vWorld.xz) * calmF;
      normal = normalize((viewMatrix * vec4(-ws.x, 1.0, -ws.y, 0.0)).xyz);
      nonPerturbedNormal = normal;
      #ifdef USE_NORMALMAP_TANGENTSPACE
        tbn[2] = normal; // ripples on top of the waves
      #endif`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
      // Land far away (tiles not loaded): no sea drawn over it
      if (vShore < 1.0 && distance(vWorld.xz, cameraPosition.xz) > uLoadRadius) discard;
      if (vWorld.x > uHole.x && vWorld.x < uHole.z && vWorld.z > uHole.y && vWorld.z < uHole.w) discard;
      if (vWorld.x > uHole2.x && vWorld.x < uHole2.z && vWorld.z > uHole2.y && vWorld.z < uHole2.w) discard;
      if (vWorld.x > uHole3.x && vWorld.x < uHole3.z && vWorld.z > uHole3.y && vWorld.z < uHole3.w) discard;
      vec2 dryUv = (vWorld.xz - uDryBox.xy) / uDryBox.zw;
      if (uDryBox.z > 0.0 && all(greaterThan(dryUv, vec2(0.0))) && all(lessThan(dryUv, vec2(1.0))) && texture2D(uDry, dryUv).r > 0.5) discard;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      float n = noise(vWorld.xz * 0.15 + uTime * 0.1) * 0.6 + noise(vWorld.xz * 0.6 - uTime * 0.3) * 0.4;
      // Breaking waves: foam lines running toward the shore, denser near it
      float band = sin(vShore * 0.45 + uTime * 1.7 + n * 3.0);
      float surf = smoothstep(0.55, 1.0, band) * (1.0 - smoothstep(4.0, 45.0, vShore));
      float edge = 1.0 - smoothstep(0.0, 5.0 + n * 4.0, vShore);
      // Whitecaps on the highest crests
      float caps = smoothstep(0.95, 1.1, vCrest + n * 0.15) * smoothstep(0.62, 0.8, noise(vWorld.xz * 0.9 + uTime * 0.2)) * smoothstep(60.0, 120.0, vShore);
      float foam = clamp(max(max(surf * (0.35 + n * 0.55), edge), caps * 0.7), 0.0, 1.0);
      // Shallower water is lighter and greener
      diffuseColor.rgb = mix(vec3(0.19, 0.48, 0.47), diffuseColor.rgb, smoothstep(0.0, 60.0, vShore));
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.95, 0.97, 0.98), foam);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
      roughnessFactor = mix(roughnessFactor, 0.85, foam);`);
  }
}
