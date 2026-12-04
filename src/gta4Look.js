import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { LUT_GLSL, lutUniforms } from './colorLut.js';

// Rendu « GTA IV » (2026-11-05, l'utilisateur : une image un peu floue qui fait plus réel, pour moins cher).
// Deux passes remplacent bloom (UnrealBloom), sortie (OutputPass), étalonnage et SMAA :
//  - SoftBloomPass : l'image réduite 1/2 -> 1/4 -> 1/8 -> 1/16 puis remontée (filtre « dual Kawase ») ;
//    le niveau 1/4 sert au flou du lointain, la remontée large au halo. Tout en petites images : peu coûteux.
//  - UberPass : une seule passe plein écran : flou doux de l'image et des contours (au lieu du SMAA, comme le
//    flou d'image de GTA IV), flou du lointain d'après la profondeur, halo large, tons ACES + sRGB (ce que
//    faisait OutputPass), étalonnage (débouchage des ombres, ombres froides / lumières chaudes, contraste,
//    saturation, lointain délavé), vignette, grain.

const VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const DOWN = new THREE.ShaderMaterial({
  uniforms: { tex: { value: null }, texel: { value: new THREE.Vector2() } },
  vertexShader: VERT,
  fragmentShader: /* glsl */ `
    uniform sampler2D tex; uniform vec2 texel; varying vec2 vUv;
    vec3 s(vec2 o) { return min(texture2D(tex, vUv + o * texel).rgb, vec3(40.0)); }
    void main() {
      vec3 c = s(vec2(0.0)) * 4.0 + s(vec2(-1.0, -1.0)) + s(vec2(1.0, -1.0)) + s(vec2(-1.0, 1.0)) + s(vec2(1.0, 1.0));
      gl_FragColor = vec4(c / 8.0, 1.0);
    }`,
  depthTest: false, depthWrite: false,
});
const UP = new THREE.ShaderMaterial({
  uniforms: { tex: { value: null }, texel: { value: new THREE.Vector2() } },
  vertexShader: VERT,
  fragmentShader: /* glsl */ `
    uniform sampler2D tex; uniform vec2 texel; varying vec2 vUv;
    vec3 s(vec2 o) { return texture2D(tex, vUv + o * texel).rgb; }
    void main() {
      vec3 c = s(vec2(-2.0, 0.0)) + s(vec2(2.0, 0.0)) + s(vec2(0.0, -2.0)) + s(vec2(0.0, 2.0))
             + (s(vec2(-1.0, -1.0)) + s(vec2(1.0, -1.0)) + s(vec2(-1.0, 1.0)) + s(vec2(1.0, 1.0))) * 2.0;
      gl_FragColor = vec4(c / 12.0, 1.0);
    }`,
  depthTest: false, depthWrite: false,
});

// Luminance moyenne (moyenne log sur 8 x 8 points du niveau 1/16), puis adaptation de l'œil vers elle
const LUM = new THREE.ShaderMaterial({
  uniforms: { tex: { value: null } },
  vertexShader: VERT,
  fragmentShader: /* glsl */ `
    uniform sampler2D tex; varying vec2 vUv;
    void main() {
      float s = 0.0;
      for (int i = 0; i < 8; i++) for (int j = 0; j < 8; j++) {
        vec3 c = texture2D(tex, (vec2(float(i), float(j)) + 0.5) / 8.0).rgb;
        s += log(max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 1e-4));
      }
      gl_FragColor = vec4(exp(s / 64.0), 0.0, 0.0, 1.0);
    }`,
  depthTest: false, depthWrite: false,
});
const ADAPT = new THREE.ShaderMaterial({
  uniforms: { now: { value: null }, prev: { value: null }, dt: { value: 0.016 }, up: { value: 1.2 }, down: { value: 0.6 }, reset: { value: 1 } },
  vertexShader: VERT,
  fragmentShader: /* glsl */ `
    uniform sampler2D now, prev; uniform float dt, up, down, reset; varying vec2 vUv;
    void main() {
      float n = texture2D(now, vec2(0.5)).r, p = texture2D(prev, vec2(0.5)).r;
      float rate = n > p ? up : down;      // vers le clair plus vite que vers le sombre
      float a = reset > 0.5 ? n : p + (n - p) * (1.0 - exp(-dt * rate));
      gl_FragColor = vec4(a, 0.0, 0.0, 1.0);
    }`,
  depthTest: false, depthWrite: false,
});

