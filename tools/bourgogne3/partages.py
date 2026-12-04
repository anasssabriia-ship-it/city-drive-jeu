"""Bourgogne 3 (2026-11-27) : fichiers partagés mis à jour (idempotent ; sauvegardes .avant_bourgogne3 au premier passage) :
  - tools/zone24/zones.json : + zone « bourgogne3 » (retirer.py, manifeste.py, instances_gc.py la lisent) ;
  - assets/bourgogne_retouches/reperes.json : abtal (#5 d'hier) et cloture_metal (#1 d'hier) retirés (remplacés par
    assets/bourgogne3/abtal_rouge.glb et palissade_6.glb, repères de la zone bourgogne3) ;
  - assets/bourgogne2/reperes.json : mur_19 retiré (remplacé par assets/bourgogne3/mur_5.glb).
ATTENTION : relancer tools/bourgogne_retouches/placer.py ou tools/bourgogne2/placer.py remettrait ces repères (refaire ce script).
Acteurs Unreal à supprimer (étiquettes) : écrits dans tools/bourgogne3/supprimer.txt (lu par run.ps1 -> CASA_SUPPRIMER).
    python tools/bourgogne3/partages.py"""
import json, shutil
from pathlib import Path
J = Path('C:/dev/game')
def sauve(f):
    sv = f.with_name(f.name + '.avant_bourgogne3')
    if not sv.exists(): shutil.copy2(f, sv)
Z = J / 'tools/zone24/zones.json'; sauve(Z); zs = json.load(open(Z))
if not any(z['nom'] == 'bourgogne3' for z in zs):
    zs.append(dict(nom='bourgogne3', json='comparaisons/bourgogne3_20261127/bourgogne3.json', assets='assets/bourgogne3', comparaisons='comparaisons/bourgogne3_20261127'))
    json.dump(zs, open(Z, 'w'), indent=1)
print('zones :', [z['nom'] for z in zs])
RETIRES = {'assets/bourgogne_retouches/reperes.json': ('assets/bourgonne/abtal.glb', 'assets/bourgogne_retouches/cloture_metal.glb'),
           'assets/bourgogne2/reperes.json': ('assets/bourgogne2/mur_19.glb',)}
nom_asset = lambda s: ''.join(c if c.isalnum() or c == '_' else '_' for c in s)[:60]   # (tools/unreal/import_ville.py)
sup = []
for f, urls in RETIRES.items():
    F = J / f; sauve(F); R = json.load(open(F)); n0 = len(R['reperes'])
    R['reperes'] = [r for r in R['reperes'] if r['url'] not in urls]
    json.dump(R, open(F, 'w'), indent=1); print(f, ': %d -> %d repères' % (n0, len(R['reperes'])))
    sup += ['SM_' + nom_asset(u.replace('assets/', '').replace('.glb', '').replace('/', '_')) for u in urls]
(J / 'tools/bourgogne3/supprimer.txt').write_text(','.join(sup)); print('acteurs à supprimer :', ','.join(sup))
