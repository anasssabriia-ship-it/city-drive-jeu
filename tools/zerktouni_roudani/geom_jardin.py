"""Géométrie des jardinières / jardins (2026-12-04, demande de l'utilisateur sur le Bd Zerktouni, planche
Pictures/1be5353a-....png + photo FECQSIQUI5DABNCEJLG3RK76XI.avif) : bordure béton à bout arrondi, paillis brun-rouge, haie
basse d'arbustes coupée en massifs, boules d'arbustes, arbres taillés en boule ; variantes « grands arbres » (tracé 12) et
« îlot clôturé » (tracés 4, 5 : garde-corps vert en métal de 1,5 m). Calcul en Python (shapely), maillages par matériau
écrits en .npz (coordonnées glTF = jeu : x, y haut, z), assemblés en GLB par blender_jardin.py.
    python tools/zerktouni_roudani/geom_jardin.py      (lit terre_pleins.json + jardins.json, écrit build/*.npz + liste.json)"""
import json, math, random, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, shape, box, mapping
from shapely import affinity
ICI = Path(__file__).parent; OUT = ICI / 'build'; OUT.mkdir(exist_ok=True)
H_BORD, H_PAIL = 0.42, 0.34                              # dessus de la bordure, du paillis (m au-dessus du sol du jeu)

def aire(c):
    c = list(c); return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))

class Maillage:
    def __init__(self): self.M = {}
    def m(self, nom):
        return self.M.setdefault(nom, dict(V=[], F=[], UV=[]))
    def tri(self, nom, P, UV):
        m = self.m(nom); b = len(m['V']); m['V'] += [tuple(p) for p in P]; m['UV'] += [tuple(u) for u in UV]; m['F'].append((b, b + 1, b + 2))
    def quad(self, nom, P, UV):
        m = self.m(nom); b = len(m['V']); m['V'] += [tuple(p) for p in P]; m['UV'] += [tuple(u) for u in UV]
        m['F'] += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    def ajouter(self, nom, V, F, UV):
        m = self.m(nom); b = len(m['V']); m['V'] += [tuple(v) for v in V]; m['UV'] += [tuple(u) for u in UV]; m['F'] += [tuple(int(i) + b for i in f) for f in F]
    def sauver(self, f):
        d = {}
        for k, m in self.M.items():
            if not m['F']: continue
            d[k + '__V'] = np.array(m['V'], np.float32); d[k + '__F'] = np.array(m['F'], np.int32); d[k + '__UV'] = np.array(m['UV'], np.float32)
        np.savez_compressed(f, **d)
        return sum(len(m['F']) for m in self.M.values())

def bruit(x, z, s=1.0):
    return (math.sin(x * 1.7 * s + z * 0.6) * 0.5 + math.sin(z * 2.3 * s - x * 1.1) * 0.3 + math.sin((x + z) * 3.9 * s) * 0.2)

def surface(mm, nom, poly, h, echelle=1.0, haut=True, hfn=None):
    """face horizontale triangulée (trous permis) ; hfn(x, z) -> hauteur (sinon h)"""
    for t in shapely.constrained_delaunay_triangles(poly).geoms:
        c = list(t.exterior.coords)[:3]
        if Polygon(c).area < 1e-6: continue
        if aire(c) < 0: c = c[::-1]              # (x, z) CCW vu du dessus (y haut, z vers le sud) -> normale +y : inverser
        c = c[::-1] if haut else c
        P = [(x, hfn(x, z) if hfn else h, z) for x, z in c]
        mm.tri(nom, P, [(x / echelle, z / echelle) for x, z in c])

def anneaux(g):
    return [g] if g.geom_type == 'Polygon' else list(g.geoms)

def mur(mm, nom, coords, y0, y1, dehors=True, echelle=1.0):
    """murs verticaux le long d'un anneau (x, z) ; dehors : normale vers l'extérieur d'un anneau CCW (vu du dessus, z au sud)"""
    c = list(coords); s = 0.0
    if aire(c) < 0: c = c[::-1]
    for a, b in zip(c[:-1], c[1:]):
        L = math.dist(a, b)
        if L < 1e-4: continue
        P = [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]
        UV = [(s / echelle, y0 / echelle), ((s + L) / echelle, y0 / echelle), ((s + L) / echelle, y1 / echelle), (s / echelle, y1 / echelle)]
        if dehors: P = P[::-1]; UV = UV[::-1]
        mm.quad(nom, P, UV); s += L

