// FPS et appels de dessin sur quelques vues (le joueur maintenu sur place), avec capture et erreurs de la page.
//   node --experimental-websocket tools/diagnostics/fps_vues.mjs <out_dir> "x,y,z" ["x,y,z" ...]
import {launchGame,pause} from './gameSession.mjs';
import {frameStatistics} from './performanceStats.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [out, ...views] = process.argv.slice(2);
const s = await launchGame(out); const res = {loadMs: s.loadMs, vues: {}};
try {
  await pause(10000);
  for (const v of views) {
    const [x, y, z] = v.split(',').map(Number);
    for (let i = 0; i < 8; i++) { await s.page.eval(`game.player.position.set(${x}, ${y}, ${z}); game.city.loadAround?.(game.player.position); 0`); await pause(1000); }
    const r = await s.page.eval(`(async () => {
      const iv = []; let t = performance.now(); const end = t + 6000; let calls = 0, tris = 0, n = 0;
      while (performance.now() < end) {
        game.player.position.set(${x}, ${y}, ${z});
        await new Promise((ok) => requestAnimationFrame(ok)); const t2 = performance.now(); iv.push(t2 - t); t = t2;
        calls += game.renderer.info.render.calls; tris += game.renderer.info.render.triangles; n++;
      }
      return {iv, calls: Math.round(calls / n), tris: Math.round(tris / n), geos: game.renderer.info.memory.geometries, tex: game.renderer.info.memory.textures,
              heapMo: Math.round((performance.memory?.usedJSHeapSize ?? 0) / 1e6)};
    })()`, 60000);
    const st = frameStatistics(r.iv); delete r.iv;
    res.vues[v] = {...r, fps: +st.fps.toFixed(1), medianMs: +st.medianMs.toFixed(1), p95Ms: +st.p95Ms.toFixed(1), worstMs: +st.worstMs.toFixed(1)};
    console.log(v, JSON.stringify(res.vues[v]));
    await s.screenshot(`vue_${v.replace(/,/g, '_')}.png`);
  }
  res.erreurs = s.page.events.filter((e) => e.method === 'Runtime.exceptionThrown').map((e) => e.params.exceptionDetails?.exception?.description?.slice(0, 300));
  console.log('erreurs', res.erreurs.length, res.erreurs.slice(0, 3));
  await writeFile(join(out, 'fps.json'), JSON.stringify(res, null, 1));
} finally { await s.close(); }
