// Mêmes vues que le tour d'Unreal (-CasaTour), dans le jeu three.js, pour comparer (2026-11-14).
//   node --experimental-websocket tools/unreal/vues_jeu_tour.mjs <tour.txt> <dossier>
// tour : nom;oeilX;oeilY;oeilZ;cibleX;cibleY;cibleZ en cm d'Unreal (X = x jeu, Y = z jeu, Z = y jeu).
import { lancerJeu } from './jeu_cdp.mjs';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
const [tour, dossier] = process.argv.slice(2);
await mkdir(dossier, { recursive: true });
const vues = (await readFile(tour, 'utf8')).trim().split(/\r?\n/).map((l) => l.split(';'));
const jeu = (v) => [v[0] / 100, v[2] / 100, v[1] / 100];
const premier = jeu(vues[0].slice(4, 7).map(Number));
const j = await lancerJeu({ spawn: `${premier[0]},${premier[2]}` });
try {
  await j.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); 0`);
  for (const [i, v] of vues.entries()) {
    const oeil = jeu(v.slice(1, 4).map(Number)), centre = jeu(v.slice(4, 7).map(Number));
    for (let k = 0; k < 12; k++) {
      await j.eval(`game.setTime?.(15); game.player.position.set(${centre}); game.freeCamera = { center: [${centre}], eye: [${oeil}] }; 0`);
      await new Promise((r) => setTimeout(r, 1500));
    }
    const r = await j.call('Page.captureScreenshot', { format: 'png' }, 30000);
    const f = `${dossier}/${String(i).padStart(3, '0')}_${v[0]}.png`;
    await writeFile(f, Buffer.from(r.data, 'base64')); console.log('écrit', f);
  }
} finally { await j.fermer(); }
