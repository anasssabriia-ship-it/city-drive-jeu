import { readFile } from 'node:fs/promises';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// Actual raw tile triangles; city texture/prop preparation is not run here.
export async function tileGeometry(file) {
  const bytes = await readFile(new URL('../../assets/casablanca_tiles/' + file, import.meta.url));
  const gltf = await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');
  gltf.scene.updateMatrixWorld(true);
  const pieces = [];
  let length = 0;
  gltf.scene.traverse((mesh) => {
    if (!mesh.isMesh) return;
    const geo = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone();
    geo.applyMatrix4(mesh.matrixWorld);
    const positions = geo.attributes.position.array;
    pieces.push(positions); length += positions.length;
  });
  const positions = new Float32Array(length);
  let offset = 0;
  for (const p of pieces) { positions.set(p, offset); offset += p.length; }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(positions, 3));
}
