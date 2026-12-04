import * as THREE from 'three';

// Weathering added to the city's materials, computed from the world position
// (no extra textures):
//   wetGround: damp, darker asphalt with cracks here and there and puddles
//              (glossy: they mirror the overcast sky), small bumps elsewhere;
//              Each kind of ground has its own wear (see GROUNDS): asphalt
//              (repairs, cracks, no visible repetition of its texture),
//              bricks and slabs (each one a little different, some cracked
//              or replaced), plain (tint only);
//   grime:     dirt splashed at the foot of the walls, vertical streaks from
//              the rain, blotches, a greyish tint;
//   vary:      with grime or roofWear, on meshes with an `fxSeed` attribute
//              (one value per building, see retexture.js): each building
//              gets its own tint, dirt and roughness.
// FX.uniforms are shared: the weather can make the ground wetter.

export const FX = {
  uniforms: {
    uWet: { value: 0 },          // 0 dry .. 1 soaked (dry by default; the rain adds)
    uPuddles: { value: 0.55 },   // share of the ground under water when soaked
    uGrime: { value: 0.4 },
    uDesat: { value: 0.15 },      // ground and walls greyer
    uRoomLight: { value: 0.45 },  // the rooms behind the windows (interiorGlass): dim by day, lit at night
    uRoomNight: { value: 0 },     // 0 day .. 1 night: some rooms dark
  },
};

const NOISE = /* glsl */ `
  varying vec3 vFxWorld;
  varying vec3 vFxNormal;
  uniform float uWet, uPuddles, uGrime, uDesat, uRoomLight, uRoomNight;
  float fxHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float fxNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(fxHash(i), fxHash(i + vec2(1, 0)), u.x), mix(fxHash(i + vec2(0, 1)), fxHash(i + vec2(1, 1)), u.x), u.y);
  }
  float fxFbm(vec2 p) {   // 3 octaves: enough at street scale, cheap
    float s = 0.0, a = 0.5;
    for (int k = 0; k < 3; k++) { s += a * fxNoise(p); p *= 2.07; a *= 0.5; }
    return s / 0.875;
  }
`;

function patchVertex(shader, vary) {
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', '#include <common>\nvarying vec3 vFxWorld;\nvarying vec3 vFxNormal;'
      + (vary ? '\nattribute float fxSeed;\nvarying float vFxSeed;' : ''))
    .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
      vFxWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
      vFxNormal = normalize(mat3(modelMatrix) * objectNormal);${vary ? '\nvFxSeed = fxSeed;' : ''}`);
}

// Per building variation (vary): tint, dirt and roughness from its seed
const VARY = /* glsl */ `
  varying float vFxSeed;
  vec3 fxSeedTint() {
    float a = fract(vFxSeed * 7.13), b = fract(vFxSeed * 13.71), c = fract(vFxSeed * 3.37);
    // brightness +-7 %, a slight warm / cool shift, never a new color
    return vec3(1.0) * (0.93 + 0.14 * a) * mix(vec3(0.97, 0.99, 1.03), vec3(1.03, 1.0, 0.95), b) * (0.98 + 0.04 * c);
  }