def bordure(mm, P, larg=0.2):
    """bordure béton : anneau P / P.buffer(-larg), dessus H_BORD, face extérieure depuis le sol, face intérieure jusqu'au paillis"""
    Pe = P.buffer(0.02, quad_segs=6); Pi = P.buffer(-larg, quad_segs=6)
    surface(mm, 'beton', Pe.difference(Pi), H_BORD, 1.0)
    for g in anneaux(Pe): mur(mm, 'beton', g.exterior.coords, 0.0, H_BORD, True)
    for g in anneaux(Pi):
        mur(mm, 'beton', g.exterior.coords, H_PAIL - 0.02, H_BORD, False)
        surface(mm, 'paillis', g, H_PAIL, 1.0)
    return Pi

def axe_points(P, pas, marge=1.5):
    """points du milieu du polygone le long de son grand axe, tous les 'pas' m (milieu du plus long segment de coupe)"""
    r = np.array(P.minimum_rotated_rectangle.exterior.coords)
    e1, e2 = r[1] - r[0], r[2] - r[1]; ax = e1 if np.linalg.norm(e1) >= np.linalg.norm(e2) else e2
    L = np.linalg.norm(ax); ax = ax / L; n = np.array([-ax[1], ax[0]]); c = np.array(P.centroid.coords[0])
    t0 = min(np.dot(np.array(P.exterior.coords) - c, ax)); t1 = max(np.dot(np.array(P.exterior.coords) - c, ax))
    out = []
    t = t0 + marge
    while t <= t1 - marge:
        q = c + ax * t; seg = LineString([q - n * 60, q + n * 60]).intersection(P)
        if not seg.is_empty:
            segs = [seg] if seg.geom_type == 'LineString' else [s for s in getattr(seg, 'geoms', []) if s.geom_type == 'LineString']
            if segs:
                s = max(segs, key=lambda s: s.length); m = np.array(s.interpolate(0.5, normalized=True).coords[0])
                out.append((m, s.length, ax))
        t += pas
    return out, ax, n

def reechantillonner(ring, N, depart, sens):
    L = LineString(ring); d0 = L.project(Point(depart)); pts = []
    for i in range(N):
        d = (d0 + sens * L.length * i / N) % L.length; pts.append(L.interpolate(d).coords[0])
    return pts

def haie(mm, C, rng, h=0.7, nom='feuillage'):
    """massif d'arbustes : anneaux C (pied, sur le paillis) -> C-0,12 (0,56) -> C-0,28 (h) + dessus bosselé"""
    C = C.simplify(0.05)
    r1 = C.buffer(-0.12, quad_segs=4); r2 = C.buffer(-0.26, quad_segs=4)
    niveaux = [(C, H_PAIL - 0.02)]
    if not r1.is_empty and r1.geom_type == 'Polygon': niveaux.append((r1, H_PAIL + (h - H_PAIL) * 0.62))
    if not r2.is_empty and r2.geom_type == 'Polygon' and len(niveaux) == 2: niveaux.append((r2, h))
    if len(niveaux) < 2: return
    per = C.exterior.length; N = max(12, int(per / 0.35))
    ref = C.exterior.coords[0]
    R = []
    for g, y in niveaux:
        ring = list(g.exterior.coords)
        sens = 1 if aire(ring[:-1]) > 0 else -1
        R.append([(x, y, z) for x, z in reechantillonner(ring, N, ref, sens)])
    def dep(p, k):
        x, y, z = p; b = bruit(x, z); return (x + 0.05 * bruit(z, x, 2.0) * k, y + 0.07 * b * k, z + 0.05 * bruit(x + 3, z - 1, 2.0) * k)
    R = [[dep(p, 1 if i else 0.3) for p in ring] for i, ring in enumerate(R)]
    # côtés
    sign = aire([(p[0], p[2]) for p in R[0]])
    for a, b in zip(R[:-1], R[1:]):
        for i in range(N):
            j = (i + 1) % N; P = [a[i], a[j], b[j], b[i]]
            s0 = i * per / N; s1 = (i + 1) * per / N
            UV = [(s0, a[i][1]), (s1, a[j][1]), (s1, b[j][1] + 0.25), (s0, b[i][1] + 0.25)]
            if sign > 0: P = P[::-1]; UV = UV[::-1]
            mm.quad(nom, P, UV)
    # dessus : polygone du dernier anneau, bosselé
    top = Polygon([(p[0], p[2]) for p in R[-1]]).buffer(0)
    if top.is_empty: return
    yt = niveaux[-1][1]
    grid = [top]
    surface(mm, nom, top.segmentize(0.6) if hasattr(top, 'segmentize') else top, yt, 1.0, hfn=lambda x, z: yt + 0.06 + 0.06 * bruit(x * 1.3, z * 1.3))

