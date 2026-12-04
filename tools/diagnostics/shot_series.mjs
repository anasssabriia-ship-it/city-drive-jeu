// Série de captures (vue {center, half} = vue de dessus orthographique, nord en haut) en une seule session du jeu (2026-11-07) : liste de vues JSON [{name, center:[x,y,z], eye:[x,y,z]}].
//   node --experimental-websocket tools/diagnostics/shot_series.mjs <vues.json> <dossier> [attente_s]
import {launchGame, pause} from './gameSession.mjs';
import {readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [file, dir, wait = '7'] = process.argv.slice(2);
const views = JSON.parse(await readFile(file, 'utf8'));
const c0 = views[0].center;
const s = await launchGame(dir, {spawnPoint: `${c0[0]},${c0[2]}`});
try {
  await s.page.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); game.setTime(${+(process.env.HEURE ?? 15)}); 0`);
  for (const v of views) {
    for (let i = 0; i < Math.ceil(+wait / 1.5); i++) {
      await s.page.eval(`game.player.position.set(${v.center}); game.freeCamera = ${v.half ? `{ center: [${v.center}], half: ${v.half}, ortho: true }` : `{ center: [${v.center}], eye: [${v.eye}] }`}; 0`);
      await pause(1500);
    }
    const r = await s.page.call('Page.captureScreenshot', {format: 'jpeg', quality: 88});
    await writeFile(join(dir, v.name + '.jpg'), Buffer.from(r.data, 'base64'));
    console.log('vue', v.name);
  }
  const errs = s.page.events.filter(e => e.method === 'Runtime.exceptionThrown').length;
  console.log('erreurs', errs);
} finally { await s.close(); }
