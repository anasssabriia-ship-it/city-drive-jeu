// Captures du personnage à pied (repos, marche, course, saut), caméra placée de trois quarts devant lui.
//   node tools/diagnostics/shot_player.mjs <dossier> [spawn "x,z"]
// (2026-11-07 : contrôle du personnage marocain v3 et de ses clips en jeu)
import {launchGame, pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [dir, spawn] = process.argv.slice(2);
const s = await launchGame(dir, spawn ? {spawnPoint: spawn} : {});
const key = (type, code) => s.page.eval(`dispatchEvent(new KeyboardEvent('${type}', { code: '${code}', key: '${code === 'Space' ? ' ' : code}' })); 0`);
const shot = async (name) => { const r = await s.page.call('Page.captureScreenshot', {format: 'png'}); await writeFile(join(dir, name + '.png'), Buffer.from(r.data, 'base64')); };
try {
  await s.page.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; });
    game.setTime(15);
    setInterval(() => { const p = game.player.position, y = game.player.yaw ?? 0;
      const fx = Math.sin(y), fz = Math.cos(y), rx = Math.cos(y), rz = -Math.sin(y);
      game.freeCamera = { center: [p.x, p.y + 0.95, p.z], eye: [p.x + fx * 3.2 + rx * 2.2, p.y + 1.5, p.z + fz * 3.2 + rz * 2.2] }; }, 16); 0`);
  await pause(6000);
  await shot('1_repos');
  await key('keydown', 'ArrowUp'); await pause(1500);
  for (let i = 0; i < 3; i++) { await shot(`2_marche_${i}`); await pause(170); }
  await key('keydown', 'ShiftLeft'); await pause(1500);
  for (let i = 0; i < 3; i++) { await shot(`3_course_${i}`); await pause(120); }
  await key('keyup', 'ShiftLeft'); await key('keyup', 'ArrowUp'); await pause(1200);
  await key('keydown', 'Space'); await pause(60); await key('keyup', 'Space');
  for (let i = 0; i < 4; i++) { await pause(130); await shot(`4_saut_${i}`); }
  const errs = s.page.events.filter(e => (e.method === 'Runtime.exceptionThrown') || (e.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(e.params.type)))
    .map(e => JSON.stringify(e.params).slice(0, 300)).filter(e => /morocco|Character|clip/i.test(e));
  console.log('messages personnage', errs.length); errs.slice(0, 6).forEach(e => console.log(' ', e));
} finally { await s.close(); }
