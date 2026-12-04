// Captures de la voiture du joueur (garée au départ) sous 4 angles + messages d'erreur liés aux voitures.
//   node tools/diagnostics/shot_car.mjs <dossier> [spawn "x,z"]
// (2026-11-10 : contrôle de la S600 légère, tools/s600_lite)
import {launchGame, pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [dir, spawn] = process.argv.slice(2);
const s = await launchGame(dir, spawn ? {spawnPoint: spawn} : {});
const shot = async (name) => { const r = await s.page.call('Page.captureScreenshot', {format: 'png'}); await writeFile(join(dir, name + '.png'), Buffer.from(r.data, 'base64')); };
try {
  await s.page.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); game.setTime(15); 0`);
  await pause(5000);
  const info = await s.page.eval(`(() => { const c = game.car; let tris = 0, meshes = 0, mats = new Set();
    c.group?.traverse?.(o => { if (o.isMesh) { meshes++; mats.add(o.material.name); tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; } });
    (c.mesh ?? c.root ?? c.body)?.traverse?.(o => { if (o.isMesh && !c.group) { meshes++; mats.add(o.material.name); tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; } });
    return { x: c.position.x, y: c.position.y, z: c.position.z, yaw: c.yaw, meshes, tris: Math.round(tris), mats: [...mats] }; })()`);
  console.log('voiture', JSON.stringify(info));
  const views = [['avant34', 40, 5.5, 1.4], ['arriere34', 220, 5.5, 1.6], ['cote', 90, 6, 1.1], ['roue', 55, 2.6, 0.7]];
  for (const [name, az, dist, h] of views) {
    await s.page.eval(`(() => { const c = game.car, p = c.position, a = c.yaw + ${az} * Math.PI / 180;
      game.freeCamera = { center: [p.x + Math.sin(c.yaw) * ${name === 'roue' ? 1.5 : 0}, p.y + ${name === 'roue' ? 0.4 : 0.7}, p.z + Math.cos(c.yaw) * ${name === 'roue' ? 1.5 : 0}],
        eye: [p.x + Math.sin(a) * ${dist}, p.y + ${h}, p.z + Math.cos(a) * ${dist}] }; })(); 0`);
    await pause(1500);
    await shot(name);
  }
  const errs = s.page.events.filter(e => (e.method === 'Runtime.exceptionThrown') || (e.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(e.params.type)))
    .map(e => JSON.stringify(e.params).slice(0, 300)).filter(e => /s600|glb|car|traffic|Wheel/i.test(e));
  console.log('messages voiture', errs.length); errs.slice(0, 8).forEach(e => console.log(' ', e));
} finally { await s.close(); }
