"""Grillage vert autour de la grande surface (2026-11-15, l'utilisateur : 22 arbres posés dans l'éditeur, « place ce
grillage » = assets/models_touche_claude/grillage_vert_paysager, forêt derrière comme au mur blanc, bande de ~20 m à
~1 m du grillage, PAS de blocs de haie ; « tout vider dedans » : bâtiments, routes, mobilier, circulation).
    python tools/grillage_foret/plan.py  ->  plan.json (tracé, zone), instances.json (forêt + retraits)"""
import json, math, random, struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.prepared import prep
ICI = Path(__file__).parent; rnd = random.Random(1115)
A = [a for a in json.load(open(ICI.parent / 'unreal' / 'plantes_posees.json', encoding='utf8')) if a['bp'] == 'BP_Arbre']
num = lambda a: int(a['etiquette'][8:]) if a['etiquette'][8:] else 1
P = [np.array([a['x'], a['z']]) for a in sorted(A, key=num)]
# angles adoucis (arcs de 6 m), tracé fermé
def arc(a, b, c, r=6.0):
    d1 = (b - a) / np.linalg.norm(b - a); d2 = (c - b) / np.linalg.norm(c - b); ang = math.acos(max(-1, min(1, d1 @ d2)))
    if ang < .04: return [b]
    r = min(r, .45 * min(np.linalg.norm(b - a), np.linalg.norm(c - b)) / math.tan(ang / 2)); k = r * math.tan(ang / 2)
    t1 = b - d1 * k; nrm = np.array([-d1[1], d1[0]]) * (1 if d1[0] * d2[1] - d1[1] * d2[0] > 0 else -1); ctr = t1 + nrm * r; t2 = b + d2 * k
    a1 = math.atan2(*(t1 - ctr)[::-1]); a2 = math.atan2(*(t2 - ctr)[::-1]); da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    n = max(3, int(abs(da) * r / .6)); return [ctr + r * np.array([math.cos(a1 + da * j / n), math.sin(a1 + da * j / n)]) for j in range(n + 1)]
ligne = []
for i in range(len(P)): ligne += arc(P[i - 1], P[i], P[(i + 1) % len(P)])
ligne.append(ligne[0])
L = LineString(ligne); zone = Polygon(ligne).buffer(0)
# (2026-11-15, l'utilisateur : « le grillage dépasse le trottoir et coupe la route, il ne doit jamais dépasser le trottoir »)
# chaussées, trottoirs et chemins des tuiles d'origine (.bak-20261114) autour du tracé, sauf ceux de l'intérieur (vidé) :
# l'enclos devient la partie libre, le grillage suit son bord à 0,3 m en retrait
import struct, os, shapely
from shapely.geometry import MultiPolygon
from shapely.ops import unary_union
EXP = r'C:\dev\game\export_unreal'; man = json.load(open(os.path.join(EXP, 'manifeste.json'), encoding='utf8'))
# (2026-11-16, l'utilisateur : « supprime toutes les routes qui touchent le grillage ») : les tronçons qui touchent l'enclos
# des arbres (à 1,5 m près) ou y entrent sont fermés et leur chaussée effacée (hors carrefours des routes gardées) ;
# le grillage passe alors devant leur débouché, dans l'alignement du trottoir
_r = json.load(open(ICI.parents[1] / 'assets/roads.json', encoding='utf8')); fermes = []; _bf = []; _bo = []
_proche = zone.buffer(1.5)
for k, e in enumerate(_r['edges']):
    pts = e[5:]
    if len(pts) < 4: continue
    ls = LineString([(pts[i] / 10, pts[i + 1] / 10) for i in range(0, len(pts), 2)])
    if not ls.intersects(zone.buffer(60)): continue
    # (2026-11-16, l'utilisateur : « y a plus d'asphalte ») les boulevards qui longent l'enclos restent : on n'efface que
    # les rues surtout dedans, et les courts bouts (< 60 m) qui y entrent ou y aboutissent ; jamais une voie de 10 m et plus
    # qui n'est pas aux 4/5 dedans
    dedans = ls.intersection(zone.buffer(-1)).length / max(ls.length, 1e-6)
    entre = dedans > .5 or (ls.length < 60 and dedans * ls.length > 3)
    bout = ls.length < 60 and min(zone.distance(Point(ls.coords[0])), zone.distance(Point(ls.coords[-1]))) < 2 and ls.intersection(zone.exterior.buffer(4)).length < .5 * ls.length
    if e[2] >= 100 and dedans < .8: entre = bout = False
    if entre or bout: fermes.append(k); _bf.append(ls.buffer(e[2] / 20 + .3, cap_style=2))
    else: _bo.append(ls.buffer(e[2] / 20 + .5))
