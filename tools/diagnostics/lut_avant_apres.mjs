// Captures avec et sans la table de couleurs (touche L), aux mêmes vues (le joueur maintenu sur place).
//   node --experimental-websocket tools/diagnostics/lut_avant_apres.mjs <out_dir> "x,y,z" ...
import {launchGame,pause} from './gameSession.mjs';
const [out, ...views] = process.argv.slice(2);
const s = await launchGame(out);
try {
  await pause(10000);
  const err0 = s.page.events.filter((e) => e.method === 'Runtime.exceptionThrown').length;
  console.log('lut chargée', await s.page.eval('game.graphics.uber.uniforms.lutSize.value'));
  for (const v of views) {
    const [x, y, z] = v.split(',').map(Number);
    for (let i = 0; i < 8; i++) { await s.page.eval(`game.player.position.set(${x}, ${y}, ${z}); 0`); await pause(1000); }
    for (const [k, mix] of [['sans', 0], ['avec', 1]]) {
      await s.page.eval(`game.graphics.setLut(null, ${mix}); game.player.position.set(${x}, ${y}, ${z}); 0`); await pause(600);
      await s.screenshot(`${v.replace(/,/g, '_')}_${k}.png`);
    }
  }
  const errs = s.page.events.filter((e) => e.method === 'Runtime.exceptionThrown').map((e) => e.params.exceptionDetails?.exception?.description?.slice(0, 300));
  console.log('erreurs', errs.length, errs.slice(0, 3), 'avant pause', err0);
  console.log((await s.page.eval(`JSON.stringify(Object.values(game.graphics.uber.material.program ? {} : {}))`)));
} finally { await s.close(); }
