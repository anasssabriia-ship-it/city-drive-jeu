"""Clôtures des villas « AjoutsAnfa » de Codex (resultats_codex/villas_manquantes_anfa_20261119), 2026-11-23 — l'utilisateur :
« les dernières villas ajoutées n'ont pas de clôtures palmiers comme les autres ». Les maisons et leurs jardins sont dans le
jeu (558 maisons, cellules AjoutsAnfa_*), mais ni portail, ni muret, ni haie, ni palmier : les instances calculées par
Codex (nouvelles_instances.json) n'ont jamais été versées. On les verse, mises à l'état final des villas des zones rouges
(adapter_claude.py + haies_taillees + murs_hauts + jardins_zones) :
  - Mur -> MurBas (blanc / blanc cassé / beige par villa), hauteur x1,35 ; Pilier -> PilierChapeau (même teinte) ;
  - sur chaque muret une haie bombée (dessus à ~2,1 m) ; côté rue (Couronne / Retombée de Codex) lierre retombant ;
  - portails Entree_XX tels quels ; massifs -> agaves / crotons ; palmiers du jardin -> palmiers des Canaries ;
  - couronne de palmiers des Canaries le long de la clôture (tous les ~6,5 m, 1,6 m du bord) + buisson doré un sur deux,
    comme tools/villas_reference/jardins_zones.py.
Seulement pour les villas encore en jeu ; un muret à moins de 0,5 m d'un muret existant (limite partagée avec une villa
déjà close) n'est pas doublé ; rien sous une maison. Sortes *_aa (retirées puis remises : rejouable).
Appelé à la fin de tools/villas_reference/murs_hauts.py (après arbres_zone).
    python tools/retouches_20261123/clotures_ajouts_anfa.py"""
from pathlib import Path
import json, pickle, math, struct, collections, sys
import numpy as np, shapely
from shapely.geometry import shape, Point
from scipy.spatial import cKDTree
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
RA = Path('C:/dev/game/resultats_codex/villas_manquantes_anfa_20261119'); BIN = Path(r'C:\dev\Casa\Donnees\instances.bin')
SORTES = ('kit_cloture_aa', 'median_cloture_jardin_aa', 'median_agave_jardin_aa', 'tree_villa_aa')
H = 1.15 * 1.35

def matrices(rows):
    a = np.array(rows, float); t = np.radians(a[:, 3]); c, s = np.cos(t), np.sin(t); m = np.zeros((len(a), 12), '<f4')
    m[:, 0] = a[:, 4] * c; m[:, 1] = a[:, 4] * s; m[:, 3] = -a[:, 5] * s; m[:, 4] = a[:, 5] * c; m[:, 8] = a[:, 6]; m[:, 9:12] = a[:, :3] * 100
    return m