EFFACE = unary_union(_bf).difference(unary_union(_bo)) if _bf else Polygon()
EFFACE_TR = EFFACE.buffer(3.0)   # (2026-11-16) les bouts de trottoir des rues effacées (arrondis du carrefour) partent aussi
print(len(fermes), 'tronçons touchent le grillage : fermés, chaussée effacée %.0f m2' % EFFACE.area)
GRAND = zone.buffer(30); INTERIEUR = zone.buffer(-6); tris = []; tris_rs = []
for t in man['tuiles']:
    x0_, x1_, z0_, z1_ = t['bornes']
    if not Polygon([(x0_, z0_), (x1_, z0_), (x1_, z1_), (x0_, z1_)]).intersects(GRAND.exterior.buffer(36)): continue
    F = os.path.join(EXP, t['fichier']); F = F + '.bak-20261114' if os.path.exists(F + '.bak-20261114') else F
    d = open(F, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def vue(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; return B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0), a['count'], a['componentType']
    for nd in J['nodes']:
        if 'mesh' not in nd or not nd.get('name', '').startswith(('map_5osm_roads', 'sidewalks', 'map_5osm_paths')): continue
        me = J['meshes'][nd['mesh']]; po, pc, _ = vue(me['primitives'][0]['attributes']['POSITION'])
        P_ = np.frombuffer(d[po:po + pc * 12], '<f4').reshape(-1, 3)[:, [0, 2]].astype(float)
        for pr in me['primitives']:
            io, ic, it = vue(pr['indices']); I = np.frombuffer(d[io:io + ic * (2 if it == 5123 else 4)], '<u2' if it == 5123 else '<u4').reshape(-1, 3)
            T = P_[I]; c = T.mean(1)
            k = shapely.contains_xy(GRAND, c[:, 0], c[:, 1]) & ~shapely.contains_xy(INTERIEUR, c[:, 0], c[:, 1]) & ~shapely.contains_xy(EFFACE_TR if nd['name'].startswith('sidewalks') else EFFACE, c[:, 0], c[:, 1])
            _t = [Polygon(q) for q in T[k] if abs(np.cross(q[1] - q[0], q[2] - q[0])) > 1e-4]; tris += _t
            if not nd['name'].startswith('map_5osm_paths'):
                k2 = shapely.contains_xy(GRAND, c[:, 0], c[:, 1]) & ~shapely.contains_xy(EFFACE_TR if nd['name'].startswith('sidewalks') else EFFACE, c[:, 0], c[:, 1])
                tris_rs.extend((Polygon(q), tuple(cc), nd['name'].startswith('sidewalks')) for q, cc in zip(T[k2], c[k2]) if abs(np.cross(q[1] - q[0], q[2] - q[0])) > 1e-4)
U = unary_union([t_.buffer(.05) for t_ in tris])
libre = zone.difference(U)
parts = list(libre.geoms) if isinstance(libre, MultiPolygon) else [libre]
ilot = max(parts, key=lambda g: g.area)
ilot = ilot.buffer(4, join_style=2).buffer(-4, join_style=2)          # (encoches des rues intérieures refermées)
# (2026-11-16) jamais sur une chaussée ou un trottoir qui reste : on retranche ceux dont le centre est hors de l'enclos
# (ceux de dedans sont effacés par vider_tuiles), puis ouverture (lisse les dents, reste dedans) ; trois passes
for _ in range(5):
    ilot = max(getattr(ilot, 'geoms', [ilot]), key=lambda g: g.area)
    reste = unary_union([q for q, cc, tr in tris_rs if not ilot.contains(Point(cc))])
    ilot = ilot.difference(reste.buffer(.5))
    ilot = max(getattr(ilot, 'geoms', [ilot]), key=lambda g: g.area).buffer(-6, join_style=1).buffer(6, join_style=1)   # (2026-11-16 : 6 m, crans gommés)
ilot = max(ilot.geoms, key=lambda g: g.area) if hasattr(ilot, 'geoms') else ilot
print('grillage : %d triangles de rue/trottoir ; enclos %.1f -> %.1f ha' % (len(tris), zone.area / 1e4, ilot.area / 1e4))
ligne = [np.array(c) for c in ilot.simplify(.05).exterior.coords]
L = LineString(ligne); zone = Polygon(ligne).buffer(0)
print('grillage %.0f m, surface %.1f ha' % (L.length, zone.area / 1e4))
# forêt : bande de 1 à 21 m derrière le grillage, grille de 3,2 m en quinconce bruitée, comme le mur blanc ;
# petits arbres tree_0 (x0,42-0,58) et buissons fleuris tree_9 (Ixora) au lieu des blocs de haie
# (2026-11-15, l'utilisateur : « une forêt plus dense devant le grillage et des petits arbres denses comme des buissons »)
# premier rang (0,8 à 9 m) serré, grille de 1,7 m : petits arbres touffus (tree_0 x0,25-0,35, ~3 m) et buissons (tree_9) ;
# derrière (9 à 21 m) grille de 2,6 m : arbres de 5-6 m mêlés de petits arbres
avant = prep(zone.buffer(-.8).difference(zone.buffer(-9.0))); fond = prep(zone.buffer(-9.0).difference(zone.buffer(-21.0)))
arbres, buissons = [], []
x0, z0, x1, z1 = zone.bounds
for bande, pas, p_grand in ((avant, 1.7, .12), (fond, 2.6, .6)):
    for i, x in enumerate(np.arange(x0, x1, pas)):
        for z in np.arange(z0 + (pas / 2 if i % 2 else 0), z1, pas):
            q = (x + rnd.uniform(-.35, .35) * pas, z + rnd.uniform(-.35, .35) * pas)
            if not bande.contains(Point(q)): continue
            r = rnd.random()
            # (2026-11-16, l'utilisateur : pas d'arbres à fleurs derrière le grillage, arbres un peu plus petits)
            if r < p_grand: arbres.append([round(q[0], 2), round(q[1], 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.34, .46), 2)])
            else: arbres.append([round(q[0], 2), round(q[1], 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.19, .28), 2)])
