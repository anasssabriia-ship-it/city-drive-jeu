// Liste des modèles .glb que le jeu charge ou peut charger (bâtiments en flux compris) -> tools/ktx2_list.json
import {launchGame,pause} from './gameSession.mjs';
import {writeFile} from 'node:fs/promises';
const s = await launchGame('/tmp/claude-1000/-home-videtics/dec12a08-cde9-4cae-a3d6-9248425184eb/scratchpad/listglb');
try {
  await pause(10000);
  const urls = await s.page.eval(`(() => {
    const u = new Set(globalThis.__loadedGlbs);
    const c = game.city; for (const l of c.landmarks ?? []) for (const k of ['url', 'far']) if (l.def?.[k]) u.add(l.def[k]);
    return [...u].map((x) => x.replace(/^\\.?\\//, '').replace(/^app:\\/\\/game\\//, ''));
  })()`);
  const keep = urls.filter((x) => x.endsWith('.glb') && !['collision', '/traffic/', '/characters/'].some((k) => x.includes(k))).sort();
  await writeFile('tools/ktx2_list.json', JSON.stringify(keep, null, 0));
  console.log('modèles', urls.length, 'gardés', keep.length);
} finally { await s.close(); }