`;

// Debug: ?off=fx in the page address leaves the materials as they were
const OFF = new URLSearchParams(globalThis.location?.search ?? '').get('off')?.split(',') ?? [];

function apply(material, key, fragment, vary = false) {
  if (OFF.includes('fx')) return;
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    Object.assign(shader.uniforms, FX.uniforms);
    patchVertex(shader, vary);
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\n' + NOISE + (vary ? VARY : ''));
    fragment(shader);
  };
  const cacheKey = material.customProgramCacheKey?.bind(material);
  material.customProgramCacheKey = () => (cacheKey ? cacheKey() : '') + key;
  material.needsUpdate = true;
}

// Wear of each kind of ground, in the texture's own grid where it has one
// (uv = vMapUv: retexture.js maps floors from above in world meters / size)
const GROUNDS = {
  // Smooth surfaces (the road model's asphalt, sidewalks): only the rain's
  // dampness and puddles, no cracks nor bumps
  smooth: { map: 'fxCrackMask = 0.0; fxBump = 0.0;', rough: '' },
  // Continuous asphalt: all visible detail is evaluated from world position.
  // Lane coordinates interpolated across the coarse junction triangles can
  // collapse and stretch an oil spot or a 70 cm cover into a dark triangle.
  // A shared world field keeps the grain, stains, covers and rain continuous
  // across bends, junctions and independently loaded tiles.
  streetWorld: {
    map: `
      fxCrackMask = 0.0; fxBump = 0.0;
      vec2 cell = floor(gp / 24.0);
      vec2 center = (cell + vec2(0.2) + 0.6 * vec2(fxHash(cell + 5.0), fxHash(cell + 9.0))) * 24.0;
      vec2 dm = gp - center;
      float r = length(dm);
      float aa = max(fxPix, 0.004) * 1.5;
      float disk = (1.0 - smoothstep(0.34 - aa, 0.34 + aa, r)) * step(0.35, fxHash(cell + 91.0));
      if (disk > 0.0) {
        float rim = smoothstep(0.27 - aa, 0.27 + aa, r);
        float seam = 1.0 - smoothstep(0.0, 0.012 + aa, abs(r - 0.27));
        vec2 g = step(0.5, fract(dm * 9.0));
        float stud = abs(g.x - g.y) * (1.0 - rim) * fxNear;
        vec3 iron = vec3(0.17, 0.165, 0.16) * (1.0 + 0.35 * stud + 0.25 * rim) * (0.85 + 0.3 * fxNoise(gp * 14.0)) * (1.0 - 0.6 * seam);
        diffuseColor.rgb = mix(diffuseColor.rgb, iron, disk);
        fxIron = disk;
      }
      fxOil = smoothstep(0.67, 0.86, fxFbm(gp * 0.23 + 13.0)) * (1.0 - fxIron);
      // Sparse rectangular repairs in the same world grid as the covers.
      // Neutral multipliers preserve the asphalt's existing hue. No new map.
      vec2 repairSize = vec2(1.4, 0.8) + vec2(fxHash(cell + 17.0), fxHash(cell + 31.0)) * vec2(1.8, 0.9);
      vec2 repairInside = repairSize - abs(dm - vec2(3.8, 2.6));
      float repairEdge = min(repairInside.x, repairInside.y);
      float repairCell = step(0.86, fxHash(cell + 53.0)) * (1.0 - fxIron);
      fxPatch = repairCell * smoothstep(-aa, aa, repairEdge);
      float repairSeam = repairCell * (1.0 - smoothstep(0.015, 0.035 + aa, abs(repairEdge))) * fxNear;
      fxGrain = (fxNoise(gp * 27.0) - 0.5) * fxNear;
      diffuseColor.rgb *= (1.0 - 0.12 * fxOil) * (1.0 - 0.10 * fxPatch - 0.08 * repairSeam) * (1.0 + 0.035 * fxGrain);`,
    rough: `roughnessFactor = mix(clamp(roughnessFactor * (1.0 - 0.4 * fxOil - 0.07 * fxPatch) + 0.035 * fxGrain, 0.08, 1.0), 0.5, fxIron);`,
  },
  // Streets (the road model's asphalt laid along them, retexture.js: the
  // fxStreet attribute = m from the middle line, the two real edges, the
  // nominal half width): smooth as
  // above, plus cast-iron manholes in a lane's middle (one per 36 m stretch)
  // and oil drips down the lanes. Drawn in the shader: no extra draw call.
  // (the edges are measured on the mesh, wider where it flares at corners;
  // the grates and gutters go along the real curbs: props.js buildCurbDetails)
  street: {
    map: `
      fxCrackMask = 0.0; fxBump = 0.0;
      float fxHalf = 0.5 * (vFxStreet.z - vFxStreet.y);
      float fxMid = 0.5 * (vFxStreet.z + vFxStreet.y);
      if (fxHalf > 2.5) {
        float al = vMapUv.x * 16.2;      // m along the street (the texture's 16.2 m tile)
        float ac = vFxStreet.x;          // m across, from the middle line
        float aa = max(fxPix, 0.004) * 1.5;
        float fxSeedS = floor(vFxStreet.w + 0.5);  // (the nominal half width: same along the street across tiles)
        float c36 = floor(al / 36.0);
        float h1 = fxHash(vec2(c36, fxSeedS * 3.1));
        vec2 dm = vec2(al, ac) - vec2(c36 * 36.0 + 4.0 + h1 * 28.0, fxMid + (fract(h1 * 7.7) < 0.5 ? -0.5 : 0.5) * fxHalf);
        float r = length(dm);
        float disk = 1.0 - smoothstep(0.34 - aa, 0.34 + aa, r);
        if (disk > 0.0) {
          float rim = smoothstep(0.27 - aa, 0.27 + aa, r);
          float seam = 1.0 - smoothstep(0.0, 0.012 + aa, abs(r - 0.27));
          vec2 g = step(0.5, fract(dm * 9.0));
          float stud = abs(g.x - g.y) * (1.0 - rim) * fxNear;
          vec3 iron = vec3(0.17, 0.165, 0.16) * (1.0 + 0.35 * stud + 0.25 * rim) * (0.85 + 0.3 * fxNoise(gp * 14.0)) * (1.0 - 0.6 * seam);
          diffuseColor.rgb = mix(diffuseColor.rgb, iron, disk);
          fxIron = disk;
        }
        float lane = abs(abs(ac - fxMid) - 0.5 * fxHalf);
        fxOil = smoothstep(0.55, 0.8, fxFbm(vec2(al * 0.35, ac * 1.6) + 13.0)) * (1.0 - smoothstep(0.3, 0.9, lane)) * (1.0 - fxIron);
        diffuseColor.rgb *= 1.0 - 0.3 * fxOil;
      }`,
    rough: `roughnessFactor = mix(roughnessFactor * (1.0 - 0.4 * fxOil), 0.5, fxIron);`,
  },
  // Asphalt: its texture is mirror-tiled, so a second, turned and scaled
  // sample is blended in by a large noise; patched repairs (fresh, darker,
  // smoother asphalt with a sealed seam) in a grid turned by 40 m area;
  // cracks only outside the repairs; fine aggregate grain near the camera
  asphalt: {
    map: `
      {
        vec2 q = mat2(0.79, -0.61, 0.61, 0.79) * vMapUv * 0.73 + vec2(0.37, 0.11);
        vec3 alt = texture2D(map, q).rgb * diffuse;
        float k = smoothstep(0.35, 0.65, fxFbm(gp * 0.035 + 3.1));
        diffuseColor.rgb = mix(diffuseColor.rgb, alt, k);
      }
      vec2 cell40 = floor(gp / 40.0);
      float ang = fxHash(cell40) * 3.1416;
      vec2 rp = mat2(cos(ang), -sin(ang), sin(ang), cos(ang)) * gp;
      vec2 cell = floor(rp / 7.0);
      vec2 local = rp - cell * 7.0;
      vec2 size = vec2(1.5, 1.0) + vec2(fxHash(cell + 11.0), fxHash(cell + 23.0)) * vec2(3.5, 2.0);
      vec2 corner = vec2(fxHash(cell + 5.0), fxHash(cell + 9.0)) * (7.0 - size);
      vec2 inPatch = min(local - corner, corner + size - local);   // > 0 inside
      float edgeD = min(inPatch.x, inPatch.y);
      float aa = fxPix * 1.5;
      fxPatch = step(fxHash(cell + 41.0), 0.13) * smoothstep(-aa, aa, edgeD);
      float seam = step(fxHash(cell + 41.0), 0.13) * (1.0 - smoothstep(0.03, 0.03 + aa, abs(edgeD)));
      diffuseColor.rgb *= mix(1.0, 0.8 + 0.1 * fxHash(cell + 3.0), fxPatch) * (1.0 - 0.35 * seam);
      fxGrain = (fxNoise(gp * 31.0) - 0.5) * fxNear;
      diffuseColor.rgb *= 1.0 + 0.12 * fxGrain + 0.1 * (fxFbm(gp * 0.09 + 1.7) - 0.5);
      fxCrackMask = 1.0 - fxPatch;`,
    rough: `roughnessFactor *= mix(1.0, 0.88, fxPatch) * (1.0 + 0.08 * fxGrain);`,
  },
  // Bricks of the sidewalks: 0.4 x 0.2 m in running bond, 12 rows per
  // texture tile (tools/build_textures.py sidewalk.jpg)
  bricks: {
    map: `
      float row = floor(vMapUv.y * 12.0);
      float col = floor((vMapUv.x * 12.0 - mod(row, 2.0)) / 2.0);
      vec2 id = vec2(col, row);
      float r = fxHash(id);
      // each brick its own shade; a few stained or replaced (darker), a few
      // worn lighter
      diffuseColor.rgb *= 0.92 + 0.16 * fxHash(id + 7.0);
      diffuseColor.rgb *= r < 0.02 ? 0.84 : r > 0.97 ? 1.08 : 1.0;
      diffuseColor.rgb *= mix(vec3(1.0), vec3(1.02, 1.0, 0.96), fxHash(id + 17.0));
      // spots (gum, stains) here and there
      float spot = smoothstep(0.82, 0.86, fxNoise(gp * 3.7)) * smoothstep(0.55, 0.7, fxNoise(gp * 0.21 + 9.0));
      diffuseColor.rgb *= 1.0 - 0.18 * spot * fxNear;
      fxCrackMask = 0.0;
      fxGrain = r < 0.02 ? 1.0 : 0.0;`,
    rough: `roughnessFactor = min(1.0, roughnessFactor * (1.0 + 0.1 * fxGrain));`,
  },
  // Pavers (the sidewalks' 10 x 20 cm pavers, read from their texture): when
  // wet, water stays in the joints (dark and glossy) and the puddles have
  // crisp edges, broken along the joints, as on wet stone after the rain
  pavers: {
    map: `
      float jl = dot(texture2D(map, vMapUv).rgb, vec3(0.333));
      fxJoint = 1.0 - smoothstep(0.38, 0.55, jl);
      fxEdge = 0.012;
      fxCrackMask = 0.0;
      fxBump = 0.0;`,
    rough: `roughnessFactor = mix(roughnessFactor, 0.12, fxJoint * uWet);`,
  },
  // Square slabs: 4 per texture tile (paving.jpg); some cracked across
  slabs: {
    map: `
      vec2 id = floor(vMapUv * 4.0);
      vec2 f = fract(vMapUv * 4.0);
      float r = fxHash(id);
      diffuseColor.rgb *= 0.9 + 0.2 * fxHash(id + 5.0);
      diffuseColor.rgb *= r < 0.05 ? 0.8 : 1.0;
      // one crack across a slab in twelve, thin and only seen up close
      float d = abs(dot(f - 0.5, normalize(vec2(fxHash(id + 2.0) - 0.5, 0.6))) + (fxNoise(f * 6.0) - 0.5) * 0.08);
      float crack = step(0.92, fxHash(id + 13.0)) * (1.0 - smoothstep(0.0, 0.012 + fxPix, d)) * fxNear;
      diffuseColor.rgb *= 1.0 - 0.5 * crack;
      fxCrackMask = 0.0;`,
    rough: ``,
  },
  // Plazas (patterned tiles): a large, slow tint variation only
  plain: {
    map: `
      diffuseColor.rgb *= 0.94 + 0.12 * fxFbm(gp * 0.06 + 4.4);
      fxCrackMask = 0.0;`,
    rough: ``,
  },
};

// kind: a key of GROUNDS ('asphalt', 'bricks', 'slabs', 'plain'); without
// one, the ground keeps the former look (cracks and bumps everywhere)
export function wetGround(material, kind = null, worldSpace = false) {
  const key = kind === 'street' && worldSpace ? 'streetWorld' : kind;
  const ground = GROUNDS[key] ?? { map: '', rough: '' };
  apply(material, 'fx-wet-' + (key ?? 'any'), (shader) => {
    if (kind === 'street' && !worldSpace) {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec4 fxStreet;\nvarying vec4 vFxStreet;')
        .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvFxStreet = fxStreet;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vFxStreet;');
    }
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec2 gp = vFxWorld.xz;
        // meters per pixel: fine details fade out before they would shimmer
        float fxPix = length(fwidth(gp));
        float fxNear = 1.0 - smoothstep(0.015, 0.06, fxPix);
        float fxPatch = 0.0, fxGrain = 0.0, fxCrackMask = 1.0, fxBump = 1.0, fxJoint = 0.0, fxEdge = 0.06, fxIron = 0.0, fxOil = 0.0;
        {${ground.map}
        }
        float fxPudT = 0.62 - 0.12 * uPuddles;
        // (the joints fill first: the water spreads along them past the puddle's edge)
        float fxPud = smoothstep(fxPudT, fxPudT + fxEdge, fxFbm(gp * 0.045 + 7.3) + 0.05 * fxJoint) * uWet;
        float fxDamp = uWet * (0.55 + 0.45 * fxFbm(gp * 0.21));
        float fxCrack = (1.0 - smoothstep(0.0, 0.028, abs(fxFbm(gp * 0.23 + 2.1) - 0.5)))
                      * smoothstep(0.45, 0.75, fxNoise(gp * 0.04)) * fxCrackMask;
        float fxLum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(fxLum), uDesat);
        diffuseColor.rgb *= (1.0 - 0.45 * fxCrack) * (1.0 - 0.32 * fxDamp) * (1.0 - 0.3 * fxPud) * (1.0 - 0.35 * fxJoint * uWet);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        ${ground.rough}
        roughnessFactor = mix(roughnessFactor * (1.0 - 0.35 * fxDamp), 0.04, fxPud);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          // bumps from one height sample, with its screen derivatives (bump mapping)
          float bh = fxNoise(gp * 2.3) * (1.0 - fxPud) * 0.05 * fxBump;
          vec3 dpdx = dFdx(-vViewPosition), dpdy = dFdy(-vViewPosition);
          vec3 r1 = cross(dpdy, normal), r2 = cross(normal, dpdx);
          float det = dot(dpdx, r1);
          vec3 grad = sign(det) * (dFdx(bh) * r1 + dFdy(bh) * r2);
          normal = normalize(abs(det) * normal - grad);
        }`);
  });
}

