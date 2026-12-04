"""Promenade Hassan II : des bandes rectangulaires aux jardins ondoyants (2026-11-23, l'utilisateur : « je veux que ça
ressemble à ça » — resultats_codex/5de3ab95-….png, « Boulevard côtier et jardins ondoyants.png » ; sans nouveau bâtiment).

Chaque point des pelouses, de leurs triangles et de la piste glisse le long de la normale à la médiane du parc, d'un
déplacement sinusoïdal dont la phase avance avec l'écart latéral : les bords droits deviennent des rubans souples, les
allées gardent leur place. La grande onde (34 m) reste plus courte qu'une bande, sinon les blocs se contenteraient de
translater sans se déformer ; une onde courte (13 m) ajoute le détail des bords sur les pelouses, mais pas sur la piste
cyclable, qui doit décrire de grandes courbes et non un zigzag (2026-11-23, l'utilisateur).

Après déformation : rogner sur l'emprise du dallage (les pelouses ne passent ni sur la chaussée ni côté mer), vider les
chevauchements (la plus grande bande gagne, à défaut deux faces se confondraient et papillonneraient), puis redécouper
les triangles de maillage.

Rejouable : repart toujours de promenade.json.avant_ondoyant_20261123.

    python tools/promenade_hassan2/ondoyant.py [amplitude]
"""
from pathlib import Path
import json, math, sys
import numpy as np
from shapely.geometry import Polygon
from shapely import constrained_delaunay_triangles, union_all

ICI = Path(__file__).resolve().parent
PJ = Path(r'C:\dev\game\tools\promenade.json')
SAUVEGARDE = ICI / 'promenade.json.avant_ondoyant_20261123'

A = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5   # m : amplitude de l'onde
L1, L2 = 34.0, 13.0                                    # m : grande houle + détail des bords (pelouses seules)
PH_T = 0.06                                            # rad/m : la phase glisse avec l'écart latéral (ruban)
PAS = 1.5                                              # m : rééchantillonnage des contours
MARGE = 0.4                                            # m : distance à garder au bord de l'emprise

if not SAUVEGARDE.exists():
    SAUVEGARDE.write_text(PJ.read_text())
    print('sauvegarde :', SAUVEGARDE.name)
avant = json.loads(SAUVEGARDE.read_text())

# --- emprise du dallage : colonnes côté mer, bord côté rue (comme depuis_image.py) ---------------------------
cols = np.array(avant['columns'], float)
edge = np.array(avant['paving_road_edge'], float)
EMPREINTE = Polygon(list(zip(cols[:, 0], cols[:, 1])) + list(zip(edge[::-1, 0], edge[::-1, 1]))).buffer(0)

# --- ligne médiane du parc, lissée ---------------------------------------------------------------------------
c = cols[np.argsort(cols[:, 0])]
x, y = c[:, 0], (c[:, 1] + c[:, 2]) / 2
fen = max(int(60.0 / max(np.median(np.diff(x)), 1e-6)), 3)
ym = np.convolve(np.r_[[y[0]] * fen, y, [y[-1]] * fen], np.ones(fen) / fen, 'same')[fen:-fen]
mediane = np.column_stack([x, ym])
cum = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(mediane, axis=0), axis=1))]
s_parc = cum[-1]
grid = np.arange(0.0, s_parc, PAS)
mx = np.interp(grid, cum, mediane[:, 0]); my = np.interp(grid, cum, mediane[:, 1])
tang = np.gradient(np.column_stack([mx, my]), axis=0)
tang /= np.linalg.norm(tang, axis=1, keepdims=True)
norm = np.column_stack([-tang[:, 1], tang[:, 0]])

def onde(s, t, detail=True):
    """Déplacement le long de la normale en abscisse curviligne s, écart latéral t (m)."""
    r = s / s_parc
    fondu = min(1.0, min(r, 1.0 - r) * s_parc / 90.0)   # s'éteint sur ~90 m aux deux bouts
    houle = A * math.sin(2 * math.pi * s / L1 + PH_T * t + 0.9)
    if not detail:                                      # la piste ne suit que la grande houle
        return fondu * houle
    return fondu * (houle + 0.34 * A * math.sin(2 * math.pi * s / L2 + 0.5 * PH_T * t + 2.3))

def courbe(pts, fermer):
    p = np.asarray(pts, float)
    if fermer and np.linalg.norm(p[0] - p[-1]) > 1e-9:
        p = np.vstack([p, p[0]])
    L = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.arange(0.0, L[-1], PAS)
    return np.column_stack([np.interp(u, L, p[:, 0]), np.interp(u, L, p[:, 1])])

