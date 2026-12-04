"""Supprime les bâtiments de la carte dans l'îlot du mur végétalisé (2026-11-14, l'utilisateur : « les bâtiments à
l'intérieur du mur doivent être supprimés ») : dans la tuile Unreal (export_unreal/tuiles/tile_-5_-2.glb), les triangles
des bâtiments dont le centre est dans l'îlot, ou que le mur traverse, deviennent dégénérés (indices identiques : même
taille de fichier, Unreal les ignore à l'import). Sauvegarde .bak-20261114 à côté, une fois.
    python tools/mur_vegetalise/vider_ilot.py   (puis réimport de la tuile : import_tuile_unreal.py)"""
import json, struct, shutil, os
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPoint
ICI = os.path.dirname(os.path.abspath(__file__))
PL = json.load(open(os.path.join(ICI, 'plan.json'))); zone = Polygon(PL['zone']); mur = LineString(PL['ligne'])
F = r'C:\dev\game\export_unreal\tuiles\tile_-5_-2.glb'; ORIG = np.array([-4500., 0, 1500.])
if not os.path.exists(F + '.bak-20261114'): shutil.copy(F, F + '.bak-20261114')
d = bytearray(open(F + '.bak-20261114', 'rb').read())                       # (toujours depuis l'original)
n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
    dt, nc = {5126: ('<f4', 4), 5123: ('<u2', 2), 5125: ('<u4', 4)}[a['componentType']], {'SCALAR': 1, 'VEC3': 3, 'VEC2': 2}[a['type']]
    return o, np.frombuffer(bytes(d[o:o + a['count'] * nc * nc and o + a['count'] * nc * nc]), dt).reshape(-1, nc) if False else (o, dt, nc, a['count'])
nd = next(x for x in J['nodes'] if x.get('name', '').startswith('map_5osm_buildings'))
me = J['meshes'][nd['mesh']]
po, pdt, pnc, pcount = acc(me['primitives'][0]['attributes']['POSITION'])[1]
P = np.frombuffer(bytes(d[po:po + pcount * 12]), '<f4').reshape(-1, 3).astype(float)
print('positions', P[:, [0, 2]].min(0).round(1), P[:, [0, 2]].max(0).round(1))
W = P                                                                          # (positions déjà dans le monde)
# connexité : sommets confondus (arrondis au cm) et triangles de toutes les primitives
cle = {}; rep = np.array([cle.setdefault(tuple(np.round(p, 2)), i) for i, p in enumerate(W)])
par = np.arange(len(W))
def f(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
tris = []
for pr in me['primitives']:
    io, idt, inc, ic = acc(pr['indices'])[1]
    I = np.frombuffer(bytes(d[io:io + ic * 2]), '<u2').reshape(-1, 3); tris.append((io, I))
    for a, b, c in rep[I]:
        ra = f(a); rb = f(b)
        if rb != ra: par[rb] = ra
        rc = f(c)
        if rc != ra: par[rc] = ra
lab = np.array([f(i) for i in range(len(W))])
morts = set()
for g in np.unique(lab):
    m = lab == g; pts = W[m][:, [0, 2]]
    if len(pts) < 4: continue
    h = MultiPoint(pts).convex_hull
    if zone.contains(h.centroid) or h.intersects(mur): morts.add(g)
print(len(np.unique(lab)), 'bâtiments dans la tuile ;', len(morts), 'supprimés')
nt = 0
for io, I in tris:
    J2 = I.copy(); k = np.isin(lab[rep[I[:, 0]]], list(morts)); J2[k] = I[k, :1]; nt += int(k.sum())
    d[io:io + J2.size * 2] = J2.astype('<u2').tobytes()
open(F, 'wb').write(d); print(nt, 'triangles neutralisés ->', F)
