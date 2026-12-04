import * as THREE from 'three';

export function staticFixture({ layout = 'plain', indexed = true, segments = 12, count = 3 } = {}) {
  const root = new THREE.Group(); root.position.set(17, 2, -9); root.rotation.y = .3;
  const material = new THREE.MeshStandardMaterial({ vertexColors: true });
  for (let i = 0; i < count; i++) {
    let g = new THREE.BoxGeometry(4, 6, 5, segments, segments, segments);
    const n = g.attributes.position.count;
    const colors = new Uint8Array(n * 4);
    for (let j = 0; j < colors.length; j++) colors[j] = j * 31 % 256;
    g.setAttribute('color', new THREE.BufferAttribute(colors, 4, true));
    if (layout === 'interleaved') {
      const values = new Float32Array(n * 8);
      for (let j = 0; j < n; j++) {
        values.set([g.attributes.position.getX(j), g.attributes.position.getY(j), g.attributes.position.getZ(j),
          g.attributes.normal.getX(j), g.attributes.normal.getY(j), g.attributes.normal.getZ(j),
          g.attributes.uv.getX(j), g.attributes.uv.getY(j)], j * 8);
      }
      const buffer = new THREE.InterleavedBuffer(values, 8);
      g.setAttribute('position', new THREE.InterleavedBufferAttribute(buffer, 3, 0));
      g.setAttribute('normal', new THREE.InterleavedBufferAttribute(buffer, 3, 3));
      g.setAttribute('uv', new THREE.InterleavedBufferAttribute(buffer, 2, 6));
    } else if (layout === 'quantized') {
      const uv = g.attributes.uv, values = new Uint16Array(n * 2);
      for (let j = 0; j < n; j++) { values[j * 2] = Math.round(uv.getX(j) * 65535); values[j * 2 + 1] = Math.round(uv.getY(j) * 65535); }
      g.setAttribute('uv', new THREE.BufferAttribute(values, 2, true));
    }
    if (!indexed) g = g.toNonIndexed();
    const mesh = new THREE.Mesh(g, material);
    mesh.name = `piece${i}`; mesh.position.set(i * 6, 1, 0);
    mesh.rotation.set(.1 * i, .2 * i, 0); mesh.scale.set(i % 2 ? -1 : 1, 1.1, .9);
    mesh.castShadow = mesh.receiveShadow = true;
    root.add(mesh);
  }
  const spinner = new THREE.Group(); spinner.name = 'spin_radar';
  spinner.add(new THREE.Mesh(new THREE.BoxGeometry(), material)); root.add(spinner);
  const protectedMesh = new THREE.Mesh(new THREE.BoxGeometry(), material);
  protectedMesh.userData.noMerge = true; root.add(protectedMesh);
  return root;
}
