import * as THREE from 'three';

// Table de couleurs 3D (LUT) appliquée en fin d'image (2026-11-09) : ajustée par tools/lut_reference/fit_lut.py pour
// faire passer une capture du jeu aux couleurs d'une image retouchée par IA au même cadrage. Fichier : N^3 x RGBA8,
// r le plus rapide, en sRGB d'affichage. Touche L : avec / sans.

export const LUT_GLSL = /* glsl */ `
  precision highp sampler3D;
  uniform sampler3D lut; uniform float lutMix, lutSize;
  vec3 applyLut(vec3 c) {
    vec3 uvw = clamp(c, 0.0, 1.0) * ((lutSize - 1.0) / lutSize) + 0.5 / lutSize;
    return mix(c, texture(lut, uvw).rgb, lutMix);
  }`;

function texture3D(data, n) {
  const t = new THREE.Data3DTexture(data, n, n, n);
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping;
  t.unpackAlignment = 1; t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true;
  return t;
}

// identité 2^3 (avant le chargement, ou si le fichier manque)
export function identityLut() {
  const d = new Uint8Array(2 * 2 * 2 * 4);
  for (let b = 0; b < 2; b++) for (let g = 0; g < 2; g++) for (let r = 0; r < 2; r++) {
    const i = (r + g * 2 + b * 4) * 4; d.set([r * 255, g * 255, b * 255, 255], i);
  }
  return { texture: texture3D(d, 2), size: 2 };
}

export async function loadLut(url) {
  const buf = new Uint8Array(await (await fetch(url)).arrayBuffer());
  const n = Math.round(Math.cbrt(buf.length / 4));
  if (n * n * n * 4 !== buf.length) throw Error(`LUT ${url} : taille ${buf.length} invalide`);
  return { texture: texture3D(buf, n), size: n };
}

export function lutUniforms() {
  const id = identityLut();
  return { lut: { value: id.texture }, lutMix: { value: 0 }, lutSize: { value: id.size } };
}