def sphere(c, rx, ry, rz, n1=10, n2=7, k=0.12, graine=0):
    """ellipsoïde bosselée (UV sphériques) -> V, F, UV"""
    V, UV = [], []
    for i in range(n2 + 1):
        th = math.pi * i / n2
        for j in range(n1 + 1):
            ph = 2 * math.pi * j / n1; d = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            f = 1 + k * (math.sin(3 * ph + graine) * math.sin(2 * th + graine * 0.7) + 0.6 * math.sin(5 * ph - graine) * math.sin(4 * th)) if 0 < i < n2 else 1
            V.append((c[0] + d[0] * rx * f, c[1] + d[1] * ry * f, c[2] + d[2] * rz * f)); UV.append((j / n1 * 2.0 * max(rx, rz), (1 - i / n2) * 1.5 * ry))
    F = []
    for i in range(n2):
        for j in range(n1):
            a = i * (n1 + 1) + j; b = a + n1 + 1
            if i > 0: F.append((a, a + 1, b))
            if i < n2 - 1: F.append((a + 1, b + 1, b))
    return V, F, UV

def cylindre(c, r0, r1, h, n=8, pench=(0.0, 0.0)):
    V, UV, F = [], [], []
    for i, (y, r) in enumerate(((0.0, r0), (h, r1))):
        for j in range(n + 1):
            a = 2 * math.pi * j / n
            V.append((c[0] + r * math.cos(a) + pench[0] * y, c[1] + y, c[2] + r * math.sin(a) + pench[1] * y)); UV.append((j / n * 0.6, y))
    for j in range(n): a = j; b = j + n + 1; F += [(a, b, a + 1), (a + 1, b, b + 1)]
    return V, F, UV

def arbre_boule(mm, p, rng, y0=H_PAIL):
    h = rng.uniform(2.0, 2.5); pe = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))
    V, F, UV = cylindre((p[0], y0, p[1]), 0.09, 0.07, h + 0.3, 7, pe); mm.ajouter('ecorce', V, F, UV)
    top = (p[0] + pe[0] * h, y0 + h + 0.55, p[1] + pe[1] * h)
    for k in range(3):
        o = (top[0] + rng.uniform(-0.35, 0.35), top[1] + rng.uniform(-0.15, 0.2), top[2] + rng.uniform(-0.35, 0.35))
        V, F, UV = sphere(o, rng.uniform(0.6, 0.8), rng.uniform(0.5, 0.65), rng.uniform(0.6, 0.8), 12, 8, 0.1, rng.uniform(0, 6))
        mm.ajouter('feuillage', V, F, UV)
    for k in range(3):                                                    # branches visibles sous la couronne
        a = rng.uniform(0, 2 * math.pi)
        V, F, UV = cylindre((p[0] + pe[0] * h, y0 + h - 0.1, p[1] + pe[1] * h), 0.035, 0.02, 0.6, 5, (math.cos(a) * 0.5, math.sin(a) * 0.5)); mm.ajouter('ecorce', V, F, UV)

