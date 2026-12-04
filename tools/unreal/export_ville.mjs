// Export de la ville vers Unreal (2026-11-12) : lance le jeu, le laisse construire chaque tuile et chaque
// repère comme en jeu (découpes, bâtiments remplacés, textures refaites, matrices Godot), et écrit :
//   export_unreal/tuiles/<tuile>.glb         sol, routes, trottoirs, bâtiments de la carte (coordonnées du monde)
//   export_unreal/reperes_traites/<n>.glb    repères que le jeu modifie (textures refaites, noeuds cachés)
//   export_unreal/modeles/<I_x>.glb          modèles répétés (mobilier, arbres de rue, InstancedMesh)
//   export_unreal/textures/<id>.png          images sans fichier d'origine (faites dans le jeu, tirées des glb)
//   export_unreal/manifeste.json             repères (glb d'origine + matrice), tuiles, instances, matériaux
// Coordonnées du jeu : mètres, Y en haut (three.js). La conversion vers Unreal est faite à l'import
// (tools/unreal/import_ville.py).
//   node tools/unreal/export_ville.mjs [--zone x0,z0,x1,z1] [--sans-tuiles] [--sans-reperes] [--sortie dossier]
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { lancerJeu } from './jeu_cdp.mjs';

const args = process.argv.slice(2);
const opt = (k, d = null) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const SORTIE = resolve(opt('--sortie', 'export_unreal'));
const ZONE = opt('--zone')?.split(',').map(Number) ?? null;   // x0,z0,x1,z1 (coordonnées du jeu)
const dansZone = (b) => !ZONE || (b[1] >= ZONE[0] && b[0] <= ZONE[2] && b[3] >= ZONE[1] && b[2] <= ZONE[3]);

const t0 = Date.now();
const log = (...a) => console.log(`[${((Date.now() - t0) / 1000).toFixed(0).padStart(5)} s]`, ...a);

const jeu = await lancerJeu({ query: 'ktx2=0' });
log(`jeu chargé en ${jeu.secondes.toFixed(0)} s`);

async function ecrireBlob(ref, chemin) {
  const MORCEAU = 8 << 20;
  const parts = [];
  for (let d = 0; d < ref.octets; d += MORCEAU) parts.push(Buffer.from(await jeu.eval(`__unreal.morceau(${ref.id}, ${d}, ${MORCEAU})`), 'base64'));
  await jeu.eval(`__unreal.liberer(${ref.id})`);
  await mkdir(dirname(chemin), { recursive: true });
  await writeFile(chemin, Buffer.concat(parts));
}

// Textures sans fichier d'origine : extraites dès que l'objet qui les porte est exporté (après, le jeu peut les
// avoir libérées de la carte graphique en déchargeant la tuile)
let texturesRatees = 0;
async function extraireTextures() {
  for (const cle of await jeu.eval('__unreal.texturesAExtraire()', 120000)) {
    let e;
    try { e = await jeu.eval(`__unreal.extraireTexture(${JSON.stringify(cle)})`, 600000); }
    catch (err) { log(`texture ${cle} : ${err.message}`); texturesRatees++; continue; }
    if (e.erreur) { log(`texture ${cle} : ${e.erreur}`); texturesRatees++; continue; }
    await ecrireBlob(e.glb, join(SORTIE, e.chemin));
  }
}

