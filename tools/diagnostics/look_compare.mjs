// Compare les styles d'image (classique / gta4) : capture + temps d'image (vsync coupée, caméra fixe).
//   node tools/diagnostics/look_compare.mjs <out_dir> [spawn "x,z"] [hour] [yaw...]
import {launchGame,pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [out='render-backups/look_compare', spawn='-30.5,-90', hour='16', ...yaws] = process.argv.slice(2);
process.env.CITY_DRIVE_SWITCHES = 'disable-gpu-vsync;disable-frame-rate-limit';
const s = await launchGame(out, {spawnPoint: spawn});
const errors = [];
try {
  await pause(20000);
  await s.page.eval(`['hud','controls','hint','credits','speed'].forEach(i => { const e = document.getElementById(i); if (e) e.style.visibility = 'hidden'; }); document.querySelectorAll('canvas').forEach((c, i) => { if (i > 0) c.style.visibility = 'hidden'; }); 0`);
  const results = {};
  for (const yaw of (yaws.length ? yaws : ['keep'])) {
    for (const style of ['classique', 'gta4']) {
      const r = await s.page.eval(`(async () => {
        const g = game.graphics; game.setTime(${hour});
        ${yaw === 'keep' ? '' : `game.followCam.yaw = ${yaw};`}
        g.setStyle('${style}'); g.setQuality(true);
        ${process.env.SS ? `g.setSize(g.size[0], g.size[1], ${process.env.SS});` : ''}
        await new Promise((ok) => setTimeout(ok, 2500));
        const f = []; let last = performance.now(); const t0 = last;
        while (performance.now() - t0 < 5000) { await new Promise((ok) => requestAnimationFrame(ok)); const n = performance.now(); f.push(n - last); last = n; }
        f.sort((a, b) => a - b);
        return { med: +f[f.length >> 1].toFixed(2), p95: +f[Math.floor(f.length * .95)].toFixed(2), fps: +(1000 / f[f.length >> 1]).toFixed(1) };
      })()`, 60000);
      const key = `${style}_yaw${yaw}`; results[key] = r; console.log(key.padEnd(24), JSON.stringify(r));
      await s.screenshot(`${key}.png`);
      if (style === 'gta4') {
        const lum = await s.page.eval(`game.graphics.softBloom.readAdapted(game.renderer)`);
        results[key].adapted = lum; console.log('  luminance adaptée', lum);
        // flou de mouvement : caméra qui tourne (0,04 rad par image), capture en plein mouvement
        await s.page.eval(`(async () => { for (let i = 0; i < 25; i++) { game.followCam.yaw += 0.04; await new Promise(ok => requestAnimationFrame(ok)); } })()`);
        const shot = s.page.call('Page.captureScreenshot', {format: 'png'});
        await s.page.eval(`(async () => { for (let i = 0; i < 6; i++) { game.followCam.yaw += 0.04; await new Promise(ok => requestAnimationFrame(ok)); } })()`);
        const {writeFile: wf} = await import('node:fs/promises');
        await wf(join(out, `${key}_mouvement.png`), Buffer.from((await shot).data, 'base64'));
        await s.page.eval(`game.followCam.yaw -= 31 * 0.04; 0`);
      }
    }
  }
  for (const e of s.page.events) if (e.method === 'Runtime.exceptionThrown' || (e.method === 'Log.entryAdded' && e.params.entry.level === 'error')) errors.push(JSON.stringify(e.params).slice(0, 400));
  results.errors = errors.slice(0, 10); if (errors.length) console.log('ERREURS', errors.slice(0, 5).join('\n'));
  await writeFile(join(out, 'resultats.json'), JSON.stringify(results, null, 1));
} finally { await s.close(); }