# routes de l'intérieur ou qui y passent : fermées
r = _r
for k, e in enumerate(r['edges']):
    pts = e[5:]
    if len(pts) < 4: continue
    ls = LineString([(pts[i] / 10, pts[i + 1] / 10) for i in range(0, len(pts), 2)])
    if k not in fermes and ls.intersects(zone) and ls.intersection(zone).length > 5: fermes.append(k)
json.dump({'_doc': __doc__.split('\n')[0], 'ligne': [np.round(q, 3).tolist() for q in ligne], 'zone': [list(np.round(c, 2)) for c in zone.exterior.coords[:-1]],
           'routes_fermees': fermes, 'chaussee_effacee': [[list(np.round(c, 2)) for c in g.exterior.coords] for g in getattr(EFFACE, 'geoms', [EFFACE]) if not g.is_empty], 'trottoirs_effaces': [[list(np.round(c, 2)) for c in g.exterior.coords] for g in getattr(EFFACE_TR, 'geoms', [EFFACE_TR]) if not g.is_empty]}, open(ICI / 'plan.json', 'w'))
json.dump({'arbres': [], 'arbres_sans_tronc': arbres, 'buissons': buissons, 'retirer': [{'sortes': ['*'], 'poly': [list(np.round(c, 2)) for c in max(getattr(zone.buffer(-.5), 'geoms', [zone.buffer(-.5)]), key=lambda g: g.area).exterior.coords[:-1]]}]},
          open(ICI / 'instances.json', 'w'))
print(len(arbres), 'arbres,', len(buissons), 'buissons ;', len(fermes), 'routes fermées')
