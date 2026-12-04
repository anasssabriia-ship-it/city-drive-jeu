# La forêt de petits arbres derrière le mur blanc à gradins (2026-11-14, tools/mur_foret/plan.json) : ajoutée aux
# instances d'Unreal par instances_bin.py. Petits arbres = tree_0 (arbre de rue, 3 morceaux aux mêmes matrices) réduit
# à ~5-6 m ; buissons = tree_9 / tree_10 / tree_11 (buissons des parcs, ~1 m) agrandis à 2,5-4 m.
import json, math, os
import numpy as np
from boulevards import ry, colonne
PLAN = r'C:\dev\game\tools\mur_foret\plan.json'
AUTRES = ['C:/dev/game/tools/mur_vegetalise/instances.json', 'C:/dev/game/tools/corniche_escaliers/instances.json',
          'C:/dev/game/tools/mur_vegetalise/instances_go_slow.json', 'C:/dev/game/tools/grillage_foret/instances.json',
          'C:/dev/game/tools/pont_maison/instances.json',
          'C:/dev/game/tools/complexe_place/instances.json']   # (2026-11-16 : la zone du complexe balnéaire, vidée)

def modifier(modeles, sortes):
    if not os.path.exists(PLAN): return modeles, {}
    pl = json.load(open(PLAN, encoding='utf8'))
    CLOTURE = 'C:/dev/game/assets/hotel_cloture/_vegetation_cloture.json'   # (la clôture de l'hôtel : végétation de ~6 m)
    for f_ in (CLOTURE, 'C:/dev/game/assets/hotel_cloture/_vegetation_mur.json'):   # (2026-11-15 : + le mur de Gusto)
        if os.path.exists(f_):
            v = json.load(open(f_)); pl['arbres'] += v['arbres']; pl['buissons'] += v['buissons']
            pl.setdefault('_sans_tronc', []).extend(v.get('arbres_sans_tronc', [])); pl.setdefault('_retirer', []).extend(v.get('retirer', []))
    gab = {}
    for n, m in modeles:
        so = sortes.get(n)
        if so in ('tree_0', 'tree_9', 'tree_10', 'tree_11'): gab.setdefault(so, []).append((n, np.array(m[0], float).reshape(4, 4).T))
    # (2026-11-14) autres plans : le mur végétalisé (arbres, haies, palmiers derrière) et les escaliers de la corniche
    # ('poses' : sorte, x, z, hauteur absolue, lacet absolu, échelle ; 'retirer' : polygones où ôter certaines sortes)
    poses, retirer = [], []
    for f in AUTRES:
        if not os.path.exists(f): continue
        v = json.load(open(f, encoding='utf8'))
        pl['arbres'] += v.get('arbres', []); pl['buissons'] += v.get('buissons', [])
        poses += [['tree_8', x, z, None, yaw, k] for x, z, yaw, k in v.get('palmiers', [])]
        poses += v.get('poses', []); retirer += v.get('retirer', [])
        pl.setdefault('_sans_tronc', []).extend(v.get('arbres_sans_tronc', []))
    retirer += pl.get('_retirer', [])
    for so in ('tree_8',):
        for n, m in modeles:
            if sortes.get(n) == so and n not in [g[0] for g in gab.get(so, [])]:   # (2026-11-16 : toutes les pièces : tronc + couronne ; la 1re seule flottait)
                gab.setdefault(so, []).append((n, np.array(m[0], float).reshape(4, 4).T))
    ajout = {}
    TRONC = 'SM_I_1oxj1n'   # (2026-11-16) pièce « tronc » de tree_0 (écorce, 0-9 m) ; les deux autres = la couronne (4,3-9,5 m)
    def poser(so, x, z, yaw, k, h=None, absolu=False, sans_tronc=False):
        for n, A in gab.get(so, []):
            if sans_tronc and TRONC in n: continue
            L = A.copy(); y0 = L[1, 3] if h is None else h; L[:3, 3] = 0
            if absolu:                                   # lacet du gabarit retiré : yaw est le lacet final
                t0 = math.atan2(L[0, 2], L[0, 0]); L = ry(-t0) @ L
            if isinstance(k, (list, tuple)): L[:3, :3] = np.diag([k[0], k[1], k[0]]) @ L[:3, :3]   # (élancé : large, haut)
            else: L[:3, :3] *= k
            if sans_tronc: y0 = y0 - L[1, 1] * 400.0     # (couronne posée au sol : son bas est à ~430 unités du mesh)
            M = ry(yaw); M[:3, 3] = (x, y0, z)
            ajout.setdefault(n, []).append(colonne(M @ L))
    for a_ in pl['arbres']: poser('tree_0', a_[0], a_[1], a_[2], a_[3] if len(a_) < 5 else (a_[3], a_[4]))   # (5e valeur : échelle verticale)
    # (2026-11-16, l'utilisateur : « coupe les troncs, qu'ils ressemblent à des buissons ») couronnes de tree_0 posées au sol
    for a_ in pl.get('_sans_tronc', []): poser('tree_0', a_[0], a_[1], a_[2], a_[3] if len(a_) < 5 else (a_[3], a_[4]), sans_tronc=True)
    # (2026-11-14) les haies tree_10 / tree_11 ajoutées apparaissaient en l'air en jeu (même à l'échelle 1) : elles sont
    # modélisées à part (tools/unreal/haies_glb.py -> assets/*/haies.glb) ; ici seulement les autres plantes
    for x, z, yaw, k, so in pl['buissons']:
        if so not in ('tree_10', 'tree_11'): poser(so, x, z, yaw, k)
        else: poser('tree_9', x, z, yaw, k * .45)      # (2026-11-15, l'utilisateur : plus de blocs de haie -> buissons fleuris)
    for so, x, z, h, yaw, k in poses: poser(so, x, z, yaw, k, h, absolu=True)
    # retraits (avant d'ajouter : les ajouts ne sont jamais retirés)
    import shapely
    from shapely.geometry import Polygon
    n_ret = 0; sortie = []
    for n, m in modeles:
        so = sortes.get(n)
        zones = [Polygon(r['poly']) for r in retirer if so in r['sortes'] or '*' in r['sortes']]   # ('*' : toutes les sortes)
        if zones and m:
            T = np.array(m, float)[:, [12, 14]]
            garde = ~np.any([shapely.contains_xy(z_, T[:, 0], T[:, 1]) for z_ in zones], axis=0)
            n_ret += int((~garde).sum()); m = [x for x, g in zip(m, garde) if g]
        sortie.append((n, m + ajout.get(n, [])))
    print('forêt du mur blanc + mur végétalisé + escaliers :', len(pl['arbres']), 'arbres,', len(pl['buissons']), 'buissons,', len(poses), 'posés ;', n_ret, 'instances retirées')
    return sortie, {}