def grand_arbre(mm, p, rng, y0=H_PAIL):
    h = rng.uniform(2.8, 3.4)
    V, F, UV = cylindre((p[0], y0, p[1]), 0.26, 0.18, h + 0.6, 10); mm.ajouter('ecorce', V, F, UV)
    for k in range(4):
        a = 2 * math.pi * k / 4 + rng.uniform(-0.3, 0.3)
        V, F, UV = cylindre((p[0], y0 + h - 0.2, p[1]), 0.12, 0.06, 2.0, 6, (math.cos(a) * 0.7, math.sin(a) * 0.7)); mm.ajouter('ecorce', V, F, UV)
    c = (p[0], y0 + h + 2.6, p[1])
    for k in range(7):
        a = 2 * math.pi * k / 7 + rng.uniform(-0.4, 0.4); d = 0 if k == 0 else rng.uniform(1.3, 2.0)
        o = (c[0] + math.cos(a) * d, c[1] + rng.uniform(-0.6, 0.9) - (0.4 if d else -0.6), c[2] + math.sin(a) * d)
        V, F, UV = sphere(o, rng.uniform(1.6, 2.1), rng.uniform(1.3, 1.7), rng.uniform(1.6, 2.1), 14, 9, 0.12, rng.uniform(0, 6))
        mm.ajouter('feuillage_fonce', V, F, UV)

def boule(mm, p, rng, y0=H_PAIL, r=None):
    r = r or rng.uniform(0.42, 0.62)
    V, F, UV = sphere((p[0], y0 + r * 0.7, p[1]), r, r * 0.85, r, 10, 7, 0.14, rng.uniform(0, 6)); mm.ajouter(rng.choice(['feuillage', 'feuillage_clair']), V, F, UV)

def massifs(mm, Pi, rng, retrait=0.45):
    """arbustes en touffes serrées (ellipsoïdes bosselées basse définition) le long du grand axe, 1 à 3 rangs selon la
    largeur, jours de paillis de 0,8 à 1,4 m tous les 4 à 9 m ; renvoie les milieux des jours (boules / arbres)"""
    H = Pi.buffer(-retrait, quad_segs=4)
    if H.is_empty: return []
    pts, ax, n = axe_points(Pi, 0.85, 0.6)
    jours = []; prochain = rng.uniform(2, 6); s = 0.0
    for (m, larg, _) in pts:
        s += 0.85
        if s > prochain:                                                    # jour de paillis
            jours.append(m); prochain = s + rng.uniform(4, 9); continue
        if s > prochain - rng.uniform(0.8, 1.4) and s <= prochain: continue
        w = larg - 2 * retrait
        if w < 0.5: continue
        nr = 1 if w < 1.9 else 2 if w < 3.3 else 3
        for r in range(nr):
            off = (r - (nr - 1) / 2) * (w / nr)
            c = m + n * (off + rng.uniform(-0.12, 0.12)) + ax * rng.uniform(-0.2, 0.2)
            if not H.buffer(0.1).contains(Point(*c)): continue
            rx = rng.uniform(0.48, 0.66); ry = rng.uniform(0.34, 0.5)
            V, F, UV = sphere((c[0], H_PAIL + ry * 0.55, c[1]), rx, ry, rx * rng.uniform(0.85, 1.1), 8, 5, 0.16, rng.uniform(0, 6))
            mm.ajouter(rng.choices(['feuillage', 'feuillage_clair', 'feuillage_fonce'], [5, 2, 1])[0], V, F, UV)
    return jours

def jardiniere(item, rng, grands=False):
    mm = Maillage(); P = shape(item['poly']).buffer(0)
    P = max(anneaux(P), key=lambda g: g.area).simplify(0.08)
    Pis = bordure(mm, P)
    for Pi in anneaux(Pis):
        if Pi.area < 1.0: continue
        jours = massifs(mm, Pi, rng)
        for q in jours:                                                   # boule d'arbuste dans un jour sur deux
            if rng.random() < 0.55 and Pi.buffer(-0.5).contains(Point(q)): boule(mm, q, rng)
        pts, ax, n = axe_points(Pi, 0.5, 1.0)
        pas = 9.0 if grands else rng.uniform(13, 17); s = rng.uniform(3, pas)
        for (m, larg, _) in pts:
            s -= 0.5
            if s > 0 or larg < 0.8: continue
            (grand_arbre if grands else arbre_boule)(mm, m, rng); s = pas if grands else rng.uniform(13, 17)
    return mm

