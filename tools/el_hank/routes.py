"""Marquage des routes d'El Hank comme sur l'image de l'utilisateur (resultats_codex/f2c4dbea-….png), 2026-11-21 :
chaussées des tuiles (roads_*) de la zone X -2650..-1013, Y -984..-173, hors emprise déjà refaite de la promenade
(tools/promenade_hassan2/zone_marquage.json) ; rastérisées à 0,25 m, squelette -> axes entre carrefours, largeur par la
distance au bord. Par tronçon : voies de ~3,3 m en pointillés (3 m / 5 m), rives continues à 0,3 m du bord ; chaussée de
14 m et plus : double ligne continue au milieu. Carrefours : pas de lignes dans un rayon d'une largeur de route ; sur les
tronçons de 8 m et plus, passage zébra + plateau rouge 8 cm + zébra juste avant chaque carrefour.
Écrit geometrie.json et zone_marquage.json (comme tools/promenade_hassan2/marquages.py).
    python tools/el_hank/routes.py"""
from pathlib import Path
import json, math
import numpy as np, shapely, sys
from shapely.geometry import Polygon, LineString, box, shape
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage import morphology
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB
import os   # (2026-11-22 : réutilisable : CASA_ROUTES_ZONE='x0,y0,x1,y1', CASA_ROUTES_SORTIE=dossier ; emprises déjà refaites exclues)
ICI = Path(os.environ.get('CASA_ROUTES_SORTIE', str(Path(__file__).resolve().parent))); EX = Path('C:/dev/game/export_unreal')
ZONE = box(*[float(v) for v in os.environ.get('CASA_ROUTES_ZONE', '-2650,-984,-1013,-173').split(',')])
_dejas = [Path('C:/dev/game/tools/promenade_hassan2/zone_marquage.json')] + ([Path('C:/dev/game/tools/el_hank/zone_marquage.json')] if 'CASA_ROUTES_SORTIE' in os.environ else [])
# (2026-11-23) autres emprises déjà refaites : CASA_ROUTES_DEJA='chemin1;chemin2' (zone_marquage.json)
_dejas += [Path(p) for p in os.environ.get('CASA_ROUTES_DEJA', '').split(';') if p]
DEJA = shapely.union_all([shape(json.loads(z.read_text())) for z in _dejas if z.exists()]).buffer(2)
# (2026-11-23b) CASA_ROUTES_LIBRE='chemin.json' : polygones (liste de listes de points, ou GeoJSON) rendus à ce marquage
# même s'ils sont dans une emprise déjà refaite (zone jaune 19 : début de la promenade mal marqué)
for _f in [p for p in os.environ.get('CASA_ROUTES_LIBRE', '').split(';') if p]:
    _j = json.loads(Path(_f).read_text())
    _g = shape(_j) if isinstance(_j, dict) else shapely.union_all([Polygon(p_) for p_ in _j])
    DEJA = DEJA.difference(_g)
# (2026-11-23, corniche d'Aïn Diab) CASA_ROUTES_UNIQUE='chemin.json' (GeoJSON) : tronçons à sens unique dans ce polygone :
# voies de ~3,9 m toutes en pointillés, pas de double ligne au milieu
UNIQUE = None
if os.environ.get('CASA_ROUTES_UNIQUE'): UNIQUE = shape(json.loads(Path(os.environ['CASA_ROUTES_UNIQUE']).read_text())); shapely.prepare(UNIQUE)
Z_ROUTE = 0.05; Z_MARQ = Z_ROUTE + 0.012; H_PLAT = 0.08; DASH, GAP, LARG, RIVE = 3.0, 5.0, 0.15, 0.3
man = json.loads((EX / 'manifeste.json').read_text()); tris = []
for t in man['tuiles']:
    b = t['bornes']
    if b[1] < ZONE.bounds[0] or b[0] > ZONE.bounds[2] or b[3] < ZONE.bounds[1] or b[2] > ZONE.bounds[3]: continue
    g = GLB(EX / t['fichier']); o = t['origine']
    for node, prim, P, ids in g.geometry((0, 0, 0)):
        if 'roads_' not in node or any(k in node for k in ('footway', 'pedestrian', 'path', 'steps', 'track')): continue
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        for a, b_, c in I:
            q = [(P[k][0] + o[0], P[k][2] + o[2]) for k in (a, b_, c)]
            if abs(Polygon(q).area) > 1e-4: tris.append(Polygon(q))
