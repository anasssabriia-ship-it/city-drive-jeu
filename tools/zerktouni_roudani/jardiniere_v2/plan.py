"""Jardinière v2 du Bd Zerktouni + jardins #2 / #3 (2026-12-04, l'utilisateur : « le jardin que t'as mis au milieu c'est pas
mal mais il doit ressembler à ça [planche Documents/Downloads/Îlot paysager urbain avec arbre topiaire.png], utilise les
arbres qu'on a pour avoir des arbres qui ressemblent à l'image et aussi les buissons, et il doit aller jusqu'à #1 ; sur la
zone #2 mets un jardin avec du gazon et quelques buissons ; sur le 3 aussi gazon et 5 arbres »).
  - GLB (même nom que la v1 : assets/zerktouni_roudani/jardins/terre_pleins_zerktouni.glb, repère déjà posé dans Unreal) :
    bordure béton à bouts arrondis + paillis brun-rouge seulement (plus de feuillage modélisé) ; #2 / #3 : gazon
    M_Casa_Gazon dans une bordure béton basse (terrain nu à -0,02 m), emprises d'immeubles posés retirées.
  - plantes = instances du jeu (instances.bin, sorte « tree_zr_jardiniere », voir instances_v2.py) :
    rangs serrés d'arbustes à petites feuilles = SM_ClotureJardin_HaieBombee (buis bombé des villas) aplati à ~0,7 m,
    coupés de jours de paillis ; boules = le même buis en boule ; arbre topiaire (tige + tête large taillée) =
    ficus du jeu SM_I_kzn2d9 (tree_4) à ~3,8 m ; #3 : 5 arbres de rue tree_0 (3 pièces SM_I_19bz6yn / 1ilhfe1 / 1oxj1n).
    python tools/zerktouni_roudani/jardiniere_v2/plan.py   -> build/jardiniere_v2.npz, plantes.json, plan.png"""
import json, math, random, sys
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, Point, shape
ICI = Path(__file__).parent; ZR = ICI.parent; J = Path('C:/dev/game')
sys.path.insert(0, str(ZR))
import geom_jardin as gj
from geom_jardin import Maillage, bordure, surface, mur, anneaux, axe_points

ANN = json.load(open(ICI / 'annotations.json', encoding='utf-8'))['annotations']
Z2 = Polygon([p for a in ANN if a['num'] == 2 for p in a['points']]).buffer(0)
Z3 = Polygon([p for a in ANN if a['num'] == 3 for p in a['points']]).buffer(0)
E = json.load(open(J / 'comparaisons/zerktouni_roudani_20261204/emprises_posees.json'))
CORPS = [Polygon(c).buffer(0.4) for c in E['corps']]

# tailles natives (m) des maillages Unreal (glTF des modèles sources)
HB_L, HB_W, HB_H = 2.64, 0.82, 0.94                   # SM_ClotureJardin_HaieBombee (axe long = X local)
FICUS_H = 0.88                                         # SM_I_kzn2d9 (tree_4 posé à l'échelle 10,8 = 9,5 m)
ARBRE0_H = 960.4                                       # SM_I_19bz6yn... (tree_0, échelle 0,0095 = 9,1 m)
PL = dict(haie=[], boule=[], ficus=[], tete=[], arbre=[])       # [x, y, z, yaw_deg, sx, sy, sz] (m du jeu, Y vers le bas)

def pose(k, x, y, z, yaw, sx, sy, sz):
    PL[k].append([round(float(v), 4) for v in (x, y, z, yaw, sx, sy, sz)])

