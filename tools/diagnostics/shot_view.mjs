// Capture d'une vue fixe (caméra libre), erreurs de la console relevées.
//   node tools/diagnostics/shot_view.mjs <out.png> "cx,cy,cz" "ex,ey,ez" [spawn "x,z"]
import {launchGame,pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {dirname} from 'node:path';
const [file, center, eye, spawn] = process.argv.slice(2);
const s = await launchGame(dirname(file), {spawnPoint: spawn ?? center.split(',').filter((_, i) => i !== 1).join(',')});
try {
  await s.page.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); 0`);
  for (let i = 0; i < 12; i++) { await s.page.eval(`game.setTime(15); game.player.position.set(${center}); game.freeCamera = { center: [${center}], eye: [${eye}] }; 0`); await pause(1500); }
  const r = await s.page.call('Page.captureScreenshot', {format: 'png'}); await writeFile(file, Buffer.from(r.data, 'base64'));
  const errs = s.page.events.filter(e => (e.method === 'Runtime.exceptionThrown') || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error') || (e.method === 'Log.entryAdded' && e.params.entry.level === 'error' && !/404/.test(e.params.entry.text)))
    .map(e => JSON.stringify(e.params).slice(0, 300));
  console.log('erreurs', errs.length); errs.slice(0, 6).forEach(e => console.log(' ', e));
  console.log(JSON.stringify(await s.page.eval(`({ textures: game.renderer.info.memory.textures, geometries: game.renderer.info.memory.geometries })`)));
} finally { await s.close(); }
