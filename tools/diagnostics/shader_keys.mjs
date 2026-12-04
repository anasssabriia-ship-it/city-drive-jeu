// Which program cache keys differ between CITY.precompile and the real draw (spawn near a landmark, walk to it)
import {writeFile} from 'node:fs/promises';import {resolve,join} from 'node:path';
import {launchGame,pause} from './gameSession.mjs';
const out=resolve('render-backups/trajet_valanfa_20261102/keys');
const s=await launchGame(out,{spawnPoint:process.env.AT??'-2300,-60'});const {page}=s;
try{
 await page.eval(`(()=>{const r=game.renderer;window.keyLog=[];let inCompile=0;const c=r.compile.bind(r);r.compile=function(...a){inCompile++;try{return c(...a)}finally{inCompile--}};
  let n=r.info.programs.length;const ren=game.graphics.render.bind(game.graphics);
  const check=(via)=>{const P=r.info.programs;for(;n<P.length;n++)keyLog.push({via,name:P[n].name,key:P[n].cacheKey})};
  r.compile=function(...a){const res=c(...a);check('precompile');return res};
  game.graphics.render=function(...a){const x=ren(...a);check('draw');return x};return n})()`);
 const target=(process.env.TO??'-2472,103').split(',').map(Number);
 await page.eval(`(async()=>{game.player.position.set(${target[0]},40,${target[1]});await game.city.loadAround(game.player.position,150);})()`,120000);
 await pause(4000);
 const log=await page.eval('keyLog');await writeFile(join(out,'keys.json'),JSON.stringify(log,null,1));
 console.log('programs',log.length,log.filter(l=>l.via==='draw').length,'at draw');
}finally{await s.close()}