export class SoftBloomPass extends Pass {
  constructor(width, height) {
    super();
    this.needsSwap = false;
    const rt = () => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.down = [rt(), rt(), rt(), rt()];   // 1/2, 1/4, 1/8, 1/16
    this.up = [rt(), rt()];                 // 1/8, 1/4
    const one = () => new THREE.WebGLRenderTarget(1, 1, { type: THREE.FloatType, depthBuffer: false });
    this.lumNow = one(); this.adapt = [one(), one()];
    this.reset = true; this.last = 0;
    this.quad = new FullScreenQuad();
    this.setSize(width, height);
  }
  get dof() { return this.down[1].texture; }
  get wide() { return this.up[1].texture; }
  get adapted() { return this.adapt[0].texture; }
  setSize(w, h) {
    this.down.forEach((t, i) => t.setSize(Math.max(1, w >> (i + 1)), Math.max(1, h >> (i + 1))));
    this.up[0].setSize(Math.max(1, w >> 3), Math.max(1, h >> 3));
    this.up[1].setSize(Math.max(1, w >> 2), Math.max(1, h >> 2));
  }
  blit(renderer, mat, src, srcW, srcH, dst) {
    mat.uniforms.tex.value = src;
    mat.uniforms.texel.value.set(0.5 / srcW, 0.5 / srcH);
    this.quad.material = mat;
    renderer.setRenderTarget(dst);
    this.quad.render(renderer);
  }
  render(renderer, writeBuffer, readBuffer) {
    let src = readBuffer.texture, w = readBuffer.width, h = readBuffer.height;
    for (const t of this.down) { this.blit(renderer, DOWN, src, w, h, t); src = t.texture; w = t.width; h = t.height; }
    this.blit(renderer, UP, src, w, h, this.up[0]);
    this.blit(renderer, UP, this.up[0].texture, this.up[0].width, this.up[0].height, this.up[1]);
    // œil : luminance moyenne puis adaptation (ping-pong de deux images 1 x 1)
    const now = performance.now() / 1000, dt = this.last ? Math.min(0.25, now - this.last) : 0.016; this.last = now;
    LUM.uniforms.tex.value = this.down[3].texture; this.quad.material = LUM;
    renderer.setRenderTarget(this.lumNow); this.quad.render(renderer);
    const A = ADAPT.uniforms; A.now.value = this.lumNow.texture; A.prev.value = this.adapt[0].texture;
    A.dt.value = dt; A.reset.value = this.reset ? 1 : 0; this.reset = false;
    this.quad.material = ADAPT; renderer.setRenderTarget(this.adapt[1]); this.quad.render(renderer);
    this.adapt.reverse();
  }
  // luminance adaptée actuelle (lecture GPU -> CPU, pour régler adaptRef)
  readAdapted(renderer) { const b = new Float32Array(4); renderer.readRenderTargetPixels(this.adapt[0], 0, 0, 1, 1, b); return b[0]; }
  dispose() { [...this.down, ...this.up, this.lumNow, ...this.adapt].forEach((t) => t.dispose()); this.quad.dispose(); }
}