// Small, neutral wear for painted lines and curb faces. Opaque materials,
// no texture reads, no additional draw calls, no per-frame JavaScript work.
// World coordinates keep the pattern continuous over tiles and junctions.
export function subtleWear(material, kind) {
  if (!['paint', 'curb'].includes(kind)) throw new Error(`Unknown subtle wear: ${kind}`);
  const paint = kind === 'paint';
  apply(material, `fx-subtle-${kind}-v1`, (shader) => {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec2 wearPoint = ${paint ? 'vFxWorld.xz' : 'vec2(dot(vFxWorld.xz, vec2(0.71, 0.69)), vFxWorld.y)'};
        float wearPixel = length(fwidth(wearPoint));
        float wearNear = 1.0 - smoothstep(0.012, 0.055, wearPixel);
        float wearFine = fxNoise(wearPoint * ${paint ? '42.0' : '24.0'});
        float wearArea = fxNoise(wearPoint * ${paint ? '1.7' : '1.2'} + 8.3);
        float wearMask = smoothstep(0.60, 0.82, wearFine) * smoothstep(0.42, 0.72, wearArea) * wearNear;
        diffuseColor.rgb *= ${paint ? '1.0 - 0.22 * wearMask' : '(1.0 - 0.07 * wearMask) * (1.0 + 0.025 * (wearFine - 0.5) * wearNear)'};`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + ${paint ? '0.12' : '0.06'} * wearMask, 0.08, 1.0);`);
  });
}

