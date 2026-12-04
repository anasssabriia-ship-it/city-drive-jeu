"""Plan du site hôtel / mur méditerranéen / clôture végétalisée / immeuble courbe (2026-11-11) depuis traits.json :
emprises propres, tracés des murs, et les bâtiments de la carte qu'ils croisent (à retirer : l'utilisateur).
    python3 tools/hotel_cloture/plan.py   -> tools/hotel_cloture/plan.json"""
import json, struct, numpy as np, sys
from pathlib import Path
from shapely.geometry import Polygon, LineString, MultiPoint
HERE = Path(__file__).resolve().parent; T = json.loads((HERE / 'traits.json').read_text())
A = lambda p: np.array(p, float)
def inter(p1, d1, p2, d2):
    M = np.c_[d1, -d2]; t = np.linalg.solve(M, p2 - p1); return p1 + d1 * t[0]
# --- hôtel : rectangle W, S, E (+ N) ; façade S -> E côté corniche
W_, S_, E_ = A(T['rouge'][1])
N_ = W_ + E_ - S_
hotel = dict(S=S_.tolist(), E=E_.tolist(), W=W_.tolist(), N=N_.tolist())
# --- mur méditerranéen : A (sur le petit côté sud-ouest de l'hôtel) -> K (angle ouest) -> B -> S (angle sud de l'hôtel)
jb = sorted(T['jaune_b'], key=len); l1 = A(jb[0]); l2 = A(jb[1])
if np.linalg.norm(l1[0] - S_) < np.linalg.norm(l1[-1] - S_): l1 = l1[::-1]       # (l1 : de l'angle ouest vers l'hôtel)
if np.linalg.norm(l2[0] - S_) < np.linalg.norm(l2[-1] - S_): l2 = l2[::-1]       # (l2 : de l'angle ouest vers S)
d1 = l1[0] - l1[-1]; Bp = (l2[1] + l2[2]) / 2; d2 = l2[0] - Bp
K = inter(l1[-1], d1, Bp, d2)
Ap = inter(l1[-1], d1, W_, S_ - W_)
mur = [Ap, K, Bp, S_]
print('mur', [p.round(2).tolist() for p in mur], 'longueurs', [round(float(np.linalg.norm(b - a)), 1) for a, b in zip(mur, mur[1:])])
# --- clôture végétalisée
cl = A(T['vert'][0])
# --- immeuble courbe : angle nord (côté rue) et angle est sur le bout de l'immeuble blanc
bl = sorted(T['bleu'], key=len); b2 = A(bl[0]); b1 = A(bl[1])
if b1[0][0] < b1[-1][0]: b1 = b1[::-1]                                             # (du nord-est vers le sud-ouest)
if b2[0][0] < b2[-1][0]: b2 = b2[::-1]
imm = dict(C=b1[0].tolist(), Cs=b2[0].tolist(), F=((b1[1] - b1[0]) / np.linalg.norm(b1[1] - b1[0])).tolist())
plan = {'hotel': hotel, 'mur': [p.round(2).tolist() for p in mur], 'cloture': cl.round(2).tolist(), 'immeuble': imm}
# --- bâtiments de la carte croisés
exec(open('tools/place_buildings.py').read().split('def read_glb')[1].split('def piece_in_zone')[0].join(['def read_glb', '']), g := {'json': json, 'struct': struct, 'np': np})
src = open('tools/build_zone_buildings.py').read(); exec(src[src.index('def pieces_of'):src.index('# --- Read the map')], g)
X0, X1, Z0, Z1 = -4290, -4060, 1420, 1600
idx = json.load(open('assets/casablanca_tiles/tiles.json'))['tiles']; fps = []
for t in idx:
    if t['maxX'] < X0 or t['minX'] > X1 or t['maxZ'] < Z0 or t['minZ'] > Z1: continue
    for name, tris in g['read_glb']('assets/casablanca_tiles/' + t['file']):
        if 'buildings' not in name: continue
        lab, _ = g['pieces_of'](tris)
        for pc in np.unique(lab):
            p = tris[lab == pc].reshape(-1, 3)
            if p[:, 0].max() < X0 or p[:, 0].min() > X1 or p[:, 2].max() < Z0 or p[:, 2].min() > Z1: continue
            fps.append(MultiPoint(p[:, [0, 2]]).convex_hull)
print(len(fps), 'bâtiments de la carte dans la boîte')
# emprises des nouveaux éléments (approchées ; build.py fait les vraies) : hôtel, immeuble ~31 x 17, murs/clôture à 0,5 m
Fv = A(imm['F']); nv = A(imm['Cs']) - A(imm['C']); nv -= Fv * (nv @ Fv); nv /= np.linalg.norm(nv)
C0 = A(imm['C']); imm_poly = Polygon([C0, C0 + Fv * 31, C0 + Fv * 31 + nv * 17, C0 + nv * 17])
objets = {'hotel': Polygon([S_, E_, N_, W_]), 'immeuble': imm_poly,
          'mur': LineString(mur).buffer(.5), 'cloture': LineString(cl).buffer(.5)}
retirer = []
for f in fps:
    if f.area < 4: continue
    hits = [k for k, o in objets.items() if f.intersection(o).area > .5]
    if hits:
        c = f.centroid; print('retiré', hits, round(c.x, 1), round(c.y, 1), round(f.area))
        retirer.append([[round(x, 2), round(z, 2)] for x, z in np.array(f.buffer(.6).exterior.coords)[:-1]])
plan['retirer'] = retirer
(HERE / 'plan.json').write_text(json.dumps(plan, indent=1))
