import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { landmarkLook } from '../src/landmarkLook.js';

// Texture decoding needs a browser; the material hooks themselves run normally.
THREE.TextureLoader.prototype.load = () => new THREE.Texture();
function prepare(name, properties = {}) {
  const material = new THREE.MeshStandardMaterial({ name, ...properties });
  landmarkLook(new THREE.Mesh(new THREE.BoxGeometry(), material), 3);
  return material;
}
test('painted metal retains its dielectric finish and authored roughness', () => {
  const m = prepare('painted_steel', { metalness: 0, roughness: .85 });
  assert.equal(m.metalness, 0); assert.equal(m.roughness, .85);
});
test('bare metal and authored texture maps retain their optical properties', () => {
  const map = new THREE.Texture();
  const m = prepare('chrome', { metalness: 1, roughness: .12, metalnessMap: map });
  assert.equal(m.metalness, 1); assert.equal(m.roughness, .12); assert.equal(m.metalnessMap, map);
});
test('ordinary glazing is dielectric; mapped glazing retains its authored mask factor', () => {
  assert.equal(prepare('canopy_glass', { metalness: .8 }).metalness, 0);
  const map = new THREE.Texture();
  const m = prepare('canopy_glass', { metalness: .8, metalnessMap: map });
  assert.equal(m.metalness, .8); assert.equal(m.metalnessMap, map);
});
test('scanned surfaces are not reclassified', () => {
  for (const name of ['pbr_material']) {
    const m = prepare(name, { roughness: .64, metalness: .3 });
    assert.equal(m.roughness, .64); assert.equal(m.metalness, .3);
  }
});
test('wall detail still installs a valid shader hook with ground-relative weathering', () => {
  const m = prepare('concrete_wall');
  const shader = {
    uniforms: {}, vertexShader: THREE.ShaderLib.standard.vertexShader,
    fragmentShader: THREE.ShaderLib.standard.fragmentShader,
  };
  m.onBeforeCompile(shader);
  assert.ok(shader.fragmentShader.includes('uniform float fxGroundY;'));
  assert.equal(m.userData.fxGroundY.value, 3);
  assert.ok(!shader.fragmentShader.includes('undefined'));
});
