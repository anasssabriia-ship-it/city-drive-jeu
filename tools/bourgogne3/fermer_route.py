"""Bourgogne 3 (2026-11-27, #4) : l'impasse retirée des tuiles (« t'as pas supprimé la route ») est aussi fermée à la
circulation : tronçon 26053 de assets/roads.json (largeur 8 m, de la grande rue (-696,8 ; 469,2) vers le sud puis le
sud-ouest jusqu'à (-756,5 ; 529,5) : c'est aussi l'ancienne route #18 de Bourgogne, où les voitures passaient encore).
Ajouté à export_unreal/routes_fermees.json ('fermes' + clé 'bourgogne3_20261127' ; sauvegarde .avant_bourgogne3, idempotent),
puis tools/unreal/routes_bin.py réécrit C:/dev/Casa/Donnees/routes.bin (sauvegarde routes.bin.bak-20261127-bourgogne3) ;
un tronçon fermé a une largeur 0 : ACasaCirculation et CasaPietons l'ignorent.
Le réseau des piétons (pietons_reseau.bin, tools/pietons/reseau_pietons.py, toute la ville) n'est PAS recalculé.
    python tools/bourgogne3/fermer_route.py"""
import json, shutil, subprocess, sys
from pathlib import Path
J = Path('C:/dev/game'); F = J / 'export_unreal/routes_fermees.json'; TRONCONS = [26053]
r = json.load(open(J / 'assets/roads.json', encoding='utf8'))
for k in TRONCONS:                                                    # (garde-fou : le tronçon est bien celui de l'impasse)
    p = r['edges'][k][5:]; x0, z0 = p[0] / 10, p[1] / 10
    assert abs(x0 + 696.8) < 1.5 and abs(z0 - 469.2) < 1.5, ('tronçon %d inattendu' % k, x0, z0)
sv = F.with_name(F.name + '.avant_bourgogne3')
if not sv.exists(): shutil.copy2(F, sv)
d = json.load(open(F)); avant = len(d['fermes'])
d['fermes'] = sorted(set(d['fermes']) | set(TRONCONS)); d['bourgogne3_20261127'] = TRONCONS
json.dump(d, open(F, 'w'))
print('fermés : %d -> %d' % (avant, len(d['fermes'])))
RB = Path('C:/dev/Casa/Donnees/routes.bin'); bak = RB.with_name('routes.bin.bak-20261127-bourgogne3')
if not bak.exists(): shutil.copy2(RB, bak)
subprocess.run([sys.executable, str(J / 'tools/unreal/routes_bin.py')], check=True)