# (2026-11-23b) CASA_ROUTES_PLUS='chemin.json' (GeoJSON) : chaussée ajoutée hors tuiles (asphalte sous les trottoirs retirés)
for _f in [p for p in os.environ.get('CASA_ROUTES_PLUS', '').split(';') if p]: tris.append(shape(json.loads(Path(_f).read_text())['zone']))
R = shapely.union_all(tris).buffer(0.05).buffer(-0.05).intersection(ZONE).difference(DEJA)
print('chaussées : %.0f m2' % R.area)
# raster 0,25 m
RES = 0.25; x0, y0, x1, y1 = R.bounds; W, H = int((x1 - x0) / RES) + 3, int((y1 - y0) / RES) + 3
im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
px = lambda x, y: ((x - x0) / RES + 1, (y - y0) / RES + 1)
for g in getattr(R, 'geoms', [R]):
    dr.polygon([px(*c) for c in g.exterior.coords], fill=1)
    for h in g.interiors: dr.polygon([px(*c) for c in h.coords], fill=0)
M0 = np.array(im, bool); M = ndimage.binary_opening(M0, morphology.disk(2))
def bord(o_, d_, lim=30.0, saut=7.0):
    """(2026-11-23b) distance de o_ au bord de la chaussée dans la direction d_ (raster non ouvert), en m ; un terre-plein
    de moins de `saut` m suivi de chaussée est traversé (dos d'âne « d'un trottoir à l'autre », sur les deux sens)."""
    def route(s_):
        x_, y_ = o_ + d_ * s_; c_ = int((x_ - x0) / RES + 1); r_ = int((y_ - y0) / RES + 1)
        return 0 <= r_ < M0.shape[0] and 0 <= c_ < M0.shape[1] and M0[r_, c_]
    s_ = 0.25; fin = 0.0
    while s_ < lim:
        if route(s_): fin = s_; s_ += 0.25; continue
        k_ = next((g_ for g_ in np.arange(0.25, saut, 0.25) if s_ + g_ < lim and route(s_ + g_) and route(s_ + g_ + 2.0)), None)
        if k_ is None: break
        s_ += k_
    return fin
DT = ndimage.distance_transform_edt(M) * RES                         # demi-largeur
SQ = morphology.skeletonize(M) & (DT > 1.5)
# graphe du squelette : noeuds = carrefours (>= 3 voisins) et bouts
K = ndimage.convolve(SQ.astype(int), np.ones((3, 3), int), mode='constant') - 1
noeud = SQ & ((K >= 3) | (K == 1))
lab_n, nn = ndimage.label(noeud, np.ones((3, 3)))
carref = [(np.array(ndimage.center_of_mass(lab_n == k))) for k in range(1, nn + 1)]
carref = np.array([c for c in carref])
deg = np.array([K[tuple(np.round(c).astype(int))] if SQ[tuple(np.round(c).astype(int))] else 3 for c in carref]) if len(carref) else np.zeros(0)
branches = SQ & ~ndimage.binary_dilation(noeud, np.ones((3, 3)))
lab_b, nb = ndimage.label(branches, np.ones((3, 3)))
monde = lambda r_, c_: (x0 + (c_ - 1) * RES, y0 + (r_ - 1) * RES)
G = {'blanc': [], 'plateau': []}
def quad(role, a, b, c, d, z):
    G[role] += [[(*a, z, 0, 0), (*b, z, 1, 0), (*c, z, 1, 1)], [(*a, z, 0, 0), (*c, z, 1, 1), (*d, z, 0, 1)]]
