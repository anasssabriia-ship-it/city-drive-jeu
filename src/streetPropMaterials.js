import * as THREE from 'three';

// Neutral, shared 256px detail maps: retain the authored paint/wood colours.
// No additional mesh, render pass or per-frame work.
const cache = new Map(), loader = new THREE.TextureLoader();
const profiles = {
  wood: {roughness: .92, strength: .22},
  coat: {roughness: .78, strength: .18},
  metal: {roughness: .58, strength: .12},
};
export function finishStreetMaterial(material, profile) {
  const spec = profiles[profile];
  if (!spec) throw new Error(`Unknown furniture finish: ${profile}`);
  if (!cache.has(profile)) {
    const maps = {};
    for (const key of ['color', 'normal', 'orm']) {
      const texture = loader.load(`assets/textures/mobilier/${profile}_${key}.png`);
      texture.colorSpace = key === 'color' ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.anisotropy = 4;
      maps[key] = texture;
    }
    cache.set(profile, maps);
  }
  const maps = cache.get(profile);
  material.map = maps.color;
  material.normalMap = maps.normal;
  material.normalScale.setScalar(spec.strength);
  material.roughnessMap = maps.orm;
  material.roughness = Math.max(material.roughness, spec.roughness);
  return material;
}
