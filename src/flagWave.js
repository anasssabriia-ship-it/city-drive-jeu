import * as THREE from 'three';

// Drapeaux qui flottent au vent (2026-11-09, l'utilisateur : « de vrais drapeaux qui bougent avec l'air, sauf les drapeaux
// des hôtels ») : les drapeaux de la corniche, reconnus au nom de leur matière (clubs de plage, rond-point de Mégarama,
// commissariat, enseigne du club) ; ceux des hôtels (Suisse « Drapeau », Bellevue « Drapeaux », Nassa) ne sont pas dans
// la liste et restent immobiles. Le tissu ondule dans le shader : une onde qui court du mât vers le bout, d'amplitude
// nulle au mât, avec un second battement plus court ; les drapeaux en 4 sommets sont d'abord redécoupés en grille.
// Le mât = le côté u = 0 de la texture quand elle varie, sinon le bout de l'axe long le plus proche de l'origine du
// modèle (les mâts sont posés en premier, côté origine).

const FLAG = /^(tb_flag_ma|tb_flag_terrazza|tb_flag_white|drapeau|Tissu rouge du drapeau|ens_drapeau_[a-z]+)$/;
export const FLAG_TIME = { value: 0 };

function grid(geo, axis, up) {
  // un drapeau en quelques sommets : une grille 20 x 8 sur sa boîte, les UV des coins reportés
  geo.computeBoundingBox();
  const b = geo.boundingBox, pos = geo.attributes.position, uv = geo.attributes.uv;
  const corner = (sa, su) => {
    const target = new THREE.Vector3().copy(b.min);
    target.setComponent(axis, sa ? b.max.getComponent(axis) : b.min.getComponent(axis));
    target.setComponent(up, su ? b.max.getComponent(up) : b.min.getComponent(up));
    let best = 0, bd = Infinity; const v = new THREE.Vector3();
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i); v.setComponent(3 - axis - up, target.getComponent(3 - axis - up)); const d = v.distanceToSquared(target); if (d < bd) { bd = d; best = i; } }
    return [new THREE.Vector3().fromBufferAttribute(pos, best), uv ? new THREE.Vector2().fromBufferAttribute(uv, best) : new THREE.Vector2(sa, su)];
  };
  const C = [[corner(0, 0), corner(1, 0)], [corner(0, 1), corner(1, 1)]];
  const NU = 20, NV = 8, P = [], U = [], I = [];
  for (let j = 0; j <= NV; j++) for (let i = 0; i <= NU; i++) {
    const s = i / NU, t = j / NV;
    const p0 = C[0][0][0].clone().lerp(C[0][1][0], s), p1 = C[1][0][0].clone().lerp(C[1][1][0], s);
    const u0 = C[0][0][1].clone().lerp(C[0][1][1], s), u1 = C[1][0][1].clone().lerp(C[1][1][1], s);
    const p = p0.lerp(p1, t), u = u0.lerp(u1, t); P.push(p.x, p.y, p.z); U.push(u.x, u.y);
  }
  for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) {
    const a = j * (NU + 1) + i, c = a + NU + 1;
    I.push(a, a + 1, c + 1, a, c + 1, c, a, c + 1, a + 1, a, c, c + 1);          // (les deux faces)
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  g.setIndex(I); g.computeVertexNormals();
  return g;
}

function patch(material, hoist, axis, length, normal) {
  const m = material.clone();
  m.side = THREE.DoubleSide;
  m.onBeforeCompile = (shader) => {
    shader.uniforms.flagTime = FLAG_TIME;
    shader.uniforms.flagHoist = { value: hoist }; shader.uniforms.flagAxis = { value: axis };
    shader.uniforms.flagLen = { value: length }; shader.uniforms.flagNormal = { value: normal };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float flagTime, flagLen; uniform vec3 flagHoist, flagAxis, flagNormal;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        float ft = clamp(dot(transformed - flagHoist, flagAxis) / flagLen, 0.0, 1.0);
        float fw = sin(flagTime * 5.2 - ft * 7.5) * 0.11 + sin(flagTime * 9.1 - ft * 13.0 + 1.7) * 0.035;
        transformed += flagNormal * fw * flagLen * pow(ft, 1.2);
        transformed -= flagAxis * flagLen * 0.03 * pow(ft, 2.0) * (1.0 + sin(flagTime * 3.1));`);
  };
  m.customProgramCacheKey = () => 'flagWave';
  return m;
}

export function flagWave(root) {
  root.traverse((o) => {
    if (!o.isMesh || o.userData.flagWave) return;
    const mat = [].concat(o.material)[0];
    if (!mat || !FLAG.test(mat.name ?? '')) return;
    let geo = o.geometry; geo.computeBoundingBox();
    const size = geo.boundingBox.getSize(new THREE.Vector3());
    // l'axe long horizontal, la hauteur, l'épaisseur (normale du tissu)
    const axis = size.x >= size.z ? 0 : 2, up = 1, thin = 2 - axis;
    if (geo.attributes.position.count < 50) { geo = grid(geo, axis, up); o.geometry = geo; geo.computeBoundingBox(); }
    const b = geo.boundingBox;
    const uv = geo.attributes.uv, pos = geo.attributes.position;
    let atMin = b.min.getComponent(axis) ** 2 <= b.max.getComponent(axis) ** 2;       // (côté origine du modèle)
    if (uv) {                                                                            // (côté u = 0, si u varie)
      let lo = Infinity, hi = -Infinity, xlo = 0, xhi = 0;
      for (let i = 0; i < uv.count; i++) { const u = uv.getX(i), x = pos.getComponent ? pos.getComponent(i, axis) : [pos.getX(i), pos.getY(i), pos.getZ(i)][axis]; if (u < lo) { lo = u; xlo = x; } if (u > hi) { hi = u; xhi = x; } }
      if (hi - lo > .5) atMin = xlo < xhi;
    }
    const dir = new THREE.Vector3().setComponent(axis, atMin ? 1 : -1);
    const hoist = new THREE.Vector3().copy(atMin ? b.min : b.max);
    const normal = new THREE.Vector3().setComponent(thin, 1);
    o.material = patch(mat, hoist, dir, size.getComponent(axis), normal);
    o.userData.flagWave = true; o.userData.noMerge = true;
    o.frustumCulled = false;
  });
}
