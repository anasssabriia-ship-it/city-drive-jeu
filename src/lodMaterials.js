// Distant GLBs contain geometry only. Resolve their material slots from the
// already loaded source, so loading a LOD never decodes/uploads another texture.
export async function sourceMaterialTable(gltf) {
  const materials = new Map();
  if (!gltf.parser?.associations) return materials;
  gltf.scene.traverse((object) => {
    if (!object.isMesh) return;
    for (const material of [].concat(object.material)) {
      const index = gltf.parser.associations.get(material)?.materials;
      if (index !== undefined) materials.set(index, material);
    }
  });
  // Use parser base materials, not per-mesh variants (which may already have
  // a flipped normal scale for derivative tangents). The far loader makes its
  // own variants while keeping the same texture objects.
  for (const index of materials.keys()) materials.set(index, await gltf.parser.getDependency('material', index));
  return materials;
}

export function sharedLodMaterials(materials) {
  return (parser) => ({
    name: 'CITY_shared_lod_materials',
    loadMaterial(index) {
      const sourceIndex = parser.json.materials[index]?.extras?.lodSourceMaterialIndex;
      const material = materials.get(sourceIndex);
      // Fail closed: the caller falls back to the original model.
      if (!material) return Promise.reject(new Error(`LOD source material ${sourceIndex} unavailable`));
      return Promise.resolve(material);
    },
  });
}
