import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

// Sun shafts ("god rays", the user 2026-10-23: like GTA): the sky seen near
// the sun, blurred along the lines to the sun's place on the screen, added
// over the picture: light beams between palms and buildings, toward the
// camera. From the depth of the main render (the sky: depth 1), at half the
// screen's size, then added; nothing when the sun is behind the camera or
// below the horizon. strength: game.graphics.shafts.strength.
const SAMPLES = 48;

const RaysShader = {
  uniforms: {
    tDepth: { value: null },
    sunUv: { value: new THREE.Vector2(0.5, 0.5) },
    aspect: { value: 1 },
    reach: { value: 0.35 },       // the sky taken around the sun (screen heights)
    decay: { value: 0.955 },
    span: { value: 0.75 },        // how far toward the sun a pixel looks (share of the way)
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDepth;
    uniform vec2 sunUv;
    uniform float aspect, reach, decay, span;
    varying vec2 vUv;
    float sky(vec2 uv) {
      if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return 0.0;
      float d = texture2D(tDepth, uv).x;
      vec2 o = (uv - sunUv) * vec2(aspect, 1.0);
      return step(0.99999, d) * (1.0 - smoothstep(0.0, reach, length(o)));
    }
    void main() {
      vec2 step_ = (sunUv - vUv) * span / float(${SAMPLES});
      vec2 uv = vUv;
      float w = 1.0, sum = 0.0, norm = 0.0;
      // (a little jitter: no banding)
      uv += step_ * fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
      for (int i = 0; i < ${SAMPLES}; i++) {
        sum += sky(uv) * w;
        norm += w;
        w *= decay;
        uv += step_;
      }
      gl_FragColor = vec4(vec3(sum / norm), 1.0);
    }`,
};

const AddShader = {
  uniforms: {
    tDiffuse: { value: null },
    tRays: { value: null },
    color: { value: new THREE.Color(1, 0.9, 0.75) },
    strength: { value: 0 },
  },
  vertexShader: RaysShader.vertexShader,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse, tRays;
    uniform vec3 color;
    uniform float strength;
    varying vec2 vUv;
    void main() {
      vec4 c = texture2D(tDiffuse, vUv);
      float r = texture2D(tRays, vUv).x;
      // (screen blend: never past white, the bright sky barely changed)
      vec3 add = color * r * strength;
      c.rgb += add * (1.0 / (1.0 + c.rgb));
      gl_FragColor = c;
    }`,
};

export class SunShaftsPass extends Pass {
  constructor(depthTexture, width, height) {
    super();
    this.rays = new THREE.WebGLRenderTarget(Math.max(1, width >> 1), Math.max(1, height >> 1), { type: THREE.HalfFloatType });
    this.raysQuad = new FullScreenQuad(new THREE.ShaderMaterial({ ...RaysShader, uniforms: THREE.UniformsUtils.clone(RaysShader.uniforms) }));
    this.raysQuad.material.uniforms.tDepth.value = depthTexture;
    this.addQuad = new FullScreenQuad(new THREE.ShaderMaterial({ ...AddShader, uniforms: THREE.UniformsUtils.clone(AddShader.uniforms) }));
    this.addQuad.material.uniforms.tRays.value = this.rays.texture;
    this.strength = 0.55;
    this.camera = null;
    this.sunDir = new THREE.Vector3(0, 1, 0);
    this.daylight = 1;
    this._p = new THREE.Vector3();
  }

  setSize(width, height) {
    this.rays.setSize(Math.max(1, width >> 1), Math.max(1, height >> 1));
    this.raysQuad.material.uniforms.aspect.value = width / height;
  }

  render(renderer, writeBuffer, readBuffer) {
    const cam = this.camera;
    // the sun's place on the screen; faded out as it leaves the screen, or the
    // camera turns away from it, or it sets
    const p = this._p.copy(this.sunDir).multiplyScalar(1000).add(cam.position);
    const facing = this.sunDir.dot(cam.getWorldDirection(new THREE.Vector3()));
    p.project(cam);
    const uv = new THREE.Vector2(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5);
    const off = Math.max(0, Math.max(Math.abs(p.x), Math.abs(p.y)) - 1);
    const k = this.strength * THREE.MathUtils.smoothstep(facing, 0.0, 0.35) * (1 - THREE.MathUtils.smoothstep(off, 0, 0.6))
      * THREE.MathUtils.smoothstep(this.sunDir.y, 0.0, 0.08) * this.daylight;
    const add = this.addQuad.material.uniforms;
    add.strength.value = k;
    add.tDiffuse.value = readBuffer.texture;
    if (k > 0.002) {
      this.raysQuad.material.uniforms.sunUv.value.copy(uv);
      renderer.setRenderTarget(this.rays);
      this.raysQuad.render(renderer);
    }
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.addQuad.render(renderer);
  }

  dispose() {
    this.rays.dispose();
    this.raysQuad.dispose();
    this.addQuad.dispose();
  }
}
