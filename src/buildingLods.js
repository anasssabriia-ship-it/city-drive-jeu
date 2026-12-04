import { mergeStatic } from './meshUtils.js';
import * as THREE from 'three';

// Existing hand-authored LODs take precedence. Regraga's pilot is upgraded to
// the geometry-only format so its textures are shared like the other buildings.
export function applyBuildingLods(definitions, catalog) {
  for (const def of definitions) {
    const entry = catalog[def.url];
    if (!entry || (def.far && def.far !== 'assets/immeuble_regraga_lod.glb')) continue;
    def.far = entry.url;
    def.farDistance = 180;
    def.farHysteresis = .12;
    def.farShareMaterials = true;
    def.farDistanceFromBounds = true;
  }
}

export async function createLandmarkLod(near, far, def) {
  const lod = new THREE.LOD();
  let distance = def.farDistance ?? 110;
  if (def.farDistanceFromBounds) {
    // World-space assets often have their origin far from the actual building.
    // Measure from its bounds and keep large blocks detailed near every edge.
    const bounds = new THREE.Box3().setFromObject(near.root);
    bounds.getCenter(lod.position);
    distance += bounds.getSize(new THREE.Vector3()).length() * .5;
  } else lod.position.copy(near.root.position);
  for (const r of [near.root, far.root]) {
    r.position.sub(lod.position);
    // chaque niveau regroupé à part (par matériau et case de 150 m), puis plus jamais : un mergeStatic
    // du LOD entier mélangerait les niveaux. (2026-11-06 : sans ça, les 682 rochers de la pointe d'El Hank
    // étaient dessinés un par un, 250 appels de dessin + autant pour les ombres)
    await mergeStatic(r);
    r.traverse((o) => { if (o.isMesh) o.userData.noMerge = true; });
  }
  lod.addLevel(near.root, 0);
  lod.addLevel(far.root, distance, def.farHysteresis ?? 0);
  lod.updateMatrixWorld(true);
  // Collisions always use the original geometry, never both LODs.
  const colliders = near.colliders ?? [];
  if (!near.colliders) near.root.traverse((o) => { if (o.isMesh) colliders.push(o); });
  return { ...near, root: lod, collisionMeshes: colliders };
}
