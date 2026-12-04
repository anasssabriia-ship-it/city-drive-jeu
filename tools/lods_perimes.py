"""Versions de loin des bâtiments (assets/building_lods, au-delà de ~180 m) périmées : modèle source changé depuis leur
calcul (empreinte sourceSha256 de index.json). Sans option : la liste. --refaire : les anciennes mises de côté dans
render-backups/building_lods_perimes_<date>/, recalculées par tools/build_building_lods.py, index.json mis à jour.
À lancer après avoir reconstruit un modèle qui a une version de loin (2026-11-09 : 7 étaient périmées, dont la
corniche d'Aïn Diab, le Bellevue et la rangée « Restaurant le »).
    python3 tools/lods_perimes.py [--refaire]"""
import json, hashlib, os, shutil, subprocess, sys, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; os.chdir(ROOT)
IDX = Path('assets/building_lods/index.json'); I = json.loads(IDX.read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bad = [s for s, v in I.items() if Path(s).exists() and sha(s) != v.get('sourceSha256')]
print(f'{len(I)} versions de loin, {len(bad)} périmées'); [print('  ', s) for s in bad]
if '--refaire' not in sys.argv or not bad: sys.exit(0)
B = Path(f'render-backups/building_lods_perimes_{datetime.date.today():%Y%m%d}'); B.mkdir(parents=True, exist_ok=True)
cand = []
for s in bad:
    out = I[s]['url']
    if Path(out).exists(): shutil.move(out, B / f'{Path(out).stem}_{datetime.datetime.now():%H%M%S}.glb')
    cand.append({'url': s, 'output': out})
(B / 'candidates.json').write_text(json.dumps(cand, indent=1))
subprocess.run(['blender', '-b', '-t', '4', '--python', 'tools/build_building_lods.py', '--', str(B / 'candidates.json'), str(B / 'report.json')], check=True,
               stdout=subprocess.DEVNULL)
for row in json.loads((B / 'report.json').read_text()):
    if row['status'] != 'ok': print('ÉCHEC', row['url'], row.get('error')); continue
    I[row['url']].update(sourceSha256=row['sourceSha256'], before=row['before'], after=row['after'])
IDX.write_text(json.dumps(I, indent=2) + '\n')
print('refaites ; périmées restantes :', sum(1 for s, v in I.items() if Path(s).exists() and sha(s) != v['sourceSha256']))
