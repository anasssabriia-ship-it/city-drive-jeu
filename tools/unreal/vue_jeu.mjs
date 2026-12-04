// Capture d'une vue du jeu three.js (comparaison avec Unreal), caméra libre.
//   node tools/unreal/vue_jeu.mjs <sortie.png> "cx,cy,cz" "ex,ey,ez"   (coordonnées du jeu, m)
import { lancerJeu } from './jeu_cdp.mjs';
import { writeFile } from 'node:fs/promises';
const [fichier, centre, oeil] = process.argv.slice(2);
const [x, , z] = centre.split(',');
const j = await lancerJeu({ spawn: `${x},${z}` });
try {
  await j.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); 0`);
  for (let i = 0; i < 10; i++) {
    await j.eval(`game.setTime?.(15); game.player.position.set(${centre}); game.freeCamera = { center: [${centre}], eye: [${oeil}] }; 0`);
    await new Promise((r) => setTimeout(r, 1500));
  }
  // luminance adaptée par l'œil du rendu GTA IV (gta4Look.js), pour régler celui d'Unreal
  console.log('style', await j.eval(`game.graphics.style`), 'oeil', await j.eval(`game.graphics.softBloom.readAdapted(game.graphics.renderer)`));
  const r = await j.call('Page.captureScreenshot', { format: 'png' }, 30000);
  await writeFile(fichier, Buffer.from(r.data, 'base64'));
  console.log('écrit', fichier);
} finally { await j.fermer(); }