// vary: per building tint, dirt and roughness (needs the fxSeed attribute)
export function grime(material, vary = false) {
  apply(material, vary ? 'fx-grime-vary' : 'fx-grime', (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
      ${vary ? 'diffuseColor.rgb *= fxSeedTint();' : ''}
      if (abs(vFxNormal.y) < 0.5) {
        float y = vFxWorld.y;
        float h = vFxWorld.x * 0.71 + vFxWorld.z * 0.69;      // along the wall
        float foot = 1.0 - 0.38 * (1.0 - smoothstep(0.2, 4.5, y));
        float streak = mix(1.0, 0.72, smoothstep(0.55, 0.92, fxNoise(vec2(h * 1.9, y * 0.06))));
        float blotch = mix(0.8, 1.05, fxFbm(vec2(h, y) * 0.09));
        float k = uGrime${vary ? ' * (0.45 + 1.1 * fract(vFxSeed * 5.91))' : ''};
        float lum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(lum), uDesat);
        diffuseColor.rgb *= mix(vec3(1.0), foot * streak * blotch * vec3(0.9, 0.87, 0.82), k);
      }`);
    if (vary) {
      shader.fragmentShader = shader.fragmentShader.replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + (fract(vFxSeed * 2.39) - 0.5) * 0.12, 0.03, 1.0);`);
    }
  }, vary);
}

