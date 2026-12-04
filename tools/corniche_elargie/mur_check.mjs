// The wall's line cut where a landmark of the game stands on it (glued to it): mur_plan.json -> mur_plan_cut.json.
// Every 0.5 m along each line, a ray down through the landmarks' footprints (their BVH); a hit above 1 m blocks.
//   node tools/corniche_elargie/mur_check.mjs
import {launchGame} from '../diagnostics/gameSession.mjs';
import {readFileSync, writeFileSync} from 'node:fs';
const plan = JSON.parse(readFileSync('tools/corniche_elargie/mur_plan.json', 'utf8'));
const pts = [];
plan.lines.forEach((l, li) => {
  for (let k = 0; k < l.length - 1; k++) {
    const [ax, az] = l[k], [bx, bz] = l[k + 1], L = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.ceil(L / 0.5));
    for (let j = 0; j < n; j++) pts.push([ax + (bx - ax) * j / n, az + (bz - az) * j / n, li]);
  }
  pts.push([...l.at(-1), li]);
});
const s = await launchGame('/tmp/claude-1000/-home-videtics/258e9995-7e88-4875-9958-e71f7a8b967c/scratchpad/murcheck', { spawnPoint: '-3750,1000' });
try {
  const blocked = await s.page.eval(`import('three').then(T=>{const P=${JSON.stringify(pts)};const ray=new T.Ray(new T.Vector3(),new T.Vector3(0,-1,0));
    const out=new Array(P.length).fill(0);const skip=/corniche_elargie\\/route_|parking_megarama|stations\\/signs/;
    for(const l of game.city.landmarks){if(!l.bvh||!l.bounds||skip.test(l.def.url))continue;const b=l.bounds;
      for(let i=0;i<P.length;i++){const q=P[i];if(out[i]||q[0]<b.min.x-.3||q[0]>b.max.x+.3||q[1]<b.min.z-.3||q[1]>b.max.z+.3)continue;
        for(const [dx,dz] of [[0,0],[.3,0],[-.3,0],[0,.3],[0,-.3]]){ray.origin.set(q[0]+dx,1e4,q[1]+dz);const h=l.bvh.raycastFirst(ray,T.DoubleSide);if(h&&h.point.y>1.0){out[i]=l.def.url;break}}}}
    return out})`, 300000);
  // split the lines at blocked points
  const lines = [], why = {};
  let cur = [], li = -1;
  pts.forEach((q, i) => {
    if (q[2] !== li) { if (cur.length > 6) lines.push(cur); cur = []; li = q[2]; }
    if (blocked[i]) { why[blocked[i]] = (why[blocked[i]] ?? 0) + 1; if (cur.length > 6) lines.push(cur); cur = []; }
    else cur.push([Math.round(q[0] * 100) / 100, Math.round(q[1] * 100) / 100]);
  });
  if (cur.length > 6) lines.push(cur);
  writeFileSync('tools/corniche_elargie/mur_plan_cut.json', JSON.stringify({ _doc: 'mur_check.mjs: mur_plan.json cut at the landmarks', lines }));
  console.log('lines', lines.length, 'blocked by', JSON.stringify(why));
} finally { await s.close(); }