def jardiniere(mm, P, rng):
    """bordure + paillis (géométrie) ; rangs d'arbustes, boules, arbres topiaires (instances)"""
    Pis = bordure(mm, P)
    z = gj.H_PAIL - 0.03
    for Pi in anneaux(Pis):
        if Pi.area < 1.0: continue
        H = Pi.buffer(-0.38, quad_segs=4)
        if H.is_empty: continue
        pts, ax, n = axe_points(Pi, 0.4, 0.5)
        if len(pts) < 2: continue
        M = [p[0] for p in pts]
        # arbres topiaires le long de l'axe, tous les 13 à 17 m, là où la jardinière fait plus de 1,6 m
        arbres = []; s = rng.uniform(4, 10)
        for i, (m, larg, _) in enumerate(pts):
            s -= 0.4
            if s > 0 or larg < 1.6: continue
            arbres.append(m); s = rng.uniform(13, 17)
            # tige = ficus du jeu étroit (feuillage caché dans la tête) ; tête taillée = buis bombé large et plat
            tete = min(2.3, larg + 0.3); h = rng.uniform(3.5, 4.0); ht = rng.uniform(1.25, 1.5)
            pose('ficus', m[0], m[1], z, rng.uniform(0, 360), 1.3 / 0.99, 1.3 / 0.99, (h - 0.25) / FICUS_H)
            pose('tete', m[0], m[1], z + h - ht, rng.uniform(0, 360), tete / HB_L * 1.05, tete / HB_W, ht / HB_H)
        # rangs : segments de buis bombé de ~1,7 m dans le sens local de la jardinière, jours de paillis
        prochain = rng.uniform(5, 10); s = 0.0; dernier = -9.0
        for i in range(0, len(pts), 4):                                     # tous les 1,6 m
            m, larg, _ = pts[i]; s += 1.6
            j0, j1 = max(0, i - 3), min(len(M) - 1, i + 3)
            d = M[j1] - M[j0]; d = d / (np.linalg.norm(d) + 1e-9); nn = np.array([-d[1], d[0]])
            yaw = math.degrees(math.atan2(d[1], d[0]))
            if s > prochain:                                                # jour de paillis (0,9 à 1,4 m) ; boule une fois sur deux
                prochain = s + rng.uniform(5, 10)
                if rng.random() < 0.5 and H.buffer(-0.2).contains(Point(*m)) and min([np.linalg.norm(m - a) for a in arbres] + [9]) > 1.5:
                    r = rng.uniform(0.95, 1.2); pose('boule', m[0], m[1], z, rng.uniform(0, 360), r / HB_L * 2.2, r / HB_W, r / HB_H)
                continue
            w = larg - 2 * 0.38
            if w < 0.45: continue
            nr = 1 if w < 1.5 else 2 if w < 2.6 else 3
            for r in range(nr):
                off = (r - (nr - 1) / 2) * (w / nr) if nr > 1 else 0.0
                c = m + nn * (off + rng.uniform(-0.06, 0.06)) + d * rng.uniform(-0.1, 0.1)
                if min([np.linalg.norm(c - a) for a in arbres] + [9]) < 0.55: continue     # pied de l'arbre dégagé
                a_, b_ = c - d * 0.85, c + d * 0.85
                if not (H.buffer(0.15).contains(Point(*a_)) and H.buffer(0.15).contains(Point(*b_))):
                    if not H.contains(Point(*c)): continue
                    L = 0.9                                                 # bout de jardinière : segment court
                else: L = 1.7
                larg_rang = min(0.95, max(0.55, w / nr + 0.12))
                pose('haie', c[0], c[1], z, yaw + rng.uniform(-3, 3), L * 1.12 / HB_L, larg_rang / HB_W, rng.uniform(0.62, 0.78) / HB_H)
        # une boule au pied d'un arbre sur trois (comme la planche)
        for a in arbres:
            if rng.random() < 0.35:
                q = a + np.array([rng.uniform(-1, 1), rng.uniform(-1, 1)]) * 0.0 + (M[1] - M[0]) / (np.linalg.norm(M[1] - M[0]) + 1e-9) * 1.1
                if H.contains(Point(*q)):
                    r = rng.uniform(0.9, 1.1); pose('boule', q[0], q[1], z, rng.uniform(0, 360), r / HB_L * 2.2, r / HB_W, r / HB_H)

