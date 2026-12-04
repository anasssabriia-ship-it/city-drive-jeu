// Exercise the actual before/after rules on a pavement containing a curb and a tile seam.
import assert from 'node:assert/strict';
import {readFile, writeFile, access} from 'node:fs/promises';
import * as THREE from 'three';
import {retexture} from '../../src/retexture.js';

const loads = new Set();
THREE.TextureLoader.prototype.load = path => {
  loads.add(path); const t = new THREE.Texture(); t.name = path; return t;
};
const source = await readFile('src/main.js', 'utf8');
const before = await readFile('render-backups/sidewalk_reference_20261110/main.before.js', 'utf8');
const rule = text => {
  const line = text.split('\n').find(s => s.includes('match: /sidewalks/,'));
  const wall = text.split('\n').find(s => s.includes('wall: { texture:') && s.includes('sidewalk/'));
  const look = Function('MOSQUE_PAVING', `return { ${line} ${wall} };`)({polygon: [[500,500],[501,500],[501,501]]});
  look.zones = []; // This fixture checks ordinary sidewalks outside the mosque's paving zone.
  return look;
};
function sample(look, x = 0) {
  const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([
    0,.2,0, 0,.2,2, 2,.2,0,
    2,.2,0, 0,.2,2, 2,.2,2,
    0,.05,0, 0,.2,0, 2,.2,0,
    0,.05,0, 2,.2,0, 2,.05,0,
  ], 3));
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial());
  m.name = 'sidewalks'; m.position.x = x; m.updateMatrixWorld(true);
  retexture(m, [look]); return m;
}
const prev = sample(rule(before)), next = sample(rule(source)), neighbor = sample(rule(source), 2);
const count = m => ({triangles: m.geometry.attributes.position.count/3, groups: m.geometry.groups.length});
assert.deepEqual(count(prev), count(next));
assert.deepEqual([...prev.geometry.attributes.position.array], [...next.geometry.attributes.position.array]);
const mat = next.material.find(m => m.map.name.endsWith('/paving.jpg'));
assert.ok(mat); assert.equal(mat.metalness, 1); // multiplied by the ORM's zero metal channel
assert.equal(mat.normalMap.name, 'assets/textures/sidewalk/reference/paving_n.jpg');
assert.deepEqual(mat.normalMap.repeat.toArray(), [1,1]);
const uv = mesh => {
  const p = mesh.geometry.attributes.position, u = mesh.geometry.attributes.uv;
  const out=[];
  for (let i=0; i<p.count; i++) if (p.getY(i) === Math.fround(.2) && p.getZ(i)===2 && p.getX(i)+mesh.position.x===2) out.push([u.getX(i),u.getY(i)]);
  return out;
};
assert.deepEqual(uv(next)[0], uv(neighbor)[0]);
for (const p of loads) await access(p);
const shader = {vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {}};
mat.onBeforeCompile(shader, {});
assert.match(shader.fragmentShader, /fxDamp/);
assert.match(shader.fragmentShader, /#include <normal_fragment_maps>/);
const report={before: count(prev), after: count(next), geometryUnchanged: true,
  worldUvSeam: uv(next)[0], adjacentWorldUvSeam: uv(neighbor)[0],
  mapsAligned: true, weatherHookRetained: true, allTexturePathsExist: true};
await writeFile('render-backups/sidewalk_reference_20261110/validation.json', JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));
