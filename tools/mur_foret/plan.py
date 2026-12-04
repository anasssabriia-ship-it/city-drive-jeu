"""Plan du mur blanc à gradins et de la forêt derrière (2026-11-14, tracé rouge de l'utilisateur -> traits.json) :
- mur : la polyligne, découpée en travées de 4 à 6 m dont la hauteur monte et descend par marches (2,2 à 2,9 m) ;
- forêt : l'intérieur (polyligne refermée), arbres tous les ~3,2 m en quinconce bruité, loin du mur (1,8 m) et des
  chaussées (routes.bin d'Unreal : demi-largeur + 1,5 m), petits arbres (tree_0 réduit) et buissons (tree_9/10/11 agrandis).
    python tools/mur_foret/plan.py  ->  plan.json"""
import json, math, random, struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
ICI = Path(__file__).parent
T = json.load(open(ICI / 'traits.json'))['rouge']
# (2026-11-14, l'utilisateur, trait jaune : « continuer le mur et le coller au bâtiment ») le dernier tronçon est prolongé
# dans son axe jusqu'à la façade du complexe à terrasses (emprise : tools/corniche_escaliers/emprise_complexe.json), 0,3 m dedans
_E = json.load(open(ICI.parent / 'corniche_escaliers' / 'emprise_complexe.json'))['enveloppe']
_a, _b = np.array(T[-2]), np.array(T[-1]); _d = (_b - _a) / np.linalg.norm(_b - _a)
_hit = LineString([_b, _b + _d * 30]).intersection(Polygon(_E).exterior)
if not _hit.is_empty:
    _q = min((np.array(g.coords[0]) for g in getattr(_hit, 'geoms', [_hit])), key=lambda q: np.linalg.norm(q - _b))
    T = T[:-1] + [[round(float(c), 2) for c in _q + _d * .3]]
    print("mur prolongé de %.2f m jusqu'au bâtiment" % (np.linalg.norm(_q - _b) + .3))
rnd = random.Random(14)
ligne = LineString(T)
zone = Polygon(T + [T[0]]).buffer(0)
print('mur %.1f m, zone %.0f m2' % (ligne.length, zone.area))
# chaussées
d = open(r'C:\dev\Casa\Donnees\routes.bin', 'rb').read(); p = 4
NN, NT = struct.unpack('<II', d[p:p + 8]); p += 8 + NN * 8
routes = []
for _ in range(NT):
    A, B, L, Pr, SU, N = struct.unpack('<IIfBBH', d[p:p + 16]); p += 16
    pts = np.frombuffer(d[p:p + N * 8], '<f4').reshape(-1, 2); p += N * 8
    if N >= 2 and zone.buffer(30).intersects(LineString(pts)): routes.append(LineString(pts).buffer(L / 2 + 1.5))
chaussees = unary_union(routes) if routes else Polygon()
libre = prep(zone.difference(chaussees).difference(ligne.buffer(1.8)))
libre_b = prep(zone.difference(chaussees).difference(ligne.buffer(3.6)))   # (buissons : ~4 m de large, ne passent pas par-dessus le mur)
print('chaussées dans la zone : %.0f m2' % zone.intersection(chaussees).area)
# travées du mur : hauteurs en marches
travees = []; s = 0.; h = 2.2
while s < ligne.length - .1:
    l = min(rnd.uniform(4., 6.), ligne.length - s)
    h = min(2.45, max(1.9, h + rnd.choice((-.25, -.25, .25, .25, 0))))   # (2026-11-14, l'utilisateur : mur un peu plus bas ; avant 2,2-2,9)
    travees.append([round(s, 2), round(s + l, 2), round(h, 2)]); s += l
# forêt
arbres, buissons = [], []
# (2026-11-14, l'utilisateur : « la forêt doit être moins dense dans quelques parties ») densité modulée par un bruit lisse :
# des clairières où il ne reste qu'un arbre sur quatre, des parties claires, le reste plein
_c = [(rnd.uniform(*zone.bounds[0::2]), rnd.uniform(*zone.bounds[1::2]), rnd.uniform(14, 26)) for _ in range(int(zone.area / 900) + 3)]
def densite(q):
    v = sum(math.exp(-((q[0] - cx) ** 2 + (q[1] - cz) ** 2) / (2 * r * r)) for cx, cz, r in _c[::3])
    return 1. if v < .5 else (.65 if v < .9 else .3)
x0, z0, x1, z1 = zone.bounds; pas = 3.2
for i, x in enumerate(np.arange(x0, x1, pas)):
    for z in np.arange(z0 + (pas / 2 if i % 2 else 0), z1, pas):
        q = (x + rnd.uniform(-1.1, 1.1), z + rnd.uniform(-1.1, 1.1))
        if not libre.contains(Point(q)): continue
        if rnd.random() > densite(q): continue
        if rnd.random() >= .55 and not libre_b.contains(Point(q)): continue
        if rnd.random() < .55: arbres.append([round(q[0], 2), round(q[1], 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.42, .58), 2)])   # (2026-11-14 : arbres plus petits, avant .55-.78)
        else: buissons.append([round(q[0], 2), round(q[1], 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(1.7, 2.4), 2), rnd.choice(('tree_9', 'tree_10', 'tree_11'))])
# une haie de buissons serrés juste derrière le mur (la masse verte de la photo)
cote = 1 if zone.contains(Point(np.array(ligne.interpolate(5).coords[0]) + .01)) else 1
s = 1.
while s < ligne.length - 1:
    a = np.array(ligne.interpolate(s).coords[0]); b = np.array(ligne.interpolate(s + .5).coords[0]); t = (b - a) / max(1e-6, np.linalg.norm(b - a))
    for sg in (1, -1):
        q = a + np.array([-t[1], t[0]]) * sg * 3.0
        if libre.contains(Point(q)): buissons.append([round(q[0], 2), round(q[1], 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(1.8, 2.3), 2), rnd.choice(('tree_10', 'tree_11'))])
    s += rnd.uniform(2.0, 2.6)
json.dump({'_doc': __doc__.split('\n')[0], 'mur': T, 'travees': travees, 'zone': [list(map(lambda v: round(v, 2), c)) for c in zone.exterior.coords[:-1]],
           'arbres': arbres, 'buissons': buissons}, open(ICI / 'plan.json', 'w'))
print(len(travees), 'travées ;', len(arbres), 'arbres ;', len(buissons), 'buissons')
