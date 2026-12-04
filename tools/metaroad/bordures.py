"""Bordures de trottoir visibles (2026-11-24, l'utilisateur : « je ne vois pas les bordures de trottoir », photo de bordure
haute en granit + caniveau pavé, C:\\Users\\anass\\Pictures\\1023-kronimus-bordures-hautes-01.jpg).
Pour chaque tuile : dessus des trottoirs (triangles « sidewalks » à 20 cm) fusionnés ; bords tournés vers la chaussée
(à moins de 0,6 m d'une route) ; le long de chaque bord, deux bandes suivant le tracé :
  - dessus de bordure en granit clair, 16 cm de large, arête chanfreinée (profil 0 / 4 / 16 cm) ;
  - caniveau en pavés clairs, 30 cm côté chaussée, à 6 mm au-dessus de l'asphalte.
UV le long du tracé (u = mètres, joints de bordure tous les 1 m, 2 pavés par mètre), v en travers.
Hauteurs reprises des sommets voisins (trottoir / route). Sorties par bloc de 2 km :
assets/bordures_mr/bordures_<bx>_<bz>.glb (matériaux M_MR_Bordure, M_MR_Caniveau) + liste urls.txt.
    python tools/metaroad/bordures.py [tuile ...]   (sans argument : toute la ville)"""
from pathlib import Path
import json, sys, collections
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import GLB
sys.path.insert(0, str(J / 'tools/presque_gratuit')); from glbw import ecrire, vers_le_haut
EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
OUT = J / 'assets/bordures_mr'; OUT.mkdir(exist_ok=True)
PROFIL_B = [(0.0, -0.025), (0.04, 0.006), (0.16, 0.006)]       # (distance dans le trottoir, hauteur / dessus)
L_CAN = 0.30
choix = set(sys.argv[1:])
blocs = collections.defaultdict(lambda: [[], [], [], [], [], []])                 # Pb, Ib, UVb, Pc, Ic, UVc
n_m = 0

def bandes(L, S, kd_t, y_t, kd_r, y_r, bl):
    global n_m
    L = L.simplify(0.04); q = np.array(L.coords)[:, :2]                          # points seulement dans les courbes
    if len(q) < 2: return
    d = np.diff(q, axis=0); ln = np.linalg.norm(d, axis=1); keep = np.r_[True, ln > 1e-4]; q = q[keep]
    if len(q) < 2: return
    t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; nrm = np.c_[-t[:, 1], t[:, 0]]
    test = q + nrm * 0.08; s = np.where(shapely.contains_xy(S, test[:, 0], test[:, 1]), 1.0, -1.0)
    nrm *= 1.0 if s.mean() >= 0 else -1.0                                          # nrm -> vers l'intérieur du trottoir
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    yt = y_t[kd_t.query(q + nrm * 0.3)[1]]; yr = y_r[kd_r.query(q - nrm * 0.4)[1]]
    Pb, Ib, Ub, Pc, Ic, Uc = bl
    # dessus de bordure : len(PROFIL_B) rangées
    k0 = len(Pb); nr = len(PROFIL_B)
    for i in range(len(q)):
        for dd, hh in PROFIL_B:
            p = q[i] + nrm[i] * dd; Pb.append((p[0], yt[i] + hh, p[1])); Ub.append((u[i], dd / 0.16))
    for i in range(len(q) - 1):
        for j in range(nr - 1):
            a = k0 + i * nr + j; b = a + nr; Ib += [(a, b, a + 1), (a + 1, b, b + 1)]
    # caniveau
    k0 = len(Pc)
    for i in range(len(q)):
        for dd in (0.0, L_CAN):
            p = q[i] - nrm[i] * dd; Pc.append((p[0], yr[i] + 0.006, p[1])); Uc.append((u[i], dd / L_CAN))
    for i in range(len(q) - 1):
        a = k0 + 2 * i; Ic += [(a, a + 2, a + 1), (a + 1, a + 2, a + 3)]
    n_m += u[-1]

for t in man['tuiles']:
    nom = Path(t['fichier']).stem
    if choix and nom not in choix: continue
    o = np.array(t['origine'], float); tops, routes, RP, TP = [], [], [], []
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower(); P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2])]
        if not len(I): continue
        if n.startswith('sidewalk'):
            ymax = P[:, 1].max(); top = I[np.all(P[I][:, :, 1] > ymax - 0.01, 1)]
            if len(top): tops += [Polygon(P[x][:, [0, 2]]) for x in top]; TP.append(P[np.unique(top)])
        elif 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian', 'cycleway')):
            routes += [Polygon(P[x][:, [0, 2]]) for x in I]; RP.append(P[np.unique(I)])
    if not tops or not routes: continue
    S = shapely.union_all([g for g in tops if g.is_valid and g.area > 1e-5]).buffer(0.01).buffer(-0.01)
    R = shapely.union_all([g for g in routes if g.is_valid and g.area > 1e-5]).buffer(0.6)
    shapely.prepare(S)
    B = shapely.line_merge(shapely.intersection(S.boundary, R))
    TP = np.vstack(TP); RP = np.vstack(RP); kd_t = cKDTree(TP[:, [0, 2]]); kd_r = cKDTree(RP[:, [0, 2]])
    bl = blocs[(int(o[0] // 2000), int(o[2] // 2000))]
    for L in getattr(B, 'geoms', [B]):
        if L.geom_type == 'LineString' and L.length > 0.8: bandes(L, S, kd_t, TP[:, 1], kd_r, RP[:, 1], bl)
urls = []
for (bx, bz), (Pb, Ib, Ub, Pc, Ic, Uc) in blocs.items():
    if not Ic: continue
    Pb, Pc = np.array(Pb), np.array(Pc)
    nomb = 'bordures_%d_%d' % (bx, bz)
    # (2e réglage, 2026-11-24) le dessus de bordure existe déjà (assets/bordures_larges, 25 cm, granit via M_ihuu3v) :
    # seul le caniveau est écrit
    ecrire(OUT / (nomb + '.glb'), [('M_MR_Caniveau', Pc, vers_le_haut(Pc, np.array(Ic)), np.array(Uc), None)], 'bordures_mr_' + nomb)
    urls.append('assets/bordures_mr/%s.glb' % nomb)
(OUT / 'urls.txt').write_text(','.join(urls))
print('BORDURES %.1f km de bord, %d fichiers' % (n_m / 1000, len(urls)))
