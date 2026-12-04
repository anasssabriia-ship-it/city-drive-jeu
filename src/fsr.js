import * as THREE from 'three';

// AMD FidelityFX Super Resolution 1.0 (spatial upscaling): the picture drawn
// smaller, then EASU (edge adaptive spatial upsampling: a 12-tap Lanczos-like
// filter steered along the local edges) brings it up to the screen's size and
// RCAS (robust contrast adaptive sharpening) restores the detail. A GLSL port
// of AMD's ffx_fsr1.h (MIT licence), after the Shadertoy port by goingdigital.

const QUAD = new THREE.PlaneGeometry(2, 2);
const VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const EASU = /* glsl */ `
  precision highp float;
  uniform sampler2D tInput;
  uniform vec2 inSize, outSize;
  varying vec2 vUv;
  vec3 tap(vec2 p) { return texture2D(tInput, (p + 0.5) / inSize).rgb; }
  float luma(vec3 c) { return c.g + 0.5 * (c.b + c.r); }
  void easuSet(inout vec2 dir, inout float len, vec2 pp, bool biS, bool biT, bool biU, bool biV,
               float lA, float lB, float lC, float lD, float lE) {
    float w = 0.0;
    if (biS) w = (1.0 - pp.x) * (1.0 - pp.y);
    if (biT) w = pp.x * (1.0 - pp.y);
    if (biU) w = (1.0 - pp.x) * pp.y;
    if (biV) w = pp.x * pp.y;
    float dc = lD - lC, cb = lC - lB;
    float lenX = max(abs(dc), abs(cb)); lenX = lenX > 0.0 ? 1.0 / lenX : 0.0;
    float dirX = lD - lB;
    dir.x += dirX * w;
    lenX = clamp(abs(dirX) * lenX, 0.0, 1.0); lenX *= lenX;
    len += lenX * w;
    float ec = lE - lC, ca = lC - lA;
    float lenY = max(abs(ec), abs(ca)); lenY = lenY > 0.0 ? 1.0 / lenY : 0.0;
    float dirY = lE - lA;
    dir.y += dirY * w;
    lenY = clamp(abs(dirY) * lenY, 0.0, 1.0); lenY *= lenY;
    len += lenY * w;
  }
  void easuTap(inout vec3 aC, inout float aW, vec2 off, vec2 dir, vec2 len, float lob, float clp, vec3 c) {
    vec2 v = vec2(dot(off, dir), dot(off, vec2(-dir.y, dir.x))) * len;
    float d2 = min(dot(v, v), clp);
    float wB = 0.4 * d2 - 1.0, wA = lob * d2 - 1.0;
    wB *= wB; wA *= wA;
    wB = 1.5625 * wB - 0.5625;
    float w = wB * wA;
    aC += c * w; aW += w;
  }
  void main() {
    vec2 pp = vUv * outSize * (inSize / outSize) - 0.5;
    vec2 fp = floor(pp); pp -= fp;
    vec3 b = tap(fp + vec2(0, -1)), c = tap(fp + vec2(1, -1));
    vec3 e = tap(fp + vec2(-1, 0)), f = tap(fp), g = tap(fp + vec2(1, 0)), h = tap(fp + vec2(2, 0));
    vec3 i = tap(fp + vec2(-1, 1)), j = tap(fp + vec2(0, 1)), k = tap(fp + vec2(1, 1)), l = tap(fp + vec2(2, 1));
    vec3 n = tap(fp + vec2(0, 2)), o = tap(fp + vec2(1, 2));
    float bL = luma(b), cL = luma(c), eL = luma(e), fL = luma(f), gL = luma(g), hL = luma(h);
    float iL = luma(i), jL = luma(j), kL = luma(k), lL = luma(l), nL = luma(n), oL = luma(o);
    vec2 dir = vec2(0.0); float len = 0.0;
    easuSet(dir, len, pp, true, false, false, false, bL, eL, fL, gL, jL);
    easuSet(dir, len, pp, false, true, false, false, cL, fL, gL, hL, kL);
    easuSet(dir, len, pp, false, false, true, false, fL, iL, jL, kL, nL);
    easuSet(dir, len, pp, false, false, false, true, gL, jL, kL, lL, oL);
    vec2 dir2 = dir * dir;
    float dirR = dir2.x + dir2.y;
    bool zro = dirR < 1.0 / 32768.0;
    dirR = inversesqrt(max(dirR, 1e-12));
    dirR = zro ? 1.0 : dirR;
    dir.x = zro ? 1.0 : dir.x;
    dir *= vec2(dirR);
    len = len * 0.5; len *= len;
    float stretch = dot(dir, dir) / max(abs(dir.x), abs(dir.y));
    vec2 len2 = vec2(1.0 + (stretch - 1.0) * len, 1.0 - 0.5 * len);
    float lob = 0.5 + ((1.0 / 4.0 - 0.04) - 0.5) * len;
    float clp = 1.0 / lob;
    vec3 min4 = min(min(f, g), min(j, k)), max4 = max(max(f, g), max(j, k));
    vec3 aC = vec3(0.0); float aW = 0.0;
    easuTap(aC, aW, vec2(0, -1) - pp, dir, len2, lob, clp, b);
    easuTap(aC, aW, vec2(1, -1) - pp, dir, len2, lob, clp, c);
    easuTap(aC, aW, vec2(-1, 1) - pp, dir, len2, lob, clp, i);
    easuTap(aC, aW, vec2(0, 1) - pp, dir, len2, lob, clp, j);
    easuTap(aC, aW, vec2(0, 0) - pp, dir, len2, lob, clp, f);
    easuTap(aC, aW, vec2(-1, 0) - pp, dir, len2, lob, clp, e);
    easuTap(aC, aW, vec2(1, 1) - pp, dir, len2, lob, clp, k);
    easuTap(aC, aW, vec2(2, 1) - pp, dir, len2, lob, clp, l);
    easuTap(aC, aW, vec2(2, 0) - pp, dir, len2, lob, clp, h);
    easuTap(aC, aW, vec2(1, 0) - pp, dir, len2, lob, clp, g);
    easuTap(aC, aW, vec2(1, 2) - pp, dir, len2, lob, clp, o);
    easuTap(aC, aW, vec2(0, 2) - pp, dir, len2, lob, clp, n);
    gl_FragColor = vec4(min(max4, max(min4, aC / aW)), 1.0);
  }`;

