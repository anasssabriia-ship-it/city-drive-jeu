"""Terre-plein central ajouté (2026-11-24, lot A, « #12 #15 : il y a un trottoir au milieu de cette route » ; réponse :
« terre-plein + palmiers » ; le pavé plat posé sur la chaussée est retiré par terre_pleins.py A2) : dans chaque
tracé, l'axe de la chaussée (milieu de la coupe de chaussée la plus longue, tous les 2 m le long du grand axe du tracé,
lissé) -> bande de 2,4 m (bouts arrondis, 5 m de retrait aux bouts du tracé), dessus de trottoir à +0,18 m (M_8i8j9i, le
dessus des trottoirs des tuiles) et bordure (M_ihuu3v) -> assets/grand_chantier/terre_plein_<n>.glb ;
axe écrit dans terre_plein_<n>.json (palmiers : instances.py).
    python tools/grand_chantier/terre_plein_neuf.py 12 15"""
from pathlib import Path
import json, sys
import numpy as np, shapely, shapely.ops
from shapely.geometry import Polygon, LineString
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone, A; from glb_outils import GLB
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
EX = Path('C:/dev/game/export_unreal'); OUT = Path('C:/dev/game/assets/grand_chantier'); OUT.mkdir(exist_ok=True)
man = json.loads((EX / 'manifeste.json').read_text())
DEMI, HAUT, RETRAIT = 1.2, 0.18, 8.0
DEGRE = {"15": 1}         # (#15 : route droite)
for k in sys.argv[1:]:
    Z = Polygon(A[k]['pts']).buffer(0); routes = []; RP = []
    for t in man['tuiles']:
        b = t['bornes']
        if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
        o = t['origine']; f = EX / t['fichier']; f = f.with_name(f.name + '.bak-20261123b') if f.with_name(f.name + '.bak-20261123b').exists() else f
        for node, prim, P, ids in GLB(f).geometry((0, 0, 0)):
            n = node.lower(); P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3)
            if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
                routes += [Polygon(P[tr][:, [0, 2]]) for tr in I]; RP.append(P)
    R = shapely.union_all([g for g in routes if g.area > 1e-4]).buffer(0.05).intersection(Z.buffer(3)); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
    rr = Z.minimum_rotated_rectangle; c = np.array(rr.exterior.coords)[:4]; e1, e2 = c[1] - c[0], c[2] - c[1]
    ax = e1 if np.linalg.norm(e1) > np.linalg.norm(e2) else e2; L = np.linalg.norm(ax); ax = ax / L; nv = np.array([-ax[1], ax[0]])
    ctr = np.array(rr.centroid.coords[0]); pts = []
    for s in np.arange(-L / 2, L / 2, 2.0):
        p = ctr + ax * s; coupe = LineString([p - nv * 40, p + nv * 40]).intersection(R)
        segs = [g for g in getattr(coupe, 'geoms', [coupe]) if g.length > 3 and g.geom_type == 'LineString']
        if not segs: continue
        g = max(segs, key=lambda g: g.length); q = np.array(g.coords); pts.append(q.mean(0))
    # axe lissé : décalage n(s) dans le repère du tracé, polynôme de degré 3 ajusté en écartant les coupes aberrantes
    pts = np.array(pts); S = (pts - ctr) @ ax; N = (pts - ctr) @ nv; garde = np.ones(len(S), bool)
    for _ in range(4):
        co = np.polyfit(S[garde], N[garde], DEGRE.get(k, 3)); r = np.abs(N - np.polyval(co, S)); garde = r < max(1.0, 2.5 * np.median(r[garde]))
    S = np.linspace(S[garde].min(), S[garde].max(), 80); pts = ctr + np.outer(S, ax) + np.outer(np.polyval(co, S), nv)
    axe = LineString(pts); axe = shapely.ops.substring(axe, RETRAIT, axe.length - RETRAIT)
    poly = axe.buffer(DEMI, quad_segs=6)
    def h(x, y):
        d, j = kd.query((x, y), 6); w = 1 / (d + 0.05); return float((RP[j, 1] * w).sum() / w.sum())
    # dessus (triangulation contrainte) + bordure (côtés verticaux)
    P = []; I = []; Pb = []; Ib = []
    for tr in shapely.constrained_delaunay_triangles(poly).geoms:
        q = np.array(tr.exterior.coords)[:3]; n0 = len(P); P += [(x, h(x, y) + HAUT, y) for x, y in q]; I.append((n0, n0 + 1, n0 + 2))
    ring = np.array(poly.exterior.coords)
    for a, b in zip(ring[:-1], ring[1:]):
        ha, hb = h(*a), h(*b); n0 = len(Pb)
        Pb += [(a[0], ha - 0.05, a[1]), (b[0], hb - 0.05, b[1]), (b[0], hb + HAUT, b[1]), (a[0], ha + HAUT, a[1])]
        Ib += [(n0, n0 + 1, n0 + 2), (n0, n0 + 2, n0 + 3)]
    P, Pb = np.array(P), np.array(Pb)
    I = vers_le_haut(P, np.array(I))
    # bordure : normale vers l'extérieur (anneau de shapely dans le sens anti-horaire en x,y -> extérieur à droite)
    Ib = np.array(Ib); Ib = np.vstack([Ib, Ib[:, ::-1]])                     # (bordure vue des deux côtés : sens de l'anneau quelconque)
    ecrire(OUT / ('terre_plein_%s.glb' % k), [('M_8i8j9i', P, I, P[:, [0, 2]] / 2, None), ('M_ihuu3v', Pb, Ib, np.c_[np.arange(len(Pb)) * 0.0, Pb[:, 1]], None)], 'grand_chantier_terre_plein_' + k)
    json.dump(dict(axe=np.array(axe.coords).round(3).tolist(), hauteurs=[round(h(x, y) + HAUT, 3) for x, y in axe.coords], poly=np.array(ring).round(3).tolist()),
              open(ICI / ('terre_plein_%s.json' % k), 'w'))
    print(k, 'axe %.0f m' % axe.length, len(I), '+', len(Ib), 'triangles')