const manifeste = {
  _doc: 'tools/unreal/export_ville.mjs : la ville du jeu pour Unreal. Coordonnées du jeu (m, Y en haut, three.js). Matrices 4x4 colonne par colonne. Tuiles et repères traités : glb centrés sur leur « origine » (à ajouter pour les poser).',
  date: new Date().toISOString(), zone: ZONE,
  tuiles: [], reperes: [], reperesTraites: [], modeles: [], sortesProps: {}, textures: {},
};
try {
  const info = await jeu.eval(`(async () => { ${await readFile(resolve('tools/unreal/page_export.js'), 'utf8')} })()`, 120000);
  log(`${info.tuiles} tuiles, ${info.reperes} repères`);

  // Repères : glb d'origine + matrice, ou exportés tels qu'affichés quand le jeu les modifie
  const reperes = await jeu.eval('__unreal.listeReperes()');
  for (const r of reperes) {
    const b = r.bornes;
    if (b && !dansZone([b[0][0], b[1][0], b[0][2], b[1][2]])) continue;
    if (!r.traite) { manifeste.reperes.push({ url: r.url, matrice: r.matrice, bornes: r.bornes }); continue; }
    if (args.includes('--sans-reperes')) continue;
    const e = await jeu.eval(`__unreal.exporterRepere(${r.i})`, 600000);
    if (!e.glb) { log(`repère ${r.url} : vide`); continue; }
    const nom = `${String(r.i).padStart(3, '0')}_${r.url.split('/').pop().replace(/\.glb$/, '')}`;
    await ecrireBlob(e.glb, join(SORTIE, 'reperes_traites', nom + '.glb'));
    manifeste.reperesTraites.push({ fichier: `reperes_traites/${nom}.glb`, origine: e.origine, source: r.url, bornes: r.bornes, retexture: r.retexture, hideNodes: r.hideNodes });
    await extraireTextures();
    log(`repère traité ${nom} (${e.maillages} maillages, ${(e.glb.octets / 1e6).toFixed(1)} Mo)`);
  }
  log(`${manifeste.reperes.length} repères posés depuis leur glb, ${manifeste.reperesTraites.length} exportés`);

  // Tuiles
  if (!args.includes('--sans-tuiles')) {
    const index = JSON.parse(await readFile(resolve('assets/casablanca_tiles/tiles.json'), 'utf8')).tiles
      .filter((t) => dansZone([t.minX, t.maxX, t.minZ, t.maxZ]));
    for (const [k, t] of index.entries()) {
      const e = await jeu.eval(`__unreal.exporterTuile(${JSON.stringify(t.file)})`, 900000);
      Object.assign(manifeste.sortesProps, e.sortes);
      if (!e.glb) { await jeu.eval(`__unreal.dechargerTuile(${JSON.stringify(t.file)})`); continue; }
      const nom = t.file.replace(/\.glb$/, '');
      await ecrireBlob(e.glb, join(SORTIE, 'tuiles', nom + '.glb'));
      manifeste.tuiles.push({ fichier: `tuiles/${nom}.glb`, origine: e.origine, bornes: [t.minX, t.maxX, t.minZ, t.maxZ] });
      await extraireTextures();
      await jeu.eval(`__unreal.dechargerTuile(${JSON.stringify(t.file)})`);
      log(`tuile ${k + 1}/${index.length} ${nom} : ${e.maillages} maillages, ${(e.glb.octets / 1e6).toFixed(1)} Mo`);
    }
  }

  // Modèles répétés et leurs instances
  if (args.includes('--systemes')) {
    // bâtiments détaillés, terre-pleins, garde-corps, école (construits au chargement, hors tuiles et repères)
    const e = await jeu.eval('__unreal.exporterSystemes()', 600000);
    Object.assign(manifeste.sortesProps, e.sortes);
    for (const f of e.fixes) {
      await ecrireBlob(f.glb, join(SORTIE, 'reperes_traites', 'sys_' + f.nom + '.glb'));
      manifeste.reperesTraites.push({ fichier: `reperes_traites/sys_${f.nom}.glb`, origine: f.origine, source: 'systeme:' + f.nom, bornes: f.bornes });
    }
    log('systèmes :', JSON.stringify(e.compte), e.fixes.length, 'corps fixes');
    await extraireTextures();
  }
  for (const m of await jeu.eval('__unreal.exporterModeles()', 600000)) {
    await ecrireBlob(m.glb, join(SORTIE, 'modeles', m.nom + '.glb'));
    manifeste.modeles.push({ nom: m.nom, fichier: `modeles/${m.nom}.glb`, sorte: manifeste.sortesProps[m.nom] ?? null, instances: m.instances });
  }
  log(`${manifeste.modeles.length} modèles répétés`);

  for (const e of await jeu.eval('__unreal.exporterEtalonnage()')) await ecrireBlob(e.glb, join(SORTIE, 'etalonnage', `cube_${e.axe}.glb`));

  await extraireTextures();
  log(`textures extraites (ratées : ${texturesRatees})`);
  const tables = await jeu.eval('__unreal.tables()', 600000);
  await ecrireBlob(tables.materiaux, join(SORTIE, 'materiaux.json'));
  manifeste.materiaux = JSON.parse(await readFile(join(SORTIE, 'materiaux.json'), 'utf8'));
  await ecrireBlob(tables.instances, join(SORTIE, 'instances.json'));
  manifeste.instances = 'instances.json';
  await writeFile(join(SORTIE, 'manifeste.json'), JSON.stringify(manifeste, null, 1));
  log(`fini : ${manifeste.tuiles.length} tuiles, ${Object.keys(manifeste.materiaux).length} matériaux → ${SORTIE}`);
} finally {
  await jeu.fermer();
}
