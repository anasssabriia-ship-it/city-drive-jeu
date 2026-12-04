import * as THREE from 'three';

// For objects that never move (city tiles, landmarks, tram stations...):
// their world matrices are computed once, then three skips them every frame
// (it otherwise recomputes the matrices of the whole scene, hidden objects
// included: thousands of them). Call it once the object has its place.
export function freeze(root) {
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    o.matrixAutoUpdate = false;
    o.matrixWorldAutoUpdate = false;
  });
  return root;
}


// A model's still meshes that share a material, merged into one per material
// and per square cell of `cell` meters (a draw call each instead of one per
// piece; far cells still culled by the camera). Skipped: hidden, skinned,
// instanced, morphing, multi-material and specially drawn meshes. The merged
// geometries belong to this copy (userData.ownGeometry: freed with it), the
// pieces' ones are left as they were (shared with the other copies).
// Returns the number of meshes removed.
// (async : rend la main au jeu dès qu'il a travaillé MERGE_BUDGET ms, 2026-11-06 : d'un bloc, les gros
// bâtiments bloquaient le jeu jusqu'à 150 ms en apparaissant)
export const mergeOptions = { budget: 6 };   // (Infinity : d'un bloc, comme avant le 2026-11-06)
const mergeYield = () => new Promise((resolve) => (typeof requestAnimationFrame !== 'function' || globalThis.document?.hidden ? setTimeout(resolve, 0) : requestAnimationFrame(() => setTimeout(resolve, 0))));
export async function mergeStatic(root, cell = 150) {
  let t0 = performance.now();
  root.updateMatrixWorld(true);
  const toRoot = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const sets = new Map();
  const center = new THREE.Vector3();
  root.traverse((o) => {
    if (!o.isMesh || o.isSkinnedMesh || o.isInstancedMesh || Array.isArray(o.material) || o.renderOrder !== 0
      || o.layers.mask !== 1 || o.children.length || o.userData.noMerge || Object.keys(o.geometry.morphAttributes).length) return;
    for (let p = o; p; p = p.parent) if (!p.visible || /^spin_/.test(p.name)) return;   // (turning parts: their own)
    if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
    center.copy(o.geometry.boundingSphere.center).applyMatrix4(o.matrixWorld);
    const attrs = Object.keys(o.geometry.attributes).sort().join();
    const key = `${o.material.uuid}|${attrs}|${o.castShadow}${o.receiveShadow}|${Math.floor(center.x / cell)},${Math.floor(center.z / cell)}`;
    if (!sets.has(key)) sets.set(key, []);
    sets.get(key).push(o);
  });
  let removed = 0;
  const pause = async () => {
    if (performance.now() - t0 > mergeOptions.budget) { await mergeYield(); t0 = performance.now(); }
  };
  for (const list of sets.values()) {
    if (list.length < 2) continue;
    if (performance.now() - t0 > mergeOptions.budget) { await mergeYield(); t0 = performance.now(); }
    // Allocate final buffers once. The previous path made a full transformed
    // geometry per source, then copied all of those into another full buffer.
    const merged = new THREE.BufferGeometry();
    const vertices = list.reduce((sum, m) => sum + m.geometry.attributes.position.count, 0);
    const names = Object.keys(list[0].geometry.attributes);
    for (const name of names) {
      const size = list[0].geometry.attributes[name].itemSize;
      merged.setAttribute(name, new THREE.BufferAttribute(new Float32Array(vertices * size), size));
    }
    const indexCount = list.reduce((sum, m) => sum + (m.geometry.index?.count ?? m.geometry.attributes.position.count), 0);
    const index = new (vertices > 65535 ? Uint32Array : Uint16Array)(indexCount);
    let base = 0, offset = 0;
    for (const m of list) {
      await pause();
      const src = m.geometry, n = src.attributes.position.count;
      const mat = new THREE.Matrix4().multiplyMatrices(toRoot, m.matrixWorld);
      const normal = new THREE.Matrix3().getNormalMatrix(mat);
      for (const name of names) {
        const a = src.attributes[name], size = a.itemSize, target = merged.attributes[name].array;
        const plain = !a.isInterleavedBufferAttribute && !a.normalized && a.array instanceof Float32Array;
        const get = plain ? null : [a.getX, a.getY, a.getZ, a.getW].slice(0, size).map(fn => fn.bind(a));
        for (let start = 0; start < n; start += 4096) {
          await pause();
          const end = Math.min(n, start + 4096), at = (base + start) * size;
          if (plain) target.set(a.array.subarray(start * size, end * size), at);
          else for (let i = start; i < end; i++) for (let c = 0; c < size; c++) target[(base + i) * size + c] = get[c](i);
          // Subarray views transform the final buffer in place with the same
          // Float32 rounding and Three.js maths as BufferGeometry.applyMatrix4.
          const view = new THREE.BufferAttribute(target.subarray(at, (base + end) * size), size);
          if (name === 'position') view.applyMatrix4(mat);
          else if (name === 'normal') view.applyNormalMatrix(normal);
          else if (name === 'tangent') view.transformDirection(mat);
        }
      }
      const count = src.index?.count ?? n, srcIndex = src.index?.array, mirrored = mat.determinant() < 0;
      for (let i = 0; i < count; i += 3) {
        if (i % 12288 === 0) await pause();
        const a = srcIndex ? srcIndex[i] : i, b = srcIndex ? srcIndex[i+1] : i+1, c = srcIndex ? srcIndex[i+2] : i+2;
        index[offset+i] = a+base; index[offset+i+1] = (mirrored?c:b)+base; index[offset+i+2] = (mirrored?b:c)+base;
      }
      offset += count; base += n;
    }
    merged.setIndex(new THREE.BufferAttribute(index, 1));
    merged.computeBoundingSphere();
    merged.computeBoundingBox();
    const mesh = new THREE.Mesh(merged, list[0].material);
    mesh.name = 'merged_' + (list[0].material.name || list[0].name);
    mesh.castShadow = list[0].castShadow;
    mesh.receiveShadow = list[0].receiveShadow;
    mesh.userData.ownGeometry = true;
    root.add(mesh);
    for (const m of list) m.removeFromParent();
    removed += list.length;
  }
  return removed;
}

