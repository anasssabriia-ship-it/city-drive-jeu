// Niveaux de détail des voitures de la circulation (2026-11-11, tools/voiture_legere) : une voiture arrêtée vue de
// côté à 10, 35, 80 et 160 m (une capture par distance, avec le niveau affiché), et le compte de la scène
// (triangles, appels de dessin, niveaux des 50 voitures).
//   node --experimental-websocket tools/diagnostics/shot_lods.mjs <dossier>      (CITY_DRIVE_QUERY=off=lods : sans)
import {launchGame, pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [dir] = process.argv.slice(2);
const s = await launchGame(dir);
const shot = async (name) => { const r = await s.page.call('Page.captureScreenshot', {format: 'png'}); await writeFile(join(dir, name + '.png'), Buffer.from(r.data, 'base64')); };
try {
  await s.page.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); game.setTime(15); 0`);
  await pause(6000);
  // les voitures de la circulation seules : maillages visibles (un appel de dessin chacun, sans les ombres) et triangles
  const stats = async () => s.page.eval(`(() => { const lv = {}; let tris = 0, appels = 0;
    for (const c of game.traffic.cars) {
      lv[c.level ?? '?'] = (lv[c.level ?? '?'] ?? 0) + 1;
      c.visual.traverseVisible((o) => { if (!o.isMesh) return; appels++; const g = o.geometry; tris += (g.index ? g.index.count : g.attributes.position.count) / 3; });
    }
    return JSON.stringify({ voitures: game.traffic.cars.length, triangles: Math.round(tris), appels, niveaux: lv }); })()`);
  console.log('scène', await stats());
  // le niveau dépend de la distance au joueur (traffic.focus) : pour chaque plage, une voiture qui y est, vue depuis le
  // joueur (caméra 2 m au-dessus de lui, tournée vers la voiture)
  for (const [lo, hi] of [[5, 20], [22, 50], [55, 120], [130, 300]]) {
    const r = await s.page.eval(`(() => { const f = game.traffic.focus ?? game.player.position;
      const c = game.traffic.cars.map(c => [c, c.visual.position.distanceTo(f)]).filter(([c, d]) => d > ${lo} && d < ${hi}).sort((a, b) => a[1] - b[1])[0];
      if (!c) return null; const p = c[0].visual.position;
      game.freeCamera = { center: [p.x, p.y + 0.8, p.z], eye: [f.x, f.y + 2, f.z] };
      return JSON.stringify({ d: Math.round(c[1]), niveau: c[0].level }); })()`);
    if (!r) { console.log(lo + '-' + hi, 'm : aucune voiture'); continue; }
    await pause(1200);
    const {d, niveau} = JSON.parse(r);
    console.log(d, 'm : niveau', niveau);
    await shot(`d${d}_lod${niveau}`);
  }
} finally { await s.close(); }
