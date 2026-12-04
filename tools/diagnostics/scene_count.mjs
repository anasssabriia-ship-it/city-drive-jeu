// Combien d'objets la scène fait parcourir à three.js à chaque image, par grand groupe (enfants directs de la scène).
//   AT="x,y,z" node tools/diagnostics/scene_count.mjs <out_dir>
import {launchGame,pause} from './gameSession.mjs';
const [out='render-backups/scene_count'] = process.argv.slice(2);
const s = await launchGame(out, {spawnPoint: (process.env.AT ?? '-30,1,-90').split(',').filter((_, i) => i !== 1).join(',')});
try {
  await pause(25000);
  const r = await s.page.eval(`(() => {
    const rows = {};
    let all = 0, autoW = 0, vis = 0;
    for (const top of game.scene.children) {
      let label = top.userData?.def?.url?.split('/').pop() ?? top.name ?? '';
      if (!label) { let m; top.traverse((o) => { if (!m && o.isMesh && o.name) m = o.name; }); label = '(' + top.constructor.name + ') ' + (m ?? ''); }
      label = label.replace(/[0-9_.-]+$/, '').slice(0, 45);
      const e = rows[label] ?? (rows[label] = { roots: 0, nodes: 0, visibleNodes: 0, autoWorld: 0, meshes: 0 });
      e.roots++;
      top.traverse((o) => { e.nodes++; all++; if (o.matrixWorldAutoUpdate) { e.autoWorld++; autoW++; } if (o.isMesh) e.meshes++; });
      top.traverseVisible(() => { e.visibleNodes++; vis++; });
    }
    return { total: all, visibles: vis, autoWorld: autoW, rows: Object.entries(rows).sort((a, b) => b[1].visibleNodes - a[1].visibleNodes).slice(0, 30) };
  })()`);
  console.log('noeuds', r.total, 'visibles (parcourus par le rendu)', r.visibles, 'mis à jour chaque image', r.autoWorld);
  for (const [k, v] of r.rows) console.log(String(v.visibleNodes).padStart(7), String(v.autoWorld).padStart(7), String(v.meshes).padStart(7), String(v.roots).padStart(5), ' ', k);
} finally { await s.close(); }
