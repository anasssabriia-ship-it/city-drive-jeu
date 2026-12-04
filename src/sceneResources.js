// Resource identity matters: geometry, materials, images and textures may be
// shared by several active/cached placements or by the original loaded GLTF.
export function sceneResources(roots, { tile = false } = {}) {
  const resources = { geometries: new Set(), materials: new Set(), textures: new Set(), instances: new Set(),
    images: new Set(), cpuBuffers: new Set(), gpuViews: new Set(), objects: 0 };
  const cpu = (view) => { if (ArrayBuffer.isView(view)) resources.cpuBuffers.add(view.buffer); };
  const gpu = (view) => { if (ArrayBuffer.isView(view)) { cpu(view); resources.gpuViews.add(view); } };
  const attribute = (a) => gpu(a?.isInterleavedBufferAttribute ? a.data.array : a?.array);
  for (const root of roots) root?.traverse((o) => {
    resources.objects++;
    if (!o.isMesh) return;
    if (o.isInstancedMesh) {
      resources.instances.add(o);
      attribute(o.instanceMatrix); attribute(o.instanceColor);
      cpu(o.userData.matrices);
      // Tile plants borrow geometry/materials from the permanent plant pool.
      if (tile) return;
    }
    if (o.geometry) resources.geometries.add(o.geometry);
    for (const m of [].concat(o.material ?? [])) {
      // Procedural tile materials belong to the shared retexture pool.
      if (m.userData.shared) continue;
      resources.materials.add(m);
      for (const value of Object.values(m)) if (value?.isTexture) resources.textures.add(value);
    }
  });
  for (const g of resources.geometries) {
    attribute(g.index);
    for (const a of Object.values(g.attributes)) attribute(a);
    for (const list of Object.values(g.morphAttributes)) for (const a of list) attribute(a);
  }
  for (const t of resources.textures) {
    for (const im of [].concat(t.image ?? [])) if (im) {
      resources.images.add(im);
      cpu(im.data);
    }
  }
  return resources;
}

export function retainedResourceSet(groups) {
  const keep = new Set();
  for (const r of groups) for (const name of ['geometries', 'materials', 'textures', 'instances', 'images']) {
    for (const item of r[name]) keep.add(item);
  }
  return keep;
}

export function disposeSceneResources(resources, keep = new Set()) {
  for (const key of ['instances', 'geometries', 'materials', 'textures']) {
    for (const resource of resources[key]) if (!keep.has(resource)) resource.dispose();
  }
  for (const image of resources.images) if (!keep.has(image) && typeof image.close === 'function') image.close();
}

// Conservative accounting, including full backing buffers, decoded pixels,
// estimated GPU storage/mipmaps and an allowance for scene/renderer objects.
// Shared resources across entries are charged to each entry (safe overcount).
export function estimateSceneBytes(resources, { collider = null, arrays = [] } = {}) {
  const cpu = new Set(resources.cpuBuffers);
  for (const a of arrays) if (ArrayBuffer.isView(a)) cpu.add(a.buffer);
  const bvh = collider?.bvh;
  if (bvh) {
    const g = bvh.geometry;
    for (const a of [g.index, ...Object.values(g.attributes)]) {
      const view = a?.isInterleavedBufferAttribute ? a.data.array : a?.array;
      if (view) cpu.add(view.buffer);
    }
    for (const buffer of bvh._roots) cpu.add(buffer);
    if (bvh._indirectBuffer) cpu.add(bvh._indirectBuffer.buffer);
  }
  let bytes = 0;
  for (const buffer of cpu) bytes += buffer.byteLength;
  for (const view of resources.gpuViews) bytes += view.byteLength;
  for (const image of resources.images) if (!image.data) {
    bytes += (image.width ?? 0) * (image.height ?? 0) * 4;
  }
  for (const t of resources.textures) for (const image of [].concat(t.image ?? [])) if (image) {
    // KTX2 : taille réelle des niveaux compressés (~1 octet / pixel), pas 4 octets / pixel
    const size = textureSize(t);
    if (t.isCompressedTexture) { bytes += (t.mipmaps ?? []).reduce((a, m) => a + (m.data?.byteLength ?? 0), 0) || size.width * size.height * 4 / 3; continue; }
    // (the GPU copy stays after the bitmap is closed: counted from the remembered size)
    const raw = image.data?.byteLength || size.width * size.height * 4;
    bytes += Math.ceil(raw * (t.generateMipmaps ? 4 / 3 : 1));
  }
  return Math.ceil(bytes * 1.1) + resources.objects * 1024 + resources.materials.size * 4096 + resources.textures.size * 1024;
}

// A texture whose decoded picture was freed after its upload (main.js):
// it can't be sent to the GPU again
export const textureFreed = (t) => t.image?.width === 0 || !!t.userData?.freed;

// A texture's size that survives the closing of its ImageBitmap (main.js records it before closing):
// a closed bitmap reports 0 x 0, which made the cache count the GPU copy as empty and a 512 px atlas
// pass for a flat color (etude_blocages_codex.md §6-7)
export function textureSize(t) {
  const im = [].concat(t?.image ?? [])[0];
  return t?.userData?.size ?? { width: im?.width ?? 0, height: im?.height ?? 0 };
}
export function rememberTextureSize(t) {
  const im = [].concat(t?.image ?? [])[0];
  if (im && im.width > 0 && !t.userData.size) t.userData.size = { width: im.width, height: im.height };
}

export function refreshTextureQuality(root, anisotropy) {
  if (!Number.isFinite(anisotropy)) return;
  const seen = new Set();
  root.traverse((o) => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) for (const name of ['map', 'normalMap', 'roughnessMap']) {
      const texture = m[name];
      if (!texture || seen.has(texture) || texture.userData?.fixedAniso || texture.anisotropy === anisotropy || textureFreed(texture)) continue;
      seen.add(texture); texture.anisotropy = anisotropy; texture.needsUpdate = true;
    }
  });
}
