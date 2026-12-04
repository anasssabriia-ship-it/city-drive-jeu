import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as THREE from 'three';
const { retexture, setStreets } = await import(process.env.ASPHALT_MODULE ?? '../src/retexture.js');

// No browser is needed to test the UVs; texture decoding is covered by the
// WebGL rendering check. Material maps still retain their real transforms.
THREE.TextureLoader.prototype.load = () => new THREE.Texture();
const surface = {
  match: /roads_/, texture: 'asphalt.jpg', size: [16.2, 8.1], along: true,
  worldSpace: true, textureBand: [.3, .7], fx: 'wet', ground: 'street',
  pbr: { normal: .8, detail: 'asphalt026c', repeat: [8, 4] },
};
function roads(triangles, offset = [0, 0, 0]) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(triangles.flat(2), 3));
  const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial());
  mesh.name = 'roads_primary'; mesh.position.fromArray(offset); mesh.updateMatrixWorld(true);
  retexture(mesh, [surface]); return mesh;
}
function uv(mesh, x, z) {
  const p = mesh.geometry.attributes.position, u = mesh.geometry.attributes.uv, list = [];
  for (let i = 0; i < p.count; i++) {
    const v = new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld);
    if (Math.abs(v.x - x) < 1e-5 && Math.abs(v.z - z) < 1e-5) list.push([u.getX(i), u.getY(i)]);
  }
  assert.ok(list.length); return list;
}
function close(a, b) { a.forEach((n, i) => assert.ok(Math.abs(n - b[i]) < 2e-5, `${a} != ${b}`)); }

function network(branch = false) { setStreets({ nodes: [[10000,10000], [10200,10000], [10400,10100], [10200,10200]],
  edges: [[0,1,80,0,0,10000,10000,10200,10000], [1,2,140,0,0,10200,10000,10400,10100], ...(branch ? [[1,3,60,0,0,10200,10000,10200,10200]] : [])] }); }

test('road UVs stay identical at a bend/junction even when adjacent triangles choose different streets', () => {
  network();
  const a = [1020,0,1003], b = [1024,0,1004];
  const m = roads([[a,[1005,0,999],b], [a,b,[1038,0,1008]], [a,[1021,0,1018],b]]);
  for (const q of uv(m,1020,1003)) close(q,uv(m,1020,1003)[0]);
  for (const q of uv(m,1020,1003)) close(q,[1020/16.2,1003/8.1]);
  for (const q of uv(m,1024,1004)) close(q,[1024/16.2,1004/8.1]);
});
test('a tile boundary and a T-junction midpoint use the same affine mapping', () => {
  network(true);
  const a = [1000,0,1000], b=[1040,0,1020], mid=[1020,0,1010];
  const left=roads([[a,b,[1000,0,1020]]]);
  const right=roads([[[20,0,10],[40,0,20],[40,0,0]]],[1000,0,1000]);
  const ua=uv(left,...[a[0],a[2]])[0], ub=uv(left,...[b[0],b[2]])[0];
  close(uv(right,mid[0],mid[2])[0],ua.map((v,i)=>(v+ub[i])/2));
});
test('PBR maps retain their physical scale', () => {
  network();
  const m=roads([[[1000,0,999],[1010,0,1001],[1010,0,999]]]);
  close(m.material[0].normalMap.repeat.toArray(),[8,4]);
});
test('the asphalt colour region is sampled per fragment; weather and PBR shader patches remain', () => {
  network();
  const m=roads([[[1000,0,999],[1010,0,1001],[1010,0,999]]]);
  const shader={vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader,uniforms:{}};
  m.material[0].onBeforeCompile(shader,{});
  assert.match(shader.fragmentShader,/fxContinuousMapUv/);
  assert.doesNotMatch(shader.vertexShader,/attribute vec4 fxStreet/);
  assert.match(shader.fragmentShader,/vec2 dm = gp - center/);
  assert.match(shader.fragmentShader,/fxOil = smoothstep\(0\.67, 0\.86, fxFbm\(gp/);
  assert.match(shader.fragmentShader,/#include <normal_fragment_maps>/);
});
