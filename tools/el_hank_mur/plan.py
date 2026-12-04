"""Plan des murs de végétation et des bâtiments (2026-11-23, traces.json de traces.py) :
  - voirie des tuiles (chaussées + trottoirs) rastérisée à 0,25 m ; chaque ligne rouge est poussée hors de la voirie, du côté
    « privé » (côté mer pour la ligne, intérieur pour la boucle), à 0,3 m derrière le trottoir (« ne dépasse pas les
    trottoirs ») ; orientée pour que le côté privé soit à droite (repère des modules du Cabestan : y vers l'arrière) ;
  - bâtiments : chaque case verte - 1,5 m, à plus de 5 m derrière le mur, hors voirie ; hauteur 3,4 à 4,4 m.
Sortie plan.json (coordonnées de la carte = jeu x, z).    python tools/el_hank_mur/plan.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from PIL import Image, ImageDraw
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
ICI = Path(__file__).parent; EX = Path('C:/dev/game/export_unreal')
T = json.loads((ICI / 'traces.json').read_text())
X0, Y0, X1, Y1 = -2500, -600, -1640, -60; RES = 0.25
W, H = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
man = json.loads((EX / 'manifeste.json').read_text())
for t in man['tuiles']:
    b = t['bornes']
    if b[1] < X0 or b[0] > X1 or b[3] < Y0 or b[2] > Y1: continue
    o = t['origine']
    for node, prim, P, I in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if not (('roads_' in n and not any(k in n for k in ('footway', 'path', 'steps', 'track'))) or 'sidewalk' in n): continue
        for tr in I:
            dr.polygon([((P[k][0] + o[0] - X0) / RES, (P[k][2] + o[2] - Y0) / RES) for k in tr], fill=1)
RUE = np.array(im, bool)
def rue(p):
    i, j = int((p[1] - Y0) / RES), int((p[0] - X0) / RES)
    return 0 <= i < H and 0 <= j < W and RUE[i, j]
def normales(L):
    T_ = np.gradient(L, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9
    return np.c_[T_[:, 1], -T_[:, 0]]                       # (t.y, -t.x) : la « droite » des modules du Cabestan (w)
def caler(L, cote_prive, ferme=False):
    """L (n,2) ; cote_prive(p, w) -> True si w pointe vers le privé. Renvoie la ligne orientée (privé à droite) et poussée
    hors de la voirie, rééchantillonnée tous les 1 m."""
    ls = LineString(L); L = np.array([ls.interpolate(s).coords[0] for s in np.arange(0, ls.length, 1.0)])
    w = normales(L)
    if np.mean([cote_prive(p, n) for p, n in zip(L[::5], w[::5])]) < 0.5: L = L[::-1]; w = normales(L)
    out = []
    for p, n in zip(L, w):
        q = p.copy(); k = 0
        while (rue(q) or rue(q - n * 0.3)) and k < 120: q = q + n * 0.25; k += 1   # (jusqu'à 30 m)
        if k >= 120: continue
        out.append(q + n * 0.3 if k else q)
    out = np.array(out)
    out = np.c_[uniform_filter1d(out[:, 0], 7, mode='wrap' if ferme else 'nearest'), uniform_filter1d(out[:, 1], 7, mode='wrap' if ferme else 'nearest')]
    if ferme: out = np.vstack([out, out[:1]])
    return out
boucle = Polygon(T['boucle']).buffer(0)
# boucle : la plus grande surface HORS voirie dans le tracé (le terrain aux palmiers), ouverte de 2 m, à 0,3 m des trottoirs
import cv2 as _cv
_m = np.zeros((H, W), np.uint8)
_cv.fillPoly(_m, [np.array([((x - X0) / RES, (y - Y0) / RES) for x, y in boucle.exterior.coords], np.int32)], 1)
_m[_cv.dilate(RUE.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 0
_m = _cv.morphologyEx(_m, _cv.MORPH_OPEN, _cv.getStructuringElement(_cv.MORPH_ELLIPSE, (17, 17)))
_n, _l, _st, _ = _cv.connectedComponentsWithStats(_m, 4); _k = 1 + int(np.argmax(_st[1:, _cv.CC_STAT_AREA]))
_c, _ = _cv.findContours((_l == _k).astype(np.uint8), _cv.RETR_EXTERNAL, _cv.CHAIN_APPROX_NONE); _c = max(_c, key=_cv.contourArea)[:, 0, :]
lot = Polygon([(X0 + (x + .5) * RES, Y0 + (y + .5) * RES) for x, y in _c]).buffer(0).simplify(0.8)
lot = max(getattr(lot, 'geoms', [lot]), key=lambda g_: g_.area)
Lb = np.array(lot.exterior.coords)
if Polygon(Lb).exterior.is_ccw: Lb = Lb[::-1]                            # (sens tel que l'intérieur soit à droite : w = (t.y, -t.x))
_ls = LineString(Lb); Lb = np.array([_ls.interpolate(s_).coords[0] for s_ in np.arange(0, _ls.length, 1.0)] + [Lb[0]])
_w = normales(Lb[:-1]); _dedans = np.mean([lot.contains(Point(p + n * 2)) for p, n in zip(Lb[:-1:7], _w[::7])])
if _dedans < 0.5: Lb = Lb[::-1]
print('terrain fermé %.0f m2' % lot.area)
# (2026-11-23b, l'utilisateur : « le mur végétal de la Cascade, il y a un rectangle vert au milieu, il faut le supprimer »
# + son tracé rouge 4 autour du parc) : le terrain « hors voirie » ci-dessus suivait les allées du parc et coupait le parc
# en deux ; la boucle suit maintenant le tracé 4, poussée hors de la voirie vers l'intérieur, à 0,3 m derrière le trottoir.
sys.path.insert(0, r'C:/dev/game/tools/retouches_20261123'); from annotations import A as _A
_t4 = Polygon(_A[4][1][:-2]).buffer(0)   # (sans la queue du tracé qui repasse sur son début)
# (le parc garde sous ses allées d'anciennes routes de service : on ne pousse qu'à 8 m au plus depuis le tracé)
_ls = LineString(np.array(_t4.exterior.coords)); _L4 = np.array([_ls.interpolate(s_).coords[0] for s_ in np.arange(0, _ls.length, 1.0)])
_n = normales(_L4)
if np.mean([_t4.contains(Point(p + n * 3)) for p, n in zip(_L4[::5], _n[::5])]) < 0.5: _L4 = _L4[::-1]; _n = normales(_L4)
_o = []
for p, n in zip(_L4, _n):
    q = p.copy(); k = 0
    while (rue(q) or rue(q - n * 0.3)) and k < 32: q = q + n * 0.25; k += 1
    _o.append(q + n * 0.3)
_o = np.array(_o); _o = np.c_[uniform_filter1d(_o[:, 0], 9, mode='wrap'), uniform_filter1d(_o[:, 1], 9, mode='wrap')]
Lb = np.vstack([_o, _o[:1]])
print('boucle selon le tracé 4 : %.0f m, enclos %.0f m2' % (LineString(Lb).length, Polygon(Lb).buffer(0).area))
mer_cote = shapely.union_all([Polygon(c) for c in T['cases']]).buffer(6)                  # côté des bâtiments = côté mer
Ll = caler(np.array(T['ligne']), lambda p, n: mer_cote.distance(Point(p + n * 6)) < mer_cote.distance(Point(p - n * 6)))
# (bouts : le crochet du tracé sous la barre d'outils) on coupe tant que la direction s'écarte de plus de 50° de la direction générale
_d = Ll[-1] - Ll[0]; _d /= np.linalg.norm(_d)
_t = np.gradient(Ll, axis=0); _t /= np.linalg.norm(_t, axis=1, keepdims=True) + 1e-9; _ok = (_t @ _d) > 0.64
_i0 = 0
while _i0 < len(Ll) // 4 and not _ok[_i0:_i0 + 4].all(): _i0 += 1
Ll = Ll[_i0:]
# (2026-11-23, l'utilisateur : « il faut qu'il aille jusqu'à la Cascade ») prolongement du début du mur jusqu'à l'angle de la
# façade de la Cascade (assets/cascade_amenagement/batiment.json), poussé lui aussi derrière le trottoir
CASC = json.loads(Path(r'C:\dev\game\assets\cascade_amenagement\batiment.json').read_text())
casc = shapely.union_all([Polygon(q) for q in CASC['flat']])
cible = min((np.array(q) for q in CASC['flat'][1]), key=lambda q: np.linalg.norm(q - Ll[0]))
ext = np.array([cible + (Ll[0] - cible) * f_ for f_ in np.linspace(0, 1, max(3, int(np.linalg.norm(Ll[0] - cible))))])[:-1]
_w = normales(np.vstack([ext, Ll[:3]]))[:len(ext)]
ext2 = []
for p, n in zip(ext, _w):
    q = p.copy(); k = 0
    while (rue(q) or rue(q - n * 0.3)) and k < 120: q = q + n * 0.25; k += 1
    if k < 120: ext2.append(q + n * 0.3 if k else q)
ext2 = np.array(ext2)
ext2 = np.c_[uniform_filter1d(ext2[:, 0], 5, mode='nearest'), uniform_filter1d(ext2[:, 1], 5, mode='nearest')]
Ll = np.vstack([ext2, Ll])
print('prolongement jusqu\'à la Cascade : %.0f m' % LineString(ext2).length)
mur = LineString(Ll).buffer(5.0)
bats = []; rng = np.random.default_rng(23)
for c in T['cases']:
    g = Polygon(c).buffer(-1.5).difference(mur)
    g = max(getattr(g, 'geoms', [g]), key=lambda x: x.area) if not g.is_empty else g
    if g.is_empty or g.area < 40: continue
    # hors voirie
    if any(rue(p) for p in np.array(g.exterior.coords)[::2]): g = g.buffer(-1.0)
    if g.is_empty or g.area < 40: continue
    g = g.simplify(0.4)
    _pr = LineString(Ll).project(g.centroid)
    if _pr < 3 or _pr > LineString(Ll).length - 3: continue                      # (au-delà des bouts du mur : reste du tracé)
    bats.append(dict(poly=list(map(list, g.exterior.coords)), h=round(float(rng.uniform(3.4, 4.4)), 2)))
# bâtiments derrière le prolongement : bande de 6 à 22 m derrière le mur, hors voirie et hors Cascade, par tronçons de ~22 m
_wn = normales(ext2)
for k0 in range(0, len(ext2) - 6, 22):
    seg = ext2[k0:k0 + 23]; wn = _wn[k0:k0 + 23]
    if len(seg) < 6: continue
    g = Polygon(list(map(tuple, seg + wn * 6)) + list(map(tuple, (seg + wn * 22)[::-1]))).buffer(0).difference(casc.buffer(4))
    g = max(getattr(g, 'geoms', [g]), key=lambda x: x.area) if not g.is_empty else g
    if g.is_empty or g.area < 80 or any(rue(p) for p in np.array(g.exterior.coords)): continue
    bats.append(dict(poly=list(map(list, g.buffer(-1.0).simplify(0.4).exterior.coords)), h=round(float(rng.uniform(3.4, 4.2)), 2)))
plan = dict(ligne=Ll.tolist(), boucle=Lb.tolist(), batiments=bats)
(ICI / 'plan.json').write_text(json.dumps(plan))
print('ligne %.0f m, boucle %.0f m, %d bâtiments (%.0f m2)' % (LineString(Ll).length, LineString(Lb).length, len(bats), sum(Polygon(b['poly']).area for b in bats)))
import cv2
v = np.dstack([RUE * 120] * 3).astype(np.uint8)
def px(P): return np.array([((x - X0) / RES, (y - Y0) / RES) for x, y in P], np.int32)
cv2.polylines(v, [px(Ll)], False, (0, 0, 255), 5); cv2.polylines(v, [px(Lb)], True, (255, 0, 255), 5)
for b in bats: cv2.fillPoly(v, [px(b['poly'])], (80, 220, 80))
cv2.imwrite(str(ICI / 'plan.png'), cv2.resize(v, (W // 2, H // 2)))