def garde_corps(mm, ring, h=1.5, pas_barreau=0.12, pas_poteau=2.0, y0=0.0):
    """garde-corps en métal vert (poteaux carrés 6 cm, lisses haute et basse, barreaux 1,6 cm), le long d'un anneau fermé"""
    L = LineString(ring); n = int(L.length / pas_barreau)
    def boite(c, d, l, w, ya, yb, nom='metal_vert'):
        d = np.array(d, float); d /= np.linalg.norm(d); e = np.array([-d[1], d[0]]); c = np.array(c, float)
        Q = [c - d * l / 2 - e * w / 2, c + d * l / 2 - e * w / 2, c + d * l / 2 + e * w / 2, c - d * l / 2 + e * w / 2]
        for i in range(4):
            a, b = Q[i], Q[(i + 1) % 4]
            mm.quad(nom, [(a[0], ya, a[1]), (b[0], ya, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1])][::-1], [(0, ya), (1, ya), (1, yb), (0, yb)][::-1])
        mm.quad(nom, [(q[0], yb, q[1]) for q in Q][::-1], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(n):
        p = np.array(L.interpolate(i * pas_barreau).coords[0]); q = np.array(L.interpolate(i * pas_barreau + 0.05).coords[0]); d = q - p
        if np.linalg.norm(d) < 1e-6: continue
        boite(p, d, 0.016, 0.016, y0 + 0.08, y0 + h - 0.04)
    for i in range(int(L.length / pas_poteau)):
        p = np.array(L.interpolate(i * pas_poteau).coords[0]); q = np.array(L.interpolate(i * pas_poteau + 0.05).coords[0])
        boite(p, q - p, 0.06, 0.06, y0, y0 + h + 0.04)
    c = list(ring)
    for a, b in zip(c[:-1], c[1:]):
        a, b = np.array(a), np.array(b); l = np.linalg.norm(b - a)
        if l < 1e-3: continue
        for ya, yb in ((y0 + h - 0.05, y0 + h), (y0 + 0.1, y0 + 0.14), (y0 + 0.55 * h, y0 + 0.55 * h + 0.03)):
            boite((a + b) / 2, b - a, l + 0.04, 0.045, ya, yb)

def ilot_trottoir(item, rng):
    """îlots 4 / 5 (#1 #2 du grand chantier : dessus de trottoir à h, bordure jaune du jeu gardée) : gazon (îlot - 0,35 m),
    bande d'arbustes en boules au bord, arbres taillés, garde-corps en métal vert de 1,5 m à 0,45 m du bord"""
    mm = Maillage(); h = float(item['haut']); P = Polygon(item['ring']).buffer(0).simplify(0.05)
    G = P.buffer(-0.35, quad_segs=6)
    for g in anneaux(G): surface(mm, 'M_Casa_Gazon', g, h + 0.03, 4.0)
    R = P.buffer(-0.95, quad_segs=4)
    for g in anneaux(R):
        L = LineString(g.exterior.coords)
        for i in range(int(L.length / 0.7)):
            p = L.interpolate(i * 0.7 + rng.uniform(-0.08, 0.08)).coords[0]; boule(mm, p, rng, h + 0.03, rng.uniform(0.36, 0.5))
    pts, ax, n = axe_points(P.buffer(-2.5), 0.5, 2.0) if not P.buffer(-2.5).is_empty and P.buffer(-2.5).geom_type == 'Polygon' else ([], None, None)
    ch = [pts[int(len(pts) * f)] for f in (0.3, 0.7)] if len(pts) > 6 else pts[len(pts) // 2: len(pts) // 2 + 1]
    for (m, larg, _) in ch:
        if larg > 2.0: arbre_boule(mm, m, rng, h + 0.03)
    for (m, larg, _) in pts[::7]:
        if larg > 3.0: boule(mm, m, rng, h + 0.03, rng.uniform(0.5, 0.7))
    gc = P.buffer(-0.45, quad_segs=6)
    for g in anneaux(gc): garde_corps(mm, list(g.exterior.coords), 1.5, y0=h)
    return mm

def ilot_cloture(item, rng):
    """îlot de jardin (4, 5) : bordure, gazon gardé (paillis remplacé par 'herbe'), bande d'arbustes au bord intérieur,
    1 ou 2 arbres taillés, garde-corps vert de 1,5 m à 0,45 m du bord"""
    mm = Maillage(); P = max(anneaux(shape(item['poly']).buffer(0)), key=lambda g: g.area).simplify(0.08)
    Pe = P.buffer(0.02, quad_segs=6); Pi = P.buffer(-0.2, quad_segs=6)
    surface(mm, 'beton', Pe.difference(Pi), H_BORD, 1.0)
    for g in anneaux(Pe): mur(mm, 'beton', g.exterior.coords, 0.0, H_BORD, True)
    for g in anneaux(Pi):
        mur(mm, 'beton', g.exterior.coords, H_PAIL - 0.02, H_BORD, False); surface(mm, 'herbe', g, H_PAIL, 2.0)
    bande = Pi.buffer(-0.75, quad_segs=4)
    if not bande.is_empty:
        anneau = Pi.buffer(-0.05).difference(bande)
        for g in anneaux(anneau.buffer(-0.02)):
            pass
        for g in anneaux(bande.buffer(0.0)):
            pass
        # arbustes en bande : massifs le long du bord (boules serrées)
        R = LineString(Pi.buffer(-0.55, quad_segs=4).exterior.coords) if Pi.buffer(-0.55).geom_type == 'Polygon' else None
        if R is not None:
            for i in range(int(R.length / 0.75)):
                p = R.interpolate(i * 0.75 + rng.uniform(-0.1, 0.1)).coords[0]; boule(mm, p, rng, H_PAIL, rng.uniform(0.38, 0.5))
    pts, ax, n = axe_points(Pi.buffer(-1.2), 0.5, 1.0) if not Pi.buffer(-1.2).is_empty else ([], None, None)
    for (m, larg, _) in pts[len(pts) // 3: len(pts) // 3 + 1] + pts[2 * len(pts) // 3: 2 * len(pts) // 3 + 1]:
        if larg > 2.0: arbre_boule(mm, m, rng)
    gc = Pi.buffer(-0.25, quad_segs=6)
    if gc.geom_type == 'Polygon': garde_corps(mm, list(gc.exterior.coords), 1.5, y0=H_PAIL)
    return mm

if __name__ == '__main__':
    tp = json.load(open(ICI / 'terre_pleins.json')); ja = json.load(open(ICI / 'jardins.json'))
    items = [dict(nom='terre_plein_%02d' % i, type='terre_plein', poly=p) for i, p in enumerate(tp['polys'])]
    items.append(dict(nom='jardin_12', type='grands_arbres', poly=ja['jardin_12']['poly']))
    G12 = json.load(open('C:/dev/game/tools/grand_chantier/ilots_1_2_geo.json'))          # (tracés 4 et 5 = îlots #1 #2 du grand chantier)
    for k, il in G12.items(): items.append(dict(nom='ilot_%s' % k, type='ilot_trottoir', ring=il['ring'], haut=il['h'], poly=mapping(Polygon(il['ring']))))
    liste = []
    for it in items:
        rng = random.Random(hash(it['nom']) % 1000)
        mm = ilot_trottoir(it, rng) if it['type'] == 'ilot_trottoir' else jardiniere(it, rng, it['type'] == 'grands_arbres')
        nt = mm.sauver(OUT / (it['nom'] + '.npz')); g = shape(it['poly'])
        liste.append(dict(nom=it['nom'], type=it['type'], triangles=nt, bornes=[round(v, 2) for v in g.bounds]))
        print(it['nom'], it['type'], nt, 'triangles')
    json.dump(liste, open(OUT / 'liste.json', 'w'), indent=1)
