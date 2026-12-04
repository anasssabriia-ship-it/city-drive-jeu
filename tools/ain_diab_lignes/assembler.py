"""Marquage de la corniche d'Aïn Diab (2026-11-23) -> geometrie.json pour tools/promenade_hassan2/blender_marquages.py :
  - lignes de la corniche = celles de tools/corniche_elargie/build_route.py (4 voies à sens unique, rives, anneau ; validées
    par l'utilisateur le 08/11), reprises des repères traités route_0..3 (nœuds markings_*) et posées 1,5 cm plus haut
    (dans Unreal elles s'affichaient pâles, presque effacées ; les anciennes sont masquées par masquer_anciennes.py) ;
  - passages piétons + plateaux rouges de tools/el_hank/routes.py (geometrie_routes_py.json, lancé avec preparer.py)
    gardés dans le couloir de la corniche (axe ± 16 m) : bandes zébrées (côtés >= 0,3 m) et plateaux ; ses lignes de
    voie y sont écartées (celles de la corniche restent).
    python tools/ain_diab_lignes/assembler.py"""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import LineString, Point
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB
ICI = Path(__file__).parent; EX = Path('C:/dev/game/export_unreal'); LEVE = 0.015
man = json.loads((EX / 'manifeste.json').read_text(encoding='utf8')); blanc = []
for r in man['reperesTraites']:
    if 'corniche_elargie/route_' not in r['source']: continue
    o = r['origine']
    for node, prim, P, ids in GLB(EX / r['fichier']).geometry((0, 0, 0)):
        if not node.startswith('markings'): continue
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        for t in I: blanc.append([(P[k][0] + o[0], P[k][2] + o[2], P[k][1] + o[1] + LEVE, 0.0, 0.0) for k in t])
n_corn = len(blanc)
axe = LineString(json.loads(Path('C:/dev/game/tools/corniche_elargie/route.json').read_text())['line'])
C = axe.buffer(16); shapely.prepare(C)
G = json.loads((ICI / 'geometrie_routes_py.json').read_text())['geometrie']
def dedans(t): return C.contains(Point(np.mean([v[0] for v in t]), np.mean([v[1] for v in t])))
def cote_min(t): return min(np.hypot(t[i][0] - t[i - 1][0], t[i][1] - t[i - 1][1]) for i in range(3))
zebre = [t for t in G['blanc'] if dedans(t) and cote_min(t) >= 0.3]
plat = [t for t in G['plateau'] if dedans(t)]
json.dump(dict(geometrie=dict(blanc=blanc + zebre, plateau=plat, bitume=[])), open(ICI / 'geometrie.json', 'w'))
print('lignes corniche %d tri, zèbres %d tri, plateaux %d tri' % (n_corn, len(zebre), len(plat)))
