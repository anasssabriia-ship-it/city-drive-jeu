"""Bourgogne 4 (2026-11-27) : fichiers partagés mis à jour (idempotent ; sauvegarde .avant_bourgogne4 au premier passage) :
  - tools/zone24/zones.json : + zone « bourgogne4 » (retirer.py, manifeste.py, instances_gc.py la lisent).
Aucun repère des zones bourgogne / bourgogne2 / bourgogne3 n'est recouvert (placer.py ne pose jamais sur leurs emprises) :
rien à retirer de leurs reperes.json.
    python tools/bourgogne4/partages.py"""
import json, shutil
from pathlib import Path
J = Path('C:/dev/game')
Z = J / 'tools/zone24/zones.json'; sv = Z.with_name(Z.name + '.avant_bourgogne4')
if not sv.exists(): shutil.copy2(Z, sv)
zs = json.load(open(Z))
if not any(z['nom'] == 'bourgogne4' for z in zs):
    zs.append(dict(nom='bourgogne4', json='comparaisons/bourgogne4_20261127/bourgogne4.json', assets='assets/bourgogne4', comparaisons='comparaisons/bourgogne4_20261127'))
    json.dump(zs, open(Z, 'w'), indent=1)
print('zones :', [z['nom'] for z in zs])
