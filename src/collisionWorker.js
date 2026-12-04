// Workers do not inherit the page's import map: both imports are explicit.
import { BufferGeometry, BufferAttribute } from '../vendor/three/three.module.js';
import { MeshBVH } from '../vendor/three-mesh-bvh/worker.module.js';

globalThis.onmessage = ({ data }) => {
  const { id, position, index } = data;
  try {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(position, 3));
    if (index) geometry.setIndex(new BufferAttribute(index, 1));
    const start = performance.now();
    const bvh = new MeshBVH(geometry);
    const buildMs = performance.now() - start;
    const serialized = MeshBVH.serialize(bvh, { cloneBuffers: false });
    const buffers = [...serialized.roots];
    if (serialized.index) buffers.push(serialized.index.buffer);
    globalThis.postMessage({ id, serialized, buildMs }, buffers);
  } catch (error) {
    globalThis.postMessage({ id, error: error.message ?? String(error) });
  }
};
