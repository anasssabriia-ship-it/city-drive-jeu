// Coût de chaque étape du rendu, mesuré en coupant les passes une par une, jeu non limité à 60 i/s
// (vsync coupée), caméra fixe, heure fixe. Les compteurs GPU (EXT_disjoint_timer_query) renvoient 0 sous ANGLE.
//   node tools/diagnostics/post_cost.mjs <out_dir> [spawn "x,z"] [hour]
import {launchGame,pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const [out='render-backups/post_cost', spawn='-30.5,-90', hour='16'] = process.argv.slice(2);
process.env.CITY_DRIVE_SWITCHES = 'disable-gpu-vsync;disable-frame-rate-limit';
const s = await launchGame(out, {spawnPoint: spawn});
const STY = (st) => `g.setStyle('${st}'); g.setQuality(true);`;
const CONFIGS = [];
for (let i = 0; i < 4; i++) CONFIGS.push(['gta4_' + i, STY('gta4')]);
try {
  await pause(20000);
  if(process.env.AT){const [x,y,z]=process.env.AT.split(',');for(let i=0;i<10;i++){await s.page.eval(`game.player.position.set(${x},${y},${z});game.city.loadAround?.(game.player.position);0`);await pause(1000)}}
  const results = {};
  for (const [name, js] of CONFIGS) {
    const r = await s.page.eval(`(async () => {
      const g = game.graphics;
      game.setTime(${hour});
      // tout remettre comme au départ
      g.ao.enabled = true; g.shafts.enabled = true; g.softBloom.enabled = true; game.renderer.shadowMap.enabled = true; game.off = {}; g.setSize(g.size[0], g.size[1], 1);
      ${js};
      const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
      await wait(1500);
      window.__hold && clearInterval(window.__hold); ${process.env.AT ? `window.__hold = setInterval(() => game.player.position.set(${process.env.AT}), 500);` : ''}
      const f = []; let last = performance.now(); const t0 = last;
      while (performance.now() - t0 < 7000) { await new Promise((ok) => requestAnimationFrame(ok)); const n = performance.now(); f.push(n - last); last = n; }
      f.sort((a, b) => a - b);
      const i = game.renderer.info.render;
      return { aoW: g.ao.width ?? g.ao.gtaoRenderTarget?.width, rt: g.composer.renderTarget1.width, shadow: g.sun.shadow.mapSize.x, med: +f[f.length >> 1].toFixed(2), p95: +f[Math.floor(f.length * .95)].toFixed(2), fps: +(1000 / f[f.length >> 1]).toFixed(1) };
    })()`, 60000);
    results[name] = r; console.log(name.padEnd(26), JSON.stringify(r));
    if (name === 'complet') await s.screenshot('complet.png');
  }
  const p = await s.page.eval(`(() => { game.profile = {}; return new Promise(ok => setTimeout(() => ok(JSON.stringify(game.profile)), 3000)); })()`);
  results.profil_cpu = p; console.log('profil', p.slice(0, 800));
  await writeFile(join(out, 'cout.json'), JSON.stringify(results, null, 1));
} finally { await s.close(); }