// Facades of the rebuilt downtown buildings (zb_ atlases, whose windows carry
// their own streaks): large patches of dust and damp stretched down the
// walls, long rain marks, soot near the street, darker undersides, the
// plaster a little greyer and warmer where dirty, as on the generated models
// of downtown buildings. Across the walls (world position): no repeats.
export function facadeDust(material) {
  apply(material, 'fx-dust', (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
      if (abs(vFxNormal.y) < 0.5) {
        float y = vFxWorld.y;
        float h = vFxWorld.x * 0.71 + vFxWorld.z * 0.69;      // along the wall
        float patchy = smoothstep(0.35, 0.85, fxFbm(vec2(h * 0.045, y * 0.022) + 3.7));
        float lane = floor(h * 0.7);
        float run = smoothstep(0.62, 0.95, fxNoise(vec2(lane * 1.7, y * 0.012 + lane * 0.37)))
          * smoothstep(0.2, 0.9, fract(h * 0.7) * (1.0 - fract(h * 0.7)) * 4.0);
        float soot = 1.0 - smoothstep(0.0, 8.0, y);
        float lum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        vec3 dirt = mix(diffuseColor.rgb, vec3(lum) * vec3(0.92, 0.87, 0.80), 0.5) * 0.6;
        float k = 2.5 * uGrime * (0.6 * patchy + 0.55 * run + 0.6 * soot) + 0.2;
        diffuseColor.rgb = mix(diffuseColor.rgb, dirt, clamp(k, 0.0, 0.9));
        diffuseColor.rgb *= (0.84 - uGrime * 0.3 * fxFbm(vec2(h, y) * 0.15)) * vec3(1.0, 0.98, 0.95);
      } else if (vFxNormal.y < -0.5) {
        diffuseColor.rgb *= 0.75;                              // undersides of balconies, eaves
      }`);
  });
}

// Roofs (vary): per building tint and large stains (water, tar), so the
// roof texture does not read as one pattern from above
export function roofWear(material) {
  apply(material, 'fx-roof', (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
      diffuseColor.rgb *= fxSeedTint();
      {
        vec2 gp = vFxWorld.xz;
        float stain = smoothstep(0.45, 0.8, fxFbm(gp * 0.12 + vFxSeed * 31.0));
        float sun = fxFbm(gp * 0.03 + 5.0);
        diffuseColor.rgb *= (1.0 - 0.22 * stain) * (0.94 + 0.12 * sun);
      }`);
  }, true);
}