const RCAS = /* glsl */ `
  precision highp float;
  uniform sampler2D tInput;
  uniform vec2 outSize;
  uniform float sharpness;   // 0 = sharpest .. 2
  varying vec2 vUv;
  vec3 t(vec2 o) { return texture2D(tInput, vUv + o / outSize).rgb; }
  void main() {
    vec3 b = t(vec2(0, -1)), d = t(vec2(-1, 0)), e = t(vec2(0)), f = t(vec2(1, 0)), h = t(vec2(0, 1));
    vec3 mn4 = min(min(b, d), min(f, h)), mx4 = max(max(b, d), max(f, h));
    vec2 peakC = vec2(1.0, -4.0);
    vec3 hitMin = mn4 / (4.0 * mx4 + 1e-5);
    vec3 hitMax = (peakC.x - mx4) / (4.0 * mn4 + peakC.y);
    vec3 lobeRGB = max(-hitMin, hitMax);
    float lobe = max(-0.1875, min(max(lobeRGB.r, max(lobeRGB.g, lobeRGB.b)), 0.0)) * exp2(-sharpness);
    vec3 c = (lobe * (b + d + h + f) + e) / (4.0 * lobe + 1.0);
    gl_FragColor = vec4(c, 1.0);
  }`;

export class FSR {
  constructor(renderer) {
    this.renderer = renderer;
    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.easu = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: EASU, depthTest: false, depthWrite: false,
      uniforms: { tInput: { value: null }, inSize: { value: new THREE.Vector2() }, outSize: { value: new THREE.Vector2() } } });
    this.rcas = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: RCAS, depthTest: false, depthWrite: false,
      uniforms: { tInput: { value: null }, outSize: { value: new THREE.Vector2() }, sharpness: { value: 0.25 } } });
    this.quad = new THREE.Mesh(QUAD, this.easu);
    this.quad.frustumCulled = false;
    this.scene.add(this.quad);
    this.target = new THREE.WebGLRenderTarget(1, 1, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  }

  setSize(inW, inH, outW, outH) {
    this.easu.uniforms.inSize.value.set(inW, inH);
    this.easu.uniforms.outSize.value.set(outW, outH);
    this.rcas.uniforms.outSize.value.set(outW, outH);
    this.target.setSize(outW, outH);
  }

  // input: the small picture (a texture, sRGB values); out to the screen
  render(input) {
    const r = this.renderer;
    input.minFilter = input.magFilter = THREE.NearestFilter;
    this.easu.uniforms.tInput.value = input;
    this.quad.material = this.easu;
    r.setRenderTarget(this.target);
    r.render(this.scene, this.camera);
    this.rcas.uniforms.tInput.value = this.target.texture;
    this.quad.material = this.rcas;
    r.setRenderTarget(null);
    r.render(this.scene, this.camera);
  }
}