export class UberPass extends Pass {
  constructor(depthTexture, bloomPass) {
    super();
    this.bloomPass = bloomPass;
    this.camera = null;
    this.uniforms = {
      tDiffuse: { value: null }, tDof: { value: null }, tWide: { value: null }, tDepth: { value: depthTexture },
      texel: { value: new THREE.Vector2() }, cameraNear: { value: 0.1 }, cameraFar: { value: 5000 },
      exposure: { value: 1 }, time: { value: 0 },
      soft: { value: 0.22 }, edgeSoft: { value: 0.55 },
      dofNear: { value: 120 }, dofFar: { value: 700 }, dofAmount: { value: 0.6 },
      bloom: { value: 0.35 }, bloomThreshold: { value: 0.9 },
      tAdapt: { value: null }, adaptRef: { value: 0.25 }, adaptStrength: { value: 0.5 }, adaptMin: { value: 0.8 }, adaptMax: { value: 1.5 },
      invViewProj: { value: new THREE.Matrix4() }, prevViewProj: { value: new THREE.Matrix4() },
      motionBlur: { value: 0.6 }, motionMax: { value: 0.03 }, motionNear: { value: 9 }, motionFar: { value: 22 },
      lift: { value: new THREE.Vector3(0.03, 0.03, 0.035) }, farDesat: { value: 0.25 },
      contrast: { value: 1.05 }, saturation: { value: 0.95 },
      warm: { value: new THREE.Vector3(1.06, 1.0, 0.9) }, cool: { value: new THREE.Vector3(0.96, 1.0, 1.04) },
      vignette: { value: 0.25 }, grain: { value: 0.015 },
      ...lutUniforms(),
    };
    this.material = new THREE.ShaderMaterial({
      uniforms: this.uniforms, vertexShader: VERT, depthTest: false, depthWrite: false,
      fragmentShader: /* glsl */ `
        uniform sampler2D tDiffuse, tDof, tWide, tDepth, tAdapt;
        uniform float adaptRef, adaptStrength, adaptMin, adaptMax, motionBlur, motionMax, motionNear, motionFar;
        uniform mat4 invViewProj, prevViewProj;
        uniform vec2 texel; uniform float cameraNear, cameraFar, exposure, time;
        uniform float soft, edgeSoft, dofNear, dofFar, dofAmount, bloom, bloomThreshold, farDesat;
        uniform float contrast, saturation, vignette, grain;
        uniform vec3 lift, warm, cool;
        varying vec2 vUv;
        ${LUT_GLSL}
        float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
        vec3 tex(vec2 uv) { return min(texture2D(tDiffuse, uv).rgb, vec3(64.0)); }
        vec3 gta4Fit(vec3 v) { vec3 a = v * (v + 0.0245786) - 0.000090537; vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081; return a / b; }
        vec3 gta4Aces(vec3 color) {
          const mat3 I = mat3(vec3(0.59719, 0.07600, 0.02840), vec3(0.35458, 0.90834, 0.13383), vec3(0.04823, 0.01566, 0.83777));
          const mat3 O = mat3(vec3(1.60475, -0.10208, -0.00327), vec3(-0.53108, 1.10813, -0.07276), vec3(-0.07367, -0.00605, 1.07602));
          color *= exposure / 0.6;
          return clamp(O * gta4Fit(I * color), 0.0, 1.0);
        }
        vec3 srgb(vec3 c) { return mix(pow(c, vec3(1.0 / 2.4)) * 1.055 - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308)))); }
        float rand(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main() {
          vec2 uv = vUv;
          vec3 c = tex(uv);
          float z = texture2D(tDepth, uv).x;
          float dist = z >= 1.0 ? 1e6 : (cameraNear * cameraFar) / (cameraFar - z * (cameraFar - cameraNear));
          // flou de mouvement de la caméra : position du pixel à l'image précédente (monde supposé fixe) ;
          // pas sur le premier plan (joueur, voiture suivie par la caméra)
          vec4 wp = invViewProj * vec4(uv * 2.0 - 1.0, min(z, 0.99999) * 2.0 - 1.0, 1.0); wp /= wp.w;
          vec4 pp = prevViewProj * wp; vec2 puv = pp.xy / pp.w * 0.5 + 0.5;
          vec2 vel = (uv - puv) * motionBlur * smoothstep(motionNear, motionFar, dist);
          float vl = length(vel); if (vl > motionMax) vel *= motionMax / vl;
          bool moving = length(vel / texel) > 1.5;
          if (moving) {
            vec3 m = vec3(0.0);
            for (int i = 0; i < 8; i++) m += tex(uv - vel * (float(i) / 7.0 - 0.5));
            c = m / 8.0;
          }
          // flou doux : 4 prises en diagonale à 0,75 px (chacune moyenne 4 pixels), plus fort sur les contours
          vec3 a = tex(uv + texel * vec2(-0.75, -0.75)), b = tex(uv + texel * vec2(0.75, -0.75));
          vec3 d = tex(uv + texel * vec2(-0.75, 0.75)), e = tex(uv + texel * vec2(0.75, 0.75));
          vec4 L = vec4(lum(a), lum(b), lum(d), lum(e)); L = L / (1.0 + L);
          float lc = lum(c) / (1.0 + lum(c));
          float lo = min(lc, min(min(L.x, L.y), min(L.z, L.w))), hi = max(lc, max(max(L.x, L.y), max(L.z, L.w)));
          float edge = smoothstep(0.03, 0.18, hi - lo);
          if (!moving) c = mix(c, (a + b + d + e) * 0.25, clamp(soft + edgeSoft * edge, 0.0, 0.85));
          // lointain flou et délavé
          float far = smoothstep(dofNear, dofFar, dist);
          c = mix(c, texture2D(tDof, uv).rgb, far * dofAmount);
          // halo large (seuil doux)
          vec3 w = texture2D(tWide, uv).rgb;
          c += w * smoothstep(bloomThreshold * 0.5, bloomThreshold * 1.5, lum(w)) * bloom;
          // adaptation de l'œil (1 = luminance de référence adaptRef : couleurs du réglage inchangées)
          float ad = texture2D(tAdapt, vec2(0.5)).r;
          c *= clamp(pow(adaptRef / max(ad, 1e-4), adaptStrength), adaptMin, adaptMax);
          // tons + sRGB
          c = srgb(gta4Aces(c));
          // étalonnage
          c = c * (1.0 - lift) + lift;
          float l = lum(c);
          c *= mix(mix(cool, warm, smoothstep(0.15, 0.6, l)), vec3(1.0), smoothstep(0.75, 0.97, l));
          c = (c - 0.5) * contrast + 0.5;
          l = lum(c);
          c = mix(vec3(l), c, saturation * (1.0 - farDesat * far * (z >= 1.0 ? 0.2 : 1.0)));   // (le ciel garde sa couleur)
          vec2 v = uv - 0.5;
          c *= 1.0 - vignette * smoothstep(0.25, 0.85, dot(v, v) * 2.2);
          float g = rand(gl_FragCoord.xy + fract(time * 7.13) * 91.7) - 0.5;
          c += g * grain * (1.0 - abs(l * 2.0 - 1.0) * 0.6);
          gl_FragColor = vec4(applyLut(clamp(c, 0.0, 1.0)), 1.0);
        }`,
    });
    this.quad = new FullScreenQuad(this.material);
  }
  setSize(w, h) {
    this.uniforms.texel.value.set(1 / w, 1 / h);
    this.target?.setSize(w, h);
  }
  render(renderer, writeBuffer, readBuffer) {
    const u = this.uniforms;
    u.tDiffuse.value = readBuffer.texture;
    u.tDof.value = this.bloomPass.dof;
    u.tWide.value = this.bloomPass.wide;
    u.tAdapt.value = this.bloomPass.adapted;
    if (this.camera) {
      const cam = this.camera; cam.updateMatrixWorld();
      const vp = this._vp ?? (this._vp = new THREE.Matrix4());
      vp.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
      // saut de caméra (téléportation, changement de vue) : pas de flou
      const pos = cam.getWorldPosition(this._p ?? (this._p = new THREE.Vector3()));
      const jump = !this._prevPos || this._prevPos.distanceTo(pos) > 15;
      u.prevViewProj.value.copy(jump ? vp : (this._prevVP ?? vp));
      u.invViewProj.value.copy(vp).invert();
      (this._prevVP ?? (this._prevVP = new THREE.Matrix4())).copy(vp);
      (this._prevPos ?? (this._prevPos = new THREE.Vector3())).copy(pos);
    }
    u.exposure.value = renderer.toneMappingExposure;
    if (this.camera) { u.cameraNear.value = this.camera.near; u.cameraFar.value = this.camera.far; }
    // Pas à l'écran (FSR, graphics.render) : dans un tampon à soi, SANS carte de profondeur. Les tampons du
    // post-traitement portent la profondeur que cette passe lit (flou du lointain) : y dessiner = lire et écrire
    // la même texture, WebGL refuse le dessin (image noire en FSR, 2026-11-07).
    if (!this.renderToScreen && !this.target) {
      this.target = new THREE.WebGLRenderTarget(writeBuffer.width, writeBuffer.height, { type: THREE.HalfFloatType, depthBuffer: false });
    }
    this.output = this.renderToScreen ? null : this.target;
    renderer.setRenderTarget(this.output);
    this.quad.render(renderer);
  }
  dispose() { this.material.dispose(); this.quad.dispose(); this.target?.dispose(); }
}