// Walls of the models placed by hand (landmarks, see landmarkLook.js): the
// grime of the city's walls (dirt at their foot, rain streaks, blotches) and
// a fine relief of plaster / concrete from a photographed material
// (detail: its normal map), laid in world space on the three axes
// (triplanar): it needs no UVs and never stretches. scale: m per repeat.
export function landmarkWall(material, detail, { scale = 1.6, strength = 0.55, dirt = 1 } = {}) {
  apply(material, `fx-lmwall-${strength}-${dirt}`, (shader) => {
    shader.uniforms.uDetail = { value: detail };
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D uDetail;
        vec3 fxDetailN(vec2 p) { return texture2D(uDetail, p / ${scale.toFixed(2)}).xyz * 2.0 - 1.0; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        {
          // (real white paint sends back ~80 % of the light: pure white walls glare as in CG)
          float lum0 = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
          diffuseColor.rgb *= min(1.0, 0.8 / max(lum0, 0.01));
        }
        if (abs(vFxNormal.y) < 0.5) {
          float y = vFxWorld.y;
          float h = vFxWorld.x * 0.71 + vFxWorld.z * 0.69;      // along the wall
          float foot = 1.0 - 0.4 * (1.0 - smoothstep(0.1, 2.0, y - fxGroundY));
          float streak = mix(1.0, 0.8, smoothstep(0.6, 0.93, fxNoise(vec2(h * 1.9, y * 0.06))));
          float blotch = mix(0.86, 1.04, fxFbm(vec2(h, y) * 0.11));
          float k = uGrime * ${dirt.toFixed(2)};
          diffuseColor.rgb *= mix(vec3(1.0), foot * streak * blotch * vec3(0.93, 0.9, 0.85), k);
        } else if (vFxNormal.y < -0.5) {
          diffuseColor.rgb *= 0.8;                               // undersides (eaves, balconies)
        }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          // triplanar: one sample per axis, blended by the surface's facing
          vec3 n = normalize(vFxNormal);
          vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z);
          vec3 tx = fxDetailN(vFxWorld.zy), ty = fxDetailN(vFxWorld.xz), tz = fxDetailN(vFxWorld.xy);
          vec3 pert = w.x * vec3(0.0, tx.y, tx.x * sign(n.x))
                    + w.y * vec3(ty.x, 0.0, ty.y * sign(n.y))
                    + w.z * vec3(tz.x * sign(n.z), tz.y, 0.0);
          vec3 nw = normalize(n + pert * ${strength.toFixed(2)});
          vec3 dv = (viewMatrix * vec4(nw - n, 0.0)).xyz;
          normal = normalize(normal + dv);
        }`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor * (0.92 + 0.16 * fxFbm(vFxWorld.xz * 0.7 + vFxWorld.y * 0.3)), 0.05, 1.0);`);
    // (the model's ground: its walls' dirt starts there, not at the world's 0)
    shader.fragmentShader = shader.fragmentShader.replace('uniform sampler2D uDetail;', 'uniform sampler2D uDetail;\n        uniform float fxGroundY;');
    shader.uniforms.fxGroundY = material.userData.fxGroundY ??= { value: 0 };
  });
}

