"""Tracé du mur du GO SLOW le long du trottoir (2026-11-14, l'utilisateur : « le mur doit suivre la forme du trottoir ») :
dans les tuiles d'origine (.bak-20261114), les triangles de chaussées et trottoirs du pourtour de l'enclos des arbres
(pas ceux des petites rues intérieures, qui disparaissent) ; l'îlot = la partie libre qui contient l'enclos ; le mur suit
son bord à 0,3 m en retrait, ouvert au GO SLOW (les deux bouts entrent de 0,4 m dans son emprise).
    python tools/mur_vegetalise/trottoir.py  ->  ligne_trottoir_go_slow.json"""
import json, struct, os
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union
import shapely
ICI = os.path.dirname(os.path.abspath(__file__)); EXP = r'C:\dev\game\export_unreal'
pp = {a['etiquette']: a for a in json.load(open(os.path.join(ICI, '..', 'unreal', 'plantes_posees.json'), encoding='utf8')) if a['bp'] == 'BP_Arbre'}
ARB = [(pp[k]['x'], pp[k]['z']) for k in ['BP_Arbre'] + ['BP_Arbre%d' % i for i in range(2, 9)]]
ENCLOS = Polygon(ARB).buffer(0)
EMP = Polygon(json.load(open(os.path.join(ICI, 'emprise_go_slow.json')))['enveloppe'])
man = json.load(open(os.path.join(EXP, 'manifeste.json'), encoding='utf8'))
GRAND = ENCLOS.buffer(40); INTERIEUR = ENCLOS.buffer(-3)    # (les rues intérieures, qui disparaissent, ne bordent pas)
tris = []
for t in man['tuiles']:
    x0, x1, z0, z1 = t['bornes']
    if not Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]).intersects(GRAND): continue
    F = os.path.join(EXP, t['fichier']); F = F + '.bak-20261114' if os.path.exists(F + '.bak-20261114') else F
    d = open(F, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def vue(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; return B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0), a['count'], a['componentType']
    for nd in J['nodes']:
        if 'mesh' not in nd or not nd.get('name', '').startswith(('map_5osm_roads', 'sidewalks', 'map_5osm_paths')): continue   # (paths : la piste verte le long du boulevard)
        me = J['meshes'][nd['mesh']]; po, pc, _ = vue(me['primitives'][0]['attributes']['POSITION'])
        P = np.frombuffer(d[po:po + pc * 12], '<f4').reshape(-1, 3)[:, [0, 2]].astype(float)
        for pr in me['primitives']:
            io, ic, it = vue(pr['indices']); I = np.frombuffer(d[io:io + ic * (2 if it == 5123 else 4)], '<u2' if it == 5123 else '<u4').reshape(-1, 3)
            T = P[I]; c = T.mean(1)
            k = shapely.contains_xy(GRAND, c[:, 0], c[:, 1]) & ~shapely.contains_xy(INTERIEUR, c[:, 0], c[:, 1])
            tris += [Polygon(q) for q in T[k] if abs(np.cross(q[1] - q[0], q[2] - q[0])) > 1e-4]
print(len(tris), 'triangles de chaussée / trottoir autour')
U = unary_union([t.buffer(.05) for t in tris])
libre = GRAND.difference(U)
parts = list(libre.geoms) if isinstance(libre, MultiPolygon) else [libre]
ilot = max(parts, key=lambda g: g.intersection(ENCLOS).area)
ilot = ilot.buffer(5, join_style=2).buffer(-5, join_style=2)   # (encoches laissées par le bout des rues intérieures refermées)
print('îlot %.0f m2 (enclos des arbres %.0f m2)' % (ilot.area, ENCLOS.area))
_b = ilot.buffer(-.3)
_b = max(_b.geoms, key=lambda g: g.area) if hasattr(_b, 'geoms') else _b
bord = _b.simplify(.25).exterior
# le tour de l'îlot, en partant du point du bord le plus proche de l'arbre 1 (au GO SLOW, côté boulevard), dans le sens
# arbre 2 -> arbre 6 ; puis (pas de trottoir côté GO SLOW, au nord-est) le tracé des arbres 6 -> 7 -> 8
R_ = np.array(bord.coords)[:-1]
i0 = int(np.argmin(np.hypot(*(R_ - ARB[0]).T)))
pts = np.vstack([R_[i0:], R_[:i0 + 1]])
L = LineString(pts)
if L.project(Point(ARB[1])) > L.project(Point(ARB[5])): pts = pts[::-1]; L = LineString(pts)
# départ : on recule jusqu'à la façade du GO SLOW (le point du bord le plus proche de l'arbre 1 peut en être un peu loin)
d0 = pts[0] - pts[1]; d0 /= np.linalg.norm(d0)
x = LineString([pts[1], pts[0] + d0 * 15]).intersection(EMP.exterior)
q0 = [np.array(g.coords[0]) for g in getattr(x, 'geoms', [x]) if not g.is_empty]
pts[0] = (min(q0, key=lambda v: np.linalg.norm(v - pts[1])) if q0 else pts[0]) + d0 * .4
L = LineString(pts)
print('départ à %.1f m du GO SLOW ; arbre 2 à %.1f m du bord, arbre 6 à %.1f m' % (EMP.distance(Point(pts[0])), L.distance(Point(ARB[1])), L.distance(Point(ARB[5]))))
from shapely.ops import substring
s6 = L.project(Point(ARB[5]))
base = np.array(substring(L, 0, s6 - 8).coords)
e7, e8 = np.array(ARB[6]), np.array(ARB[7]); dd = (e8 - e7) / np.linalg.norm(e8 - e7)
x = LineString([e7, e8 + dd * 20]).intersection(EMP.exterior)
q = [np.array(g.coords[0]) for g in getattr(x, 'geoms', [x]) if not g.is_empty]
fin = (min(q, key=lambda v: np.linalg.norm(v - e7)) if q else e8) + dd * .3
# arc de 7 m aux deux angles ajoutés (6 et 7)
def arc(a, b, c, r=7.0):
    d1 = (b - a) / np.linalg.norm(b - a); d2 = (c - b) / np.linalg.norm(c - b)
    ang = np.arccos(np.clip(d1 @ d2, -1, 1))
    if ang < .05: return [b]
    r = min(r, .45 * min(np.linalg.norm(b - a), np.linalg.norm(c - b)) / np.tan(ang / 2)); k = r * np.tan(ang / 2)
    t1 = b - d1 * k; nrm = np.array([-d1[1], d1[0]]) * (1 if np.cross(d1, d2) > 0 else -1); ctr = t1 + nrm * r
    t2 = b + d2 * k; a1 = np.arctan2(*(t1 - ctr)[::-1]); a2 = np.arctan2(*(t2 - ctr)[::-1]); da = (a2 - a1 + np.pi) % (2 * np.pi) - np.pi
    n = max(3, int(abs(da) * r / .6)); return [ctr + r * np.array([np.cos(a1 + da * j / n), np.sin(a1 + da * j / n)]) for j in range(n + 1)]
e6 = np.array(ARB[5])
pts = np.vstack([base] + [np.array(arc(base[-1], e6, e7))] + [np.array(arc(e6, e7, fin))] + [fin[None]])
L = LineString(pts)
print('mur %.0f m, bouts à %.1f et %.1f m du GO SLOW ; portail (arbre 2) à %.1f m du tracé' % (L.length, EMP.distance(Point(pts[0])), EMP.distance(Point(pts[-1])), L.distance(Point(ARB[1]))))
json.dump({'ligne': np.round(pts, 3).tolist(), 'ilot': [list(np.round(c, 2)) for c in ilot.exterior.coords[:-1]]}, open(os.path.join(ICI, 'ligne_trottoir_go_slow.json'), 'w'))
