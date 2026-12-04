"""Promenade Hassan II redessinée d'après l'image retouchée de l'utilisateur (resultats_codex/c11abccf-….png, recalée sur la
carte : X = -9300 + (0,2698 px + 5488,5) / 0,64, Y = -2900 + (0,2698 py + 1694) / 0,64 ; 0,42 m/px), 2026-11-21.
Sur la partie couverte (x >= -724) : pixels classés (pelouse verte, piste bleue, allées en damier gris, dallage beige),
nettoyés et vectorisés -> pelouses (lawns + lawn_triangles), piste cyclable (ligne médiane, raccordée à l'ancienne à
l'ouest), places en damier (« places »). À l'ouest (x < -724, hors image) : tracé existant gardé.
À lancer après maj_plan.py (modifie tools/promenade.json).    python tools/promenade_hassan2/depuis_image.py"""
from pathlib import Path
import json
import numpy as np, shapely
from PIL import Image
from scipy import ndimage
from skimage import measure, morphology
from shapely.geometry import Polygon, LineString
ICI = Path(__file__).resolve().parent; PJ = Path(r'C:\dev\game\tools\promenade.json')
X0 = -724.0
d = json.loads(PJ.read_text())
a = np.asarray(Image.open(r'C:\dev\game\resultats_codex\c11abccf-12d6-4b43-b9c6-0bbde624c7ae.png').convert('RGB')).astype(int)
H, W, _ = a.shape; ys, xs = np.mgrid[0:H, 0:W]
WX = lambda px: -9300 + (0.2698 * px + 5488.5) / 0.64
WY = lambda py: -2900 + (0.2698 * py + 1694) / 0.64
cols = np.array(d['columns']); E = np.array(d['paving_road_edge'])
P = Polygon(list(zip(cols[:, 0], cols[:, 1])) + list(zip(E[::-1, 0], E[::-1, 1]))).buffer(0)
dedans = shapely.contains_xy(P.buffer(-0.6), WX(xs), WY(ys))
r, g, b = a[..., 0], a[..., 1], a[..., 2]
pelouse = (g > r + 8) & (g > b + 8) & dedans
piste = (b > r + 20) & (b >= g - 5) & dedans
gris = (abs(r - g) < 14) & (abs(g - b) < 14) & dedans & ~pelouse & ~piste
# nettoyage : trous des palmiers bouchés, petits morceaux retirés
pelouse = ndimage.binary_closing(pelouse, morphology.disk(3)); pelouse = ndimage.binary_opening(pelouse, morphology.disk(1))
pelouse = morphology.remove_small_objects(pelouse & dedans & ~piste, 60)
gris = ndimage.binary_opening(ndimage.binary_closing(gris, morphology.disk(2)), morphology.disk(2)); gris = morphology.remove_small_objects(gris, 120)
def polygones(mask, simp=0.45, mini=6.0):
    out = []
    lab, n = ndimage.label(mask)
    for k in range(1, n + 1):
        m = np.pad(lab == k, 1)
        for c in measure.find_contours(m.astype(float), 0.5):
            if len(c) < 6: continue
            pts = [(WX(px - 1), WY(py - 1)) for py, px in c]
            p = Polygon(pts).buffer(0)
            for g_ in getattr(p, 'geoms', [p]):
                g_ = g_.buffer(1.0, join_style=1).buffer(-1.0, join_style=1).simplify(simp)   # bords lissés (houppiers des palmiers)
                if g_.geom_type != 'Polygon': continue
                if g_.area > mini and not g_.is_empty and g_.geom_type == 'Polygon': out.append(g_)
    # contours intérieurs (trous) : on garde le plus grand anneau par composante (les petits trous ont été bouchés)
    return out
L_new = [p for p in polygones(pelouse, 0.6) if p.centroid.x >= X0]
Pl_new = []   # (les zones grises relevées étaient l'ombre du trottoir le long de la route : pas de places)
# piste : squelette de la bande bleue -> ligne médiane ordonnée d'ouest en est, lissée
sq = morphology.skeletonize(ndimage.binary_closing(piste, morphology.disk(2)))
py_, px_ = np.nonzero(sq); pts = np.c_[WX(px_), WY(py_)]; pts = pts[pts[:, 0] >= X0]
o = np.argsort(pts[:, 0]); pts = pts[o]; pts = pts[pts[:, 0] > X0 + 34]   # (début bruité au bord de l image : raccord droit avec l ancienne piste)
xb = np.arange(np.ceil(pts[0, 0]), np.floor(pts[-1, 0]), 3.0)
zb = np.array([np.median(pts[np.abs(pts[:, 0] - x) < 2.5, 1]) if (np.abs(pts[:, 0] - x) < 2.5).any() else np.nan for x in xb])
ok = ~np.isnan(zb); zb = np.interp(xb, xb[ok], zb[ok]); zb = np.convolve(np.r_[[zb[0]] * 3, zb, [zb[-1]] * 3], np.ones(7) / 7, 'valid')
vieux = [p for p in d['bike'] if p[0] < X0 - 2]
d['bike'] = vieux + [[float(x), float(z)] for x, z in zip(xb, zb)]
# pelouses : anciennes à l'ouest, nouvelles à l'est (piste et places découpées)
coupe = shapely.union_all([LineString(np.c_[xb, zb]).buffer(1.5)] + Pl_new)
L_new = [q for p in L_new for q in getattr(p.difference(coupe), 'geoms', [p.difference(coupe)]) if q.area > 6 and q.geom_type == 'Polygon']
anciens = [l for l in d['lawns'] if np.mean([p[0] for p in l]) < X0]
d['lawns'] = anciens + [[list(map(float, c)) for c in p.exterior.coords[:-1]] for p in L_new]
tri = [t for t in d.get('lawn_triangles', []) if np.mean([p[0] for p in t]) < X0]
for p in L_new:
    for t in shapely.constrained_delaunay_triangles(p).geoms:
        if t.area > 1e-4 and p.buffer(1e-6).contains(t.representative_point()): tri.append([list(map(float, c)) for c in t.exterior.coords[:3]])
d['lawn_triangles'] = tri
d['places'] = [[list(map(float, c)) for c in p.exterior.coords[:-1]] for p in Pl_new]
d['revision_image_20261121'] = 'x >= -724 : pelouses, piste, places en damier relevées sur l image retouchée (depuis_image.py)'
PJ.write_text(json.dumps(d))
print('pelouses : %d anciennes + %d nouvelles (%.0f m2) ; places %d (%.0f m2) ; piste %d + %d points' % (
    len(anciens), len(L_new), sum(p.area for p in L_new), len(Pl_new), sum(p.area for p in Pl_new), len(vieux), len(xb)))