// Windows with a room behind them (interior mapping, as in GTA V: the user
// 2026-10-23): no geometry, each pane shows a box room 3.5 m wide, 3 m high,
// 4 m deep, in perspective from where the camera stands. Rooms on a grid of
// the wall (world space: no UVs needed), from the model's ground (fxGroundY):
// the ground floor shows shops, the floors above flats or closed blinds
// (rooms: tools/build_interiors.py's atlas, 4 x 2 one-point perspective
// pictures, back wall at half size). Seen through the glass: less at grazing
// angles (Fresnel, the sky's reflection takes over). Textured panes (window
// photos): only where the picture is dark (the glass, not frames or curtains).
// opts.mask = 'metal' (2026-11-02, the McDonald's: one material for the whole model): the panes are where
// its metalness map says metal (its glass), not where the picture is dark; there the glass made clear
// (little metal, smooth) and the room shows, elsewhere nothing changes.
export function interiorGlass(material, rooms, opts = {}) {
  const metalMask = opts.mask === 'metal';
  // (opts.room = [width, height, depth] m: one row of rooms that high, e.g. a shop front; default 3.5 x 3 x 4, floors)
  const [rw, rh, rd] = (opts.room ?? [3.5, 3, 4]).map((v) => v.toFixed(2));
  const oneRow = !!opts.room;
  const light = (opts.light ?? 1).toFixed(2);
  apply(material, metalMask ? 'fx-rooms-metal' : 'fx-rooms', (shader) => {
    shader.uniforms.uRooms = { value: rooms };
    shader.uniforms.fxGroundY = material.userData.fxGroundY ??= { value: 0 };
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D uRooms;
        uniform float fxGroundY;`)
      .replace('#include <map_fragment>', metalMask ? `#include <map_fragment>
        float fxW = 0.0;
        vec3 fxN = normalize(vFxNormal);` : `#include <map_fragment>
        float fxW = 1.0;
        #ifdef USE_MAP
          fxW = 1.0 - smoothstep(0.10, 0.30, dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)));
        #endif
        vec3 fxN = normalize(vFxNormal);
        if (abs(fxN.y) > 0.2) fxW = 0.0;                      // (vertical panes only: no room in a sloping roof)
        diffuseColor.rgb *= 1.0 - 0.85 * fxW;`)
      .replace('#include <metalnessmap_fragment>', metalMask ? `#include <metalnessmap_fragment>
        fxW = smoothstep(0.5, 0.8, metalnessFactor) * (1.0 - step(0.2, abs(fxN.y)));
        diffuseColor.rgb *= 1.0 - 0.85 * fxW;
        metalnessFactor = mix(metalnessFactor, 0.1, fxW);
        roughnessFactor = mix(roughnessFactor, 0.05, fxW);` : '#include <metalnessmap_fragment>')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        if (fxW > 0.0) {
          vec3 t = normalize(vec3(-fxN.z, 0.0, fxN.x));
          vec3 V = normalize(vFxWorld - cameraPosition);
          vec2 q = vec2(dot(vFxWorld, t) / ${rw}, (vFxWorld.y - fxGroundY) / ${rh});
          vec2 cell = floor(q);
          vec3 ro = vec3(fract(q), 0.0);
          vec3 rd = vec3(dot(V, t) / ${rw}, V.y / ${rh}, max(dot(V, -fxN), 0.02) / ${rd});
          rd.xy = sign(rd.xy + 1e-6) * max(abs(rd.xy), vec2(1e-5));
          vec3 tt = (step(0.0, rd) - ro) / rd;
          vec3 p = ro + rd * min(tt.x, min(tt.y, tt.z));
          vec2 iuv = 0.5 + (p.xy - 0.5) / (1.0 + p.z);       // (back wall at half size)
          float h = fxHash(cell + fxN.xz * 17.0);
          float idx = floor(h * 4.0);
          float row = cell.y < 0.5 ${oneRow ? '|| true' : ''} ? 0.0 : 1.0;
          if (row > 0.5 && idx > 2.5) iuv = ro.xy;             // blinds: flat
          if (fract(h * 7.31) > 0.5) iuv.x = 1.0 - iuv.x;
          iuv = clamp(iuv, 0.01, 0.99);
          vec3 room = texture2D(uRooms, vec2((idx + iuv.x) / 4.0, (1.0 - row) * 0.5 + iuv.y * 0.5)).rgb;
          float lit = mix(0.45, 1.0, fract(h * 3.17)) * uRoomLight * ${light}
                    * mix(1.0, step(0.3, fract(h * 5.71)), uRoomNight);
          float fres = 0.04 + 0.96 * pow(1.0 - abs(dot(V, fxN)), 5.0);
          totalEmissiveRadiance += room * lit * fxW * (1.0 - fres);
        }`);
  });
}
