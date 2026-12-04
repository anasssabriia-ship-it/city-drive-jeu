// Lance le jeu, évalue le JS d'un fichier dans la page et affiche le résultat (JSON).
//   node tools/unreal/sonde.mjs fichier.js [query]
import { readFile } from 'node:fs/promises';
import { lancerJeu } from './jeu_cdp.mjs';

const [fichier, query = 'ktx2=0'] = process.argv.slice(2);
const jeu = await lancerJeu({ query, port: Number(process.env.PORT_CDP ?? 9251) });
console.error(`chargé en ${jeu.secondes.toFixed(0)} s`);
try {
  const r = await jeu.eval(`(async () => { ${await readFile(fichier, 'utf8')} })()`, 600000);
  console.log(JSON.stringify(r, null, 1));
} finally { await jeu.fermer(); }