def appliquer(chemin=BIN):
    tete, groupes = lire(chemin.read_bytes()); groupes = [g for g in groupes if g[0][1] not in SORTES]
    vs = pickle.loads((RA / 'plan_parcelles.pkl').read_bytes())['placed']
    imp = json.loads((chemin.parent / 'villas_cotieres_implantation.json').read_text())
    en_jeu = cKDTree(np.array([h[1:3] for c in imp['cells'] if c['key'].startswith('AjoutsAnfa') for h in c['houses']]) / 100)
    garde = [en_jeu.query(np.array(v['location_unreal_cm'][:2]) / 100)[0] < 0.5 for v in vs]
    polys = [shape(v['parcel']) for v in vs]; corps = [shape(v['body_rectangle']) for v in vs]; arbre = shapely.STRtree(polys)
    maisons = shapely.union_all([c.buffer(0.3) for c, k in zip(corps, garde) if k]); shapely.prepare(maisons)
    murs = [m[:, 9:11] / 100 for (a, b), m in groupes if ('MurBas' in a or a.startswith('SM_ClotureJardin_Mur') or 'HaieBombee' in a) and len(m)]
    kd_murs = cKDTree(np.concatenate(murs))
    G = json.loads((RA / 'nouvelles_instances.json').read_text()); rng = np.random.default_rng(231123)
    teinte = {i: ['', '_Blanc', '_BlancCasse'][int(rng.integers(3))] for i in range(len(vs))}
    N = collections.defaultdict(list); st = collections.Counter()
    def proprio(x, y): return int(arbre.nearest(Point(x, y)))
    for nom, rows in G.items():
        for r in rows:
            x, y, z, yaw, sx, sy, sz = r; i = proprio(x, y)
            if not garde[i] or maisons.contains(Point(x, y)): continue
            if nom.endswith('_Mur') or nom.endswith('_Pilier') or nom.endswith('_Couronne') or nom.endswith('_Retombee'):
                if kd_murs.query_ball_point((x, y), 0.5): st['déjà clos'] += 1; continue
            if nom.endswith('_Mur'):
                N[('SM_ClotureJardin_MurBas' + teinte[i], 'kit_cloture_aa')].append([x, y, .16, yaw, sx, 1, H])
                N[('SM_ClotureJardin_HaieBombee', 'median_cloture_jardin_aa')].append([x, y, 2.08, yaw, sx * 1.165, 1.15, float(rng.uniform(1.6, 1.8))]); st['murets'] += 1
            elif nom.endswith('_Pilier'):
                N[('SM_ClotureJardin_PilierChapeau' + teinte[i], 'kit_cloture_aa')].append([x, y, .16, yaw, 1, 1, H]); st['piliers'] += 1
            elif nom.endswith('_Couronne') or nom.endswith('_Retombee'):
                if rng.random() < .6:
                    N[('SM_ClotureJardin_Lierre' + 'AB'[int(rng.integers(2))], 'median_agave_jardin_aa')].append([x, y, 1.62, yaw, min(sx, 1.0) * .6, 1, .935]); st['lierre'] += 1
            elif 'Entree' in nom:
                N[(nom, 'kit_cloture_aa')].append([x, y, z, yaw, sx, sy, sz]); st['portails'] += 1
            elif nom.endswith('_Massif'):
                if rng.random() < .30: k = max(sx, .25) * rng.uniform(1.7, 2.3); N[('SM_ClotureJardin_Agave', 'median_cloture_jardin_aa')].append([x, y, .17, yaw, k, k, k])
                else: k = max(sx, .25) * rng.uniform(1, 1.25); N[('SM_ClotureJardin_Croton' + 'ABC'[int(rng.integers(3))], 'median_cloture_jardin_aa')].append([x, y, .17, yaw, k, k, k * 1.1])
                st['massifs'] += 1
            elif nom == 'palmiers':
                k = sx * 11.067 / 10.04; N[('SM_ClotureJardin_PalmierCanaries', 'tree_villa_aa')].append([x, y, z, yaw, k, k, k]); st['palmiers jardin'] += 1
    # couronne de palmiers le long de la clôture (jardins_zones.py)
    P = [m[:, 9:11] / 100 for (a, b), m in groupes if a == 'SM_ClotureJardin_PalmierCanaries' and len(m)]
    P += [np.array([r[:2] for r in N[('SM_ClotureJardin_PalmierCanaries', 'tree_villa_aa')]])] if N[('SM_ClotureJardin_PalmierCanaries', 'tree_villa_aa')] else []
    deja = cKDTree(np.concatenate(P)); pris = []
    for i, v in enumerate(vs):
        if not garde[i]: continue
        anneau = polys[i].buffer(-1.6); maison = corps[i].buffer(2.5); g = v['gate']; porte = Point(g['center']) if g else None
        if anneau.is_empty or anneau.geom_type != 'Polygon': continue
        L = anneau.exterior.length; n = max(3, int(L / 6.5)); d0 = rng.uniform(0, L / n)
        for k in range(n):
            q = anneau.exterior.interpolate(d0 + k * L / n); x, y = q.x + rng.normal(0, .3), q.y + rng.normal(0, .3)
            if maison.contains(Point(x, y)) or (porte and porte.distance(Point(x, y)) < 4.5): continue
            if deja.query_ball_point((x, y), 4.0) or any(math.hypot(x - a, y - b) < 4.0 for a, b in pris[-12:]): continue
            s = rng.uniform(1.0, 1.45); N[('SM_ClotureJardin_PalmierCanaries', 'tree_villa_aa')].append([x, y, .17, rng.uniform(-180, 180), s, s, s * rng.uniform(.9, 1.1)]); pris.append((x, y))
            if rng.random() < .5:
                t = rng.uniform(0, 2 * math.pi); r_ = rng.uniform(.8, 1.6); kk = rng.uniform(.8, 1.2)
                N[('SM_ClotureJardin_BuissonDore', 'tree_villa_aa')].append([x + r_ * math.cos(t), y + r_ * math.sin(t), .17, rng.uniform(-180, 180), kk, kk, kk])
    st['palmiers clôture'] = len(pris); st['villas'] = int(sum(garde))
    for (nom, sorte), rows in N.items():
        if rows: groupes.append(([nom, sorte], matrices(rows)))
    out = bytearray(tete); struct.pack_into('<I', out, 8, len(groupes))
    for noms, m in groupes:
        for t_ in noms: b = t_.encode(); out += struct.pack('<H', len(b)) + b
        out += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(out); print('clôtures AjoutsAnfa :', dict(st)); return st

if __name__ == '__main__': appliquer()