def jardin_gazon(mm, P, rng, arbres=0, buissons=0):
    """gazon dans une bordure béton basse (0,15 m), sur terrain nu ; arbres de rue répartis sur le grand axe ; massifs de buissons"""
    for c in CORPS: P = P.difference(c)
    P = max(anneaux(P.buffer(0)), key=lambda g: g.area).simplify(0.08)
    hb, hg = 0.15, 0.11
    Pe = P.buffer(0.02, quad_segs=6); Pi = P.buffer(-0.2, quad_segs=6)
    surface(mm, 'beton', Pe.difference(Pi), hb, 1.0)
    for g in anneaux(Pe): mur(mm, 'beton', g.exterior.coords, -0.05, hb, True)
    for g in anneaux(Pi):
        mur(mm, 'beton', g.exterior.coords, hg - 0.02, hb, False); surface(mm, 'M_Casa_Gazon', g, hg, 4.0)
    if arbres:
        pts, ax, n = axe_points(Pi.buffer(-2.0), 0.5, 2.5)
        pts = [p for p in pts if p[1] > 2.5] or pts
        for k in range(arbres):
            m = pts[int((k + 0.5) / arbres * len(pts))][0]; h = rng.uniform(8.0, 9.5)
            pose('arbre', m[0], m[1], hg - 0.05, rng.uniform(0, 360), h / 9.12, h / 9.12, h / 9.12)
    if buissons:
        # groupes de 2 à 4 boules près du bord (à 1,2 m) et quelques-uns dans la pelouse
        R = Pi.buffer(-1.2, quad_segs=4); R = max(anneaux(R), key=lambda g: g.area)
        L = LineString(R.exterior.coords); groupes = max(3, int(buissons / 3))
        for gi in range(groupes):
            p0 = np.array(L.interpolate((gi + rng.uniform(0.2, 0.8)) / groupes, normalized=True).coords[0])
            for _ in range(rng.randint(2, 4)):
                q = p0 + np.array([rng.uniform(-1.3, 1.3), rng.uniform(-1.3, 1.3)])
                if Pi.buffer(-0.6).contains(Point(*q)):
                    r = rng.uniform(0.8, 1.3); pose('boule', q[0], q[1], hg - 0.03, rng.uniform(0, 360), r / HB_L * 2.2, r / HB_W, r * rng.uniform(0.8, 1.0) / HB_H)
    return P

if __name__ == '__main__':
    tp = json.load(open(ZR / 'terre_pleins.json')); mm = Maillage(); rng = random.Random(1204)
    for i, p in enumerate(tp['polys']):
        P = max(anneaux(shape(p).buffer(0)), key=lambda g: g.area).simplify(0.08)
        jardiniere(mm, P, rng)
    P2 = jardin_gazon(mm, Z2, rng, buissons=24)
    P3 = jardin_gazon(mm, Z3, rng, arbres=5)
    nt = mm.sauver(ZR / 'build' / 'jardiniere_v2.npz')
    json.dump(PL, open(ICI / 'plantes.json', 'w'))
    print('triangles', nt, {k: len(v) for k, v in PL.items()}, 'aire #2', round(P2.area), '#3', round(P3.area))
    # plan de contrôle (PIL) : 3 vues
    from PIL import Image, ImageDraw
    vues = [((-610, 40, -520, 200), 'corniche'), ((-560, 940, -420, 1180), '#2 #3 + jardiniere'), ((150, 1940, 345, 2095), 'bout #1')]
    ims = []
    for b, titre in vues:
        k = 900 / max(b[2] - b[0], b[3] - b[1]); W, Hh = int((b[2] - b[0]) * k), int((b[3] - b[1]) * k)
        im = Image.new('RGB', (W, Hh), (235, 235, 230)); dr = ImageDraw.Draw(im)
        f = lambda x, y: ((x - b[0]) * k, (y - b[1]) * k)
        for p in tp['polys']:
            for gg in anneaux(shape(p)): dr.polygon([f(*q) for q in gg.exterior.coords], fill=(170, 100, 60))
        for g in (P2, P3): dr.polygon([f(*q) for q in g.exterior.coords], fill=(110, 170, 80))
        for c in CORPS: dr.line([f(*q) for q in c.exterior.coords], fill=(120, 120, 120))
        for kk, col, r in (('haie', (40, 120, 50), 0.45), ('boule', (100, 190, 100), 0.55), ('ficus', (20, 80, 30), 1.3), ('arbre', (0, 60, 0), 3.0)):
            for x, y, *_ in PL[kk]:
                X, Y = f(x, y); dr.ellipse([X - r * k, Y - r * k, X + r * k, Y + r * k], fill=col)
        for a in ANN:
            q = [f(*v) for v in a['points']]
            if len(q) > 1: dr.line(q, fill=(230, 40, 40), width=2)
            dr.text(q[0], '#%d' % a['num'], fill=(230, 0, 0))
        dr.text((10, 10), titre, fill=(0, 0, 0)); ims.append(im)
    out = Image.new('RGB', (sum(i.width for i in ims) + 20 * len(ims), max(i.height for i in ims)), 'white'); x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width + 20
    out.save(J / 'comparaisons/jardiniere_zerktouni_20261204/plan.png')