def deplace(q, detail=True):
    j = np.argmin((q[:, None, 0] - mx[None, :]) ** 2 + (q[:, None, 1] - my[None, :]) ** 2, axis=1)
    v = q - np.column_stack([mx[j], my[j]])
    s = grid[j] + (v * np.column_stack([tang[j, 0], tang[j, 1]])).sum(1)
    t = (v * np.column_stack([norm[j, 0], norm[j, 1]])).sum(1)
    n = np.column_stack([norm[j, 0], norm[j, 1]])
    w = np.array([onde(si, ti, detail) for si, ti in zip(s, t)])
    return q + n * w[:, None]

# --- pelouses : déformées, rognées sur l'emprise, chevauchements vidés --------------------------------------
formes = []
for poly in avant['lawns']:
    g = Polygon(deplace(courbe(poly, True)))
    if not g.is_valid:
        g = g.buffer(0)
    g = g.intersection(EMPREINTE.buffer(-MARGE))
    if g.is_empty:
        continue
    for q in getattr(g, 'geoms', [g]):
        if q.geom_type == 'Polygon' and q.area > 6.0:
            formes.append(q)
formes.sort(key=lambda g: -g.area)
prises, loi = [], []
for g in formes:
    g = g.difference(union_all(prises)) if prises else g
    if not g.is_valid:
        g = g.buffer(0)
    if g.is_empty or g.area < 6.0:
        continue
    for q in getattr(g, 'geoms', [g]):
        if q.geom_type == 'Polygon' and q.area > 6.0:
            loi.append(q); prises.append(q)

tri = []
for g in loi:
    for t_ in constrained_delaunay_triangles(g).geoms:
        if t_.area > 1e-4 and g.buffer(1e-6).contains(t_.representative_point()):
            tri.append([list(map(float, p)) for p in t_.exterior.coords[:3]])

bike = deplace(courbe(avant['bike'], False), detail=False)   # de grandes courbes, pas le détail des bords

d = dict(avant)
d['lawns'] = [[list(map(float, p)) for p in g.exterior.coords[:-1]] for g in loi]
d['lawn_triangles'] = tri
d['bike'] = [[float(p[0]), float(p[1])] for p in bike]
d['revision_ondoyant_20261123'] = (
    'bandes rectangulaires -> jardins ondoyants : pelouses, triangles et piste poussés le long de la normale à la '
    'médiane (amplitude %.1f m, houle %.0f m ; détail des bords %.0f m pour les pelouses seules, la piste garde de '
    'grandes courbes ; fondu aux extrémités), rognés sur l\'emprise du dallage et vidés de leurs chevauchements ; '
    'allées, mobilier et bâtiments inchangés' % (A, L1, L2))
PJ.write_text(json.dumps(d))

surface_avant = sum(Polygon(p).area for p in avant['lawns'])
print('pelouses %d -> %d ; surface %.0f -> %.0f m2 ; triangles %d ; piste %d points' % (
    len(avant['lawns']), len(loi), surface_avant, sum(g.area for g in loi), len(tri), len(d['bike'])))
print('chevauchement restant : %.2f m2' % max(
    [a.intersection(b).area for i, a in enumerate(loi) for b in loi[i + 1:]] or [0.0]))

# --- aperçus ---------------------------------------------------------------------------------------------------
from PIL import Image, ImageDraw
def plan(fichier, portion=None, S=1.6):
    gs = loi if portion is None else [g for g in loi if g.bounds[0] < portion[1] and g.bounds[2] > portion[0]]
    old = [Polygon(p) for p in avant['lawns']] if portion is None else [
        Polygon(p) for p in avant['lawns'] if min(p, key=lambda q: q[0])[0] < portion[1] and max(p, key=lambda q: q[0])[0] > portion[0]]
    bs = np.array(d['bike'], float)
    xs = [v for g in gs for v in (g.bounds[0], g.bounds[2])] or [0, 1]
    ys = [v for g in gs for v in (g.bounds[1], g.bounds[3])] or [0, 1]
    x0, x1 = (portion if portion else (min(xs) - 30, max(xs) + 30))
    y0, y1 = min(ys) - 25, max(ys) + 25
    W, H = int((x1 - x0) * S), int((y1 - y0) * S)
    im = Image.new('RGB', (W, H), (226, 222, 214)); dr = ImageDraw.Draw(im)
    T = lambda a, b: ((a - x0) * S, (y1 - b) * S)
    for g in old:
        dr.line([T(*p) for p in g.exterior.coords], fill=(176, 174, 168), width=1)
    for g in gs:
        dr.polygon([T(*p) for p in g.exterior.coords[:-1]], fill=(111, 154, 78), outline=(44, 74, 28))
    dr.line([T(a, b) for a, b in bs if x0 <= a <= x1], fill=(42, 111, 208), width=max(2, int(S * 2.2)))
    im.save(fichier); print('apercu :', fichier, im.size)

plan(ICI / 'apercu_ondoyant.png')
plan(ICI / 'apercu_ondoyant_zoom.png', portion=(-1000.0, -800.0), S=6.0)