def ordonner(pts):
    """pixels d'une branche -> chemin ordonné (plus proche voisin depuis un bout)."""
    pts = [tuple(p) for p in pts]; S = set(pts)
    def vois(p): return [(p[0] + i, p[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (p[0] + i, p[1] + j) in S]
    bout = next((p for p in pts if len(vois(p)) <= 1), pts[0]); ch = [bout]; vus = {bout}
    while True:
        v = [q for q in vois(ch[-1]) if q not in vus]
        if not v: break
        ch.append(v[0]); vus.add(v[0])
    return ch
plats = 0; tron = 0; centres_plat = []                     # (un passage au plus tous les 60 m)
cj = [monde(*c) for c in carref] if len(carref) else []
for k in range(1, nb + 1):
    pts = np.argwhere(lab_b == k)
    if len(pts) < 40: continue                                       # < 10 m
    ch = ordonner(pts); P = np.array([monde(r_, c_) for r_, c_ in ch]); w = np.array([DT[r_, c_] for r_, c_ in ch]) * 2
    # lissage + rééchantillonnage tous les 1 m
    L = LineString(P).simplify(0.3)
    if L.length < 10: continue
    s = np.arange(0, L.length, 1.0); Q = np.array([L.interpolate(v).coords[0] for v in s])
    from scipy.ndimage import uniform_filter1d
    Q = np.c_[uniform_filter1d(Q[:, 0], 7, mode='nearest'), uniform_filter1d(Q[:, 1], 7, mode='nearest')]
    wid = float(np.median(w))
    if wid < 4.5: continue
    tron += 1
    # bouts près d'un carrefour : pas de lignes sur une longueur = largeur
    garde = np.ones(len(Q), bool)
    for e_, sl in ((Q[0], slice(0, None)), (Q[-1], slice(None, None))):
        pass
    if len(cj):
        CJ = np.array(cj)
        for i_ in range(len(Q)):
            if np.min(np.hypot(*(CJ - Q[i_]).T)) < wid * 0.9: garde[i_] = False
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; N = np.c_[-T[:, 1], T[:, 0]]
    uniq = UNIQUE is not None and UNIQUE.contains(shapely.Point(Q[len(Q) // 2]))
    nl = max(1, int(round(wid / (3.9 if uniq else 3.3))))
    offs = []                                                        # (décalage, plein)
    offs += [(-wid / 2 + RIVE, True), (wid / 2 - RIVE, True)]
    for kk in range(1, nl):
        f = -wid / 2 + wid * kk / nl
        if wid >= 14 and abs(f) < 0.5 and not uniq: offs += [(-0.12, True), (0.12, True)]
        else: offs.append((f, False))
    if nl == 1 and wid >= 4.5: offs.append((0.0, False))
    for off, plein in offs:
        acc = 0.0
        for i_ in range(len(Q) - 1):
            if not (garde[i_] and garde[i_ + 1]): acc = 0.0; continue
            a = Q[i_] + N[i_] * off; b = Q[i_ + 1] + N[i_ + 1] * off; Lb = np.linalg.norm(b - a)
            on = plein or (acc % (DASH + GAP)) < DASH; acc += Lb
            if not on or Lb < 1e-3: continue
            t_ = (b - a) / Lb; n_ = np.array([-t_[1], t_[0]]) * LARG / 2
            quad('blanc', a - n_, b - n_, b + n_, a + n_, Z_MARQ)
    # passages : avant chaque bout côté carrefour, sur les tronçons de 8 m et plus
    if wid >= 8 and len(cj):
        CJ = np.array(cj)
        for bout_i, sens in ((0, 1), (len(Q) - 1, -1)):
            if np.min(np.hypot(*(CJ - Q[bout_i]).T)) > wid * 1.5: continue
            j = bout_i
            while 0 <= j < len(Q) and not garde[j]: j += sens
            j += sens * 5
            if not (0 <= j < len(Q)): continue
            o = Q[j]; t = T[j] * sens; nv = N[j]
            # (2026-11-23b, l'utilisateur : « les dos d'âne, d'un trottoir à l'autre ») largeur mesurée sur la chaussée,
            # sur les deux lignes du plateau (le plus court des trois : rampe, milieu, rampe), au lieu de la largeur médiane
            a_ = -float(np.median([bord(o + t * u_, -nv) for u_ in (-3.0, 0.0, 3.0)])); b_ = float(np.median([bord(o + t * u_, nv) for u_ in (-3.0, 0.0, 3.0)]))
            if b_ - a_ < wid * 0.8: a_, b_ = -wid / 2, wid / 2
            if any(np.hypot(*(o - c_)) < 60 for c_ in centres_plat): continue
            centres_plat.append(o)
            def Qp(u, d): return o + t * u + nv * d
            for u0 in (-6.0, 3.0):
                d = a_ + 0.4
                while d + 0.5 <= b_ - 0.3:
                    quad('blanc', Qp(u0, d), Qp(u0 + 3, d), Qp(u0 + 3, d + 0.5), Qp(u0, d + 0.5), Z_MARQ); d += 1.0
            zt = Z_ROUTE + H_PLAT
            def uvm(pt): return (float((pt - o) @ t / 2.0), float((pt - o) @ nv / 2.0))
            def face(p4, z4):
                q = [(*pp, zz, *uvm(pp)) for pp, zz in zip(p4, z4)]; G['plateau'].extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
            face([Qp(-2.2, a_), Qp(2.2, a_), Qp(2.2, b_), Qp(-2.2, b_)], [zt] * 4)
            face([Qp(-3.0, a_), Qp(-2.2, a_), Qp(-2.2, b_), Qp(-3.0, b_)], [Z_ROUTE - 0.01, zt, zt, Z_ROUTE - 0.01])
            face([Qp(2.2, a_), Qp(3.0, a_), Qp(3.0, b_), Qp(2.2, b_)], [zt, Z_ROUTE - 0.01, Z_ROUTE - 0.01, zt])
            plats += 1
json.dump(dict(geometrie=dict(G, bitume=[])), open(ICI / 'geometrie.json', 'w'))
json.dump(shapely.geometry.mapping(R.buffer(0.6)), open(ICI / 'zone_marquage.json', 'w'))
print('tronçons %d, carrefours %d, triangles blancs %d, plateaux %d' % (tron, len(cj), len(G['blanc']), plats))
