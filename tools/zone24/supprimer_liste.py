"""Quartiers en rangées (zone #24, #29/#30...) : étiquettes des acteurs de modules qui ne sont plus posés dans AUCUNE zone
(modules retirés de la liste de l'utilisateur, variantes non utilisées) et des anciens fichiers d'immeubles d'angle
-> tools/zone24/supprimer.txt (CASA_SUPPRIMER du 1er lot d'import). Les modules (assets/zone24/modules) sont partagés par
toutes les zones (tools/zone24/zones.json) ; chaque module importé a des acteurs étiquetés SM_zone24_modules_<nom>, reposés
à l'import à toutes leurs matrices.
    python tools/zone24/supprimer_liste.py"""
import json
from pathlib import Path
J = Path('C:/dev/game'); ZONES = json.load(open(J / 'tools/zone24/zones.json'))
poses = set()
for z in ZONES:
    f = J / z['assets'] / 'placements.json'
    if f.exists(): poses |= {p['module'] for p in json.load(open(f))['poses']}
tous = sorted(f.stem for f in (J / 'assets/zone24/modules').glob('*.glb'))
sup = ['SM_zone24_modules_' + m for m in tous if m not in poses]
# (2026-11-25) immeubles d'angle : fichiers de secteur d'un passage précédent qui ne sont plus dans coins_ancres.json
for z in ZONES:
    D = J / z['assets'] / 'coins'; CA = D / 'coins_ancres.json'; anc = set(json.load(open(CA))) if CA.exists() else set()
    sup += ['SM_%s_coins_%s' % (z['assets'].split('/')[-1], f.stem) for f in D.glob('coins_*.glb') if f.stem not in anc]
(J / 'tools/zone24/supprimer.txt').write_text(','.join(sup))
print('SUPPRIMER', len(sup), 'acteurs :', ' '.join(m for m in tous if m not in poses))
