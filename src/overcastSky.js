import * as THREE from 'three';

// Sky: blue gradient (deep at the zenith, milky toward the horizon), the sun's
// disk and halo, warm horizon when the sun is low, and a layer of drifting
// cumulus clouds (domain-warped fractal noise) lit from the sun's side, grey
// underneath, with a bright rim near the sun, fading into the haze toward the
// horizon. cover 0 .. 1: scattered clouds .. overcast (rain, weather.js).
// Used for the background and, rendered into a cube, for the image-based
// lighting and reflections (graphics.js).

const vertexShader = /* glsl */ `
  varying vec3 vDir;
  void main() {
    vDir = normalize(position);
    vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    gl_Position = p.xyww; // on the far plane
  }`;

const fragmentShader = /* glsl */ `
  uniform vec3 zenith, horizon, sunColor, sunDir;
  uniform float cover, contrast, brightness, night, time;
  varying vec3 vDir;
  float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
  }
  float fbm(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int k = 0; k < 6; k++) { s += a * noise(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; }
    return s;
  }
  // cloud density at p (0 .. 1)
  float clouds(vec2 p, float threshold) {
    vec2 q = vec2(fbm(p * 0.6), fbm(p * 0.6 + vec2(5.2, 1.3)));
    float n = fbm(p + 1.4 * q);
    return smoothstep(threshold, threshold + 0.25, n);
  }
  void main() {
    vec3 dir = normalize(vDir);
    float h = max(dir.y, 0.0);
    float mu = dot(dir, sunDir);
    float sunUp = smoothstep(-0.05, 0.1, sunDir.y);
    float low = 1.0 - smoothstep(0.02, 0.4, sunDir.y);            // sunrise / sunset
    // sky: deep blue up high, a milky band along the horizon
    vec3 col = mix(horizon, zenith, pow(h, 0.5));
    col = mix(col, horizon * 1.12, exp(-h * 14.0) * 0.55);
    // low sun: warm glow along the horizon, strongest toward the sun
    vec3 warm = vec3(1.0, 0.56, 0.32);
    col = mix(col, horizon * warm * 1.5, low * sunUp * exp(-h * 5.0) * pow(0.5 + 0.5 * max(mu, 0.0), 4.0));
    // the sun's halo and disk (dimmed by the cloud cover)
    float clear = 1.0 - 0.7 * cover;
    col += sunColor * (pow(max(mu, 0.0), 10.0) * 0.3 + pow(max(mu, 0.0), 200.0) * 1.2) * clear * sunUp;
    col += sunColor * smoothstep(0.99955, 0.99975, mu) * 8.0 * clear * sunUp;
    // cloud layer seen in perspective (a plane above)
    if (dir.y > 0.0) {
      vec2 p = dir.xz / (dir.y + 0.1) * 0.8 + vec2(time * 0.006, time * 0.0035);
      float threshold = 0.6 - 0.42 * cover;
      float d = clouds(p, threshold);
      // light from the sun's side: density a little toward the sun
      vec2 toward = normalize(sunDir.xz + vec2(1e-4)) * 0.06;
      float lit = clamp(0.55 + (d - clouds(p + toward, threshold)) * 2.5, 0.0, 1.0);
      vec3 sunLit = mix(vec3(1.0), warm * 1.15, low) * sunColor * (0.9 + 0.5 * sunUp) * (1.0 - 0.45 * cover);
      vec3 shade = mix(horizon, zenith, 0.25) * mix(0.82, 0.6, cover);
      vec3 cloudCol = mix(shade, sunLit, lit);
      cloudCol *= 1.0 - contrast * 0.5 * smoothstep(0.7, 1.0, d) * cover;   // thick, dark cores
      // bright rims of the clouds in front of the sun
      cloudCol += sunColor * pow(max(mu, 0.0), 6.0) * (1.0 - d) * d * 3.0 * sunUp * clear;
      // far clouds thin out in the haze
      float far = smoothstep(0.0, 0.3, dir.y);
      cloudCol = mix(horizon * 1.05, cloudCol, far);
      col = mix(col, cloudCol, d * smoothstep(0.0, 0.06, dir.y) * 0.97);
    }
    // below the horizon: the haze
    col = mix(horizon * 0.92, col, smoothstep(-0.05, 0.02, dir.y));
    gl_FragColor = vec4(col * brightness * mix(1.0, 0.025, night), 1.0);
  }`;

export class OvercastSky extends THREE.Mesh {
  constructor() {
    const material = new THREE.ShaderMaterial({
      uniforms: {
        zenith: { value: new THREE.Color('#7f8a93') },
        horizon: { value: new THREE.Color('#c3c8cb') },
        sunColor: { value: new THREE.Color('#fff2dc') },
        sunDir: { value: new THREE.Vector3(0, 1, 0) },
        cover: { value: 0.8 },
        contrast: { value: 0.35 },
        brightness: { value: 1.0 },
        night: { value: 0 },
        time: { value: 0 },
      },
      vertexShader,
      fragmentShader,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
    });
    super(new THREE.SphereGeometry(1, 48, 24), material);
    this.frustumCulled = false;
    this.renderOrder = -1;
  }

  get uniforms() {
    return this.material.uniforms;
  }
}
