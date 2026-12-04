// Recensement des appels de dessin par groupe d'objets (ancêtre direct de la scène + nom), passe principale
// et passe d'ombres séparées, sur quelques vues. Le joueur est replacé chaque seconde (sinon il revient au départ).
//   node tools/diagnostics/census.mjs <out_dir> "x,y,z" ["x,y,z" ...]
import {launchGame,pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [out='render-backups/census', ...views] = process.argv.slice(2);
const s = await launchGame(out);
const res = {};
try {
  await pause(15000);
  await s.page.eval(`(() => {
    const r = game.renderer, orig = r.renderBufferDirect.bind(r);
    window.__census = null;
    const groupOf = (o) => {
      // nom utile : premier ancêtre nommé ou portant une url de modèle, + nom du maillage
      let a = o, label = '';
      while (a && a !== game.scene) {
        const u = a.userData?.def?.url ?? a.userData?.url;
        if (u) { label = u.split('/').pop(); break; }
        if (a.name && !/^(Scene|Group|LOD|Object3D|)$/.test(a.name)) { label = a.name; }
        a = a.parent;
      }
      const kind = o.isInstancedMesh ? 'inst' : o.isSkinnedMesh ? 'skin' : 'mesh';
      if (o.isInstancedMesh && !label) label = 'INST ' + (o.name || o.material?.name || o.geometry?.name || '') + ' / ' + (o.parent?.name || '') + ' n=' + Math.min(o.count, 999);
      return (label || o.parent?.constructor.name || '?').replace(/[0-9_.-]+$/, '').slice(0, 60) + ' [' + kind + ']';
    };
    r.renderBufferDirect = function (camera, scene, geometry, material, object, group) {
      const c = window.__census;
      if (c) {
        const pass = r.getRenderTarget() && r.getRenderTarget().isWebGLRenderTarget && material.isMeshDepthMaterial || material.isMeshDistanceMaterial ? 'ombre' : (camera.isOrthographicCamera && camera !== game.followCam?.camera ? 'ombre' : 'principal');
        const k = groupOf(object);
        const e = c[pass][k] ?? (c[pass][k] = { calls: 0, tris: 0 });
        e.calls++; e.tris += (geometry.index ? geometry.index.count : geometry.attributes.position.count) / 3 * (object.isInstancedMesh ? object.count : 1);
      }
      return orig(camera, scene, geometry, material, object, group);
    };
  })(); 0`);
  for (const v of views) {
    const [x, y, z] = v.split(',').map(Number);
    for (let i = 0; i < 10; i++) { await s.page.eval(`game.player.position.set(${x}, ${y}, ${z}); game.city.loadAround?.(game.player.position); 0`); await pause(1000); }
    const c = await s.page.eval(`(async () => {
      window.__census = { principal: {}, ombre: {} };
      for (let i = 0; i < 10; i++) await new Promise((ok) => requestAnimationFrame(ok));
      const c = window.__census; window.__census = null;
      for (const p of Object.keys(c)) for (const k of Object.keys(c[p])) { c[p][k].calls /= 10; c[p][k].tris = Math.round(c[p][k].tris / 10); }
      return c;
    })()`, 60000);
    res[v] = c;
    for (const p of ['principal', 'ombre']) {
      const e = Object.entries(c[p]).sort((a, b) => b[1].calls - a[1].calls);
      const tot = e.reduce((a, [, v]) => a + v.calls, 0), tt = e.reduce((a, [, v]) => a + v.tris, 0);
      console.log(`\n${v} ${p} : ${tot} appels, ${(tt / 1e6).toFixed(1)} M triangles`);
      for (const [k, v2] of e.slice(0, 22)) console.log(`   ${String(v2.calls).padStart(6)}  ${(v2.tris / 1e6).toFixed(2).padStart(6)} M  ${k}`);
    }
    await s.screenshot(`vue_${v.replace(/,/g, '_')}.png`);
  }
  await writeFile(join(out, 'census.json'), JSON.stringify(res, null, 1));
} finally { await s.close(); }
