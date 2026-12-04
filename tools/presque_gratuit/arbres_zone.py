"""Anfa Place / El Hank (2026-11-23, l'utilisateur : « toute cette zone qu'on a travaillée, il n'y a pas d'arbres : supprime
les arbres et remplace les palmiers par des palmiers des Canaries ») — zone = secteurs A, B, C, D de tools/anfa_villas
+ El Hank (X -3850..-1013, Y -984..1210, voir ZONES). Dans instances.bin :
  - arbres retirés : tree_0 (arbre de rue feuillu), tree_4 / tree_5 (ficus), pins de Norfolk (SM_ClotureJardin_PinNorfolk) ;
  - palmiers remplacés à la même place par SM_ClotureJardin_PalmierCanaries (sorte tree_canaries_zone, ~9 à 13 m, lacet
    au hasard) : tree_1 / tree_2 / tree_3 (palmier royal), tree_6 / tree_7 (Washingtonia), tree_8 (dattier),
    tree_17 / tree_18 / tree_villa_rue (palmier de la corniche), tree_complexe_balneaire ;
  - gardés : haies (tree_villa_haies, tree_10/11), buissons (tree_9 ixora), grilles d'arbres (tree_pit), palmiers des
    Canaries déjà posés, rochers.
Rejouable SEULEMENT depuis la chaîne (fin de murs_hauts.py, après piscines.py) : relancé seul sur un fichier déjà traité,
il ne retrouve plus les palmiers d'origine et retire les palmiers des Canaries posés (repartir de *.bak-20261123-arbres).    python tools/presque_gratuit/arbres_zone.py"""
from pathlib import Path
import sys, math
import numpy as np, shapely
from shapely.geometry import box
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
sys.path.insert(0, r'C:\dev\game\tools\complexe_balneaire_2'); from instances import ecrire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); SORTE = 'tree_canaries_zone'
ZONES = [(-3136, -327, -1994, 239), (-3842, 726, -2892, 1203), (-3276, 528, -2329, 999), (-3410, 165, -2267, 731),   # A B C D
         (-2650, -984, -1013, -173)]                                                                                # El Hank
ARBRES = {'tree_0', 'tree_4', 'tree_5'}
PALMIERS = {'tree_1', 'tree_2', 'tree_3', 'tree_6', 'tree_7', 'tree_8', 'tree_17', 'tree_18', 'tree_villa_rue', 'tree_complexe_balneaire'}

# (2026-11-23, « il y a toujours quelques arbres sur la route près d'El Hank ») : arbres / palmiers posés SUR une chaussée
# (roads_* des tuiles, bords exclus de 0,5 m) retirés autour d'El Hank ; chaussées en cache (chaussees_elhank.pkl)
CADRE_ROUTE = (-2750, -1050, -950, 0)
def chaussees():
    import pickle, json
    f = Path(__file__).with_name('chaussees_elhank.pkl')
    if f.exists(): return pickle.loads(f.read_bytes())
    sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
    from shapely.geometry import Polygon
    EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); x0, y0, x1, y1 = CADRE_ROUTE; tr = []
    for t in man['tuiles']:
        b = t['bornes']
        if b[1] < x0 or b[0] > x1 or b[3] < y0 or b[2] > y1: continue
        o = t['origine']
        for node, prim, P, I in GLB(EX / t['fichier']).geometry((0, 0, 0)):
            n = node.lower()
            if 'roads_' not in n or any(k in n for k in ('footway', 'pedestrian', 'path', 'steps', 'track')): continue
            tr += [g for g in (Polygon([(P[k][0] + o[0], P[k][2] + o[2]) for k in q]) for q in I) if g.area > 1e-3]
    z = shapely.union_all(tr).buffer(-0.5); f.write_bytes(pickle.dumps(z)); return z

def appliquer(chemin=BIN):
    Z = shapely.union_all([box(*b) for b in ZONES]); shapely.prepare(Z)
    tete, groupes = lire(chemin.read_bytes()); out = []; palmes = {}; st = dict(arbres=0, palmiers=0, pins=0)
    for (a, b), m in groupes:
        if b == SORTE: continue
        if len(m) and (b in ARBRES or b in PALMIERS or a == 'SM_ClotureJardin_PinNorfolk'):
            dedans = shapely.contains_xy(Z, m[:, 9] / 100, m[:, 10] / 100)
            if dedans.any():
                if b in PALMIERS:                      # un arbre = plusieurs morceaux (groupes) à la même place : une seule fois
                    for p in m[dedans, 9:12]: palmes[(round(float(p[0])), round(float(p[1])))] = p
                    st['palmiers'] += int(dedans.sum())
                elif a == 'SM_ClotureJardin_PinNorfolk': st['pins'] += int(dedans.sum())
                else: st['arbres'] += int(dedans.sum())
                m = m[~dedans]
        out.append(([a, b], m))
    rng = np.random.default_rng(1123); rows = []
    for (x, y), p in sorted(palmes.items()):
        k = rng.uniform(0.9, 1.3); t = rng.uniform(0, 2 * math.pi); r = np.zeros(12, '<f4')
        r[0:3] = (k * math.cos(t), k * math.sin(t), 0); r[3:6] = (-k * math.sin(t), k * math.cos(t), 0); r[6:9] = (0, 0, k)
        r[9:12] = p; rows.append(r)
    if rows: out.append((['SM_ClotureJardin_PalmierCanaries', SORTE], np.array(rows, '<f4')))
    R = chaussees(); shapely.prepare(R); st['sur_la_chaussee'] = 0; out2 = []
    for (a, b), m in out:
        if len(m) and b.startswith('tree') and 'rocher' not in b and b != 'tree_pit':
            dans = shapely.contains_xy(R, m[:, 9] / 100, m[:, 10] / 100); st['sur_la_chaussee'] += int(dans.sum()); m = m[~dans]
        out2.append(([a, b], m))
    out = out2
    ecrire(chemin, tete, out); st['palmiers_canaries_poses'] = len(rows); print('arbres de la zone :', st); return st
if __name__ == '__main__': appliquer()