export function triangleIndices(geo) {
  return geo.index ? geo.index.array : [...Array(geo.attributes.position.count).keys()];
}

// Connected piece id of every triangle (vertices welded by position so UV
// seams don't split pieces).
export function trianglePieces(geo) {
  const pos = geo.attributes.position;
  const idx = triangleIndices(geo);
  const keyOf = new Map();
  const weld = new Int32Array(pos.count);
  for (let i = 0; i < pos.count; i++) {
    const k = `${pos.getX(i).toFixed(5)},${pos.getY(i).toFixed(5)},${pos.getZ(i).toFixed(5)}`;
    if (!keyOf.has(k)) keyOf.set(k, keyOf.size);
    weld[i] = keyOf.get(k);
  }
  const parent = new Int32Array(keyOf.size).map((_, i) => i);
  const find = (a) => {
    while (parent[a] !== a) a = parent[a] = parent[parent[a]];
    return a;
  };
  for (let t = 0; t < idx.length; t += 3) {
    const a = find(weld[idx[t]]);
    parent[find(weld[idx[t + 1]])] = a;
    parent[find(weld[idx[t + 2]])] = a;
  }
  const pieces = new Int32Array(idx.length / 3);
  for (let t = 0; t < pieces.length; t++) pieces[t] = find(weld[idx[t * 3]]);
  return pieces;
}

export function keepTriangles(geo, keep) {
  const idx = triangleIndices(geo);
  const kept = [];
  for (let t = 0; t < idx.length / 3; t++) {
    if (keep(t)) kept.push(idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]);
  }
  if (kept.length !== idx.length) geo.setIndex(kept);
}

// Instanced mesh split into square cells of `cell` meters (by instance
// position), so whole cells can be culled by the camera or by distance.
// Adds the meshes to parent; options: { castShadow, receiveShadow }.
const tmpPos = new THREE.Vector3();
export function addChunkedInstances(parent, geometry, material, matrices, cell = 200, options = {}) {
  const cells = new Map();
  for (const m of matrices) {
    tmpPos.setFromMatrixPosition(m);
    const key = `${Math.floor(tmpPos.x / cell)},${Math.floor(tmpPos.z / cell)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(m);
  }
  // Where each matrix went: [{ inst, index }], in the input order
  const placed = new Map();
  for (const list of cells.values()) {
    const inst = new THREE.InstancedMesh(geometry, material, list.length);
    list.forEach((m, i) => {
      inst.setMatrixAt(i, m);
      placed.set(m, { inst, index: i });
    });
    inst.castShadow = options.castShadow ?? true;
    inst.receiveShadow = options.receiveShadow ?? false;
    inst.computeBoundingSphere();
    inst.userData.chunk = true;
    // Level of detail ({ level, last }, see tiles.js updateProps); without
    // streaming, only the near one is drawn
    // The cell's matrices are kept: tiles.js sorts its instances into the
    // near / far models one by one
    if (options.lod) {
      inst.userData.lod = options.lod;
      inst.userData.matrices = inst.instanceMatrix.array.slice();
      inst.visible = options.lod.level === 0;
    }
    parent.add(inst);
  }
  return matrices.map((m) => placed.get(m));
}
