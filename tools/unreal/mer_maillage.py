# Mer (2026-11-12, « y a pas la mer ») : maillage de la mer d'après la carte du rivage du jeu (assets/map/shore.png :
# 0 = terre), au niveau de la mer du jeu (-0,35 m). Cases de 10 m qui touchent la mer, fusionnées en bandes par rangée,
# sauf autour des trémies / passages souterrains (la mer passerait dessous) ; au-delà de la carte, la mer continue sur
# 25 km. L'ancien plan de ambiance.py ne faisait que 400 m de côté (plan d'1 m x 400). Écrit
# export_unreal/mer/SM_Casa_Mer.glb (coordonnées du jeu) ; import + matériau d'eau du plugin Water : mer_import.py.
import json, os, struct
import numpy as np
from PIL import Image

JEU = r'C:\dev\game'
SORTIE = os.path.join(JEU, 'export_unreal', 'mer'); os.makedirs(SORTIE, exist_ok=True)
carte = json.load(open(os.path.join(JEU, 'assets', 'map', 'map.json')))
rive = np.array(Image.open(os.path.join(JEU, 'assets', 'map', 'shore.png')))
if rive.ndim == 3: rive = rive[..., 0]
px = carte['size'] / rive.shape[0]
man = json.load(open(os.path.join(JEU, 'export_unreal', 'manifeste.json'), encoding='utf8'))
CREUX = []
for r in man['reperes'] + man['reperesTraites']:
    nom = (r.get('url') or r.get('source') or r.get('fichier') or '').lower()
    if r.get('bornes') and any(k in nom for k in ('tremie', 'underpass', 'enterre', 'fosse', 'tunnel')):
        (x0, _, z0), (x1, _, z1) = r['bornes']; CREUX.append((x0 - 10, z0 - 10, x1 + 10, z1 + 10, nom))
Y = -0.35
# contour du rivage (courbe de niveau à 0,5 m de la carte du jeu, comme le masque de la mer du jeu), îlots compris,
# moins les trémies ; triangulé tel quel (bord lisse, pas d'escalier de cases)
from skimage import measure
import shapely
from shapely.geometry import Polygon, box
from functools import reduce
img = np.pad(rive.astype(float), 1, constant_values=0)
contours = measure.find_contours(img, 0.5)
polys = []
for c in contours:
    if len(c) < 4: continue
    xs = carte['minX'] + (c[:, 1] - 1 + 0.5) * px; zs = carte['minZ'] + (c[:, 0] - 1 + 0.5) * px
    pg = Polygon(np.c_[xs, zs]).buffer(0)
    if pg.area > 50: polys.append(pg)
mer = reduce(lambda u, v: u.symmetric_difference(v), polys)
# (2026-11-22) le cadre englobant d'une fosse peut déborder sur la mer (fosse d'Anfa Place : 460 x 440 m, un « trou » sans
# eau ni sol devant le mall) : on ne retire que l'emprise de ses parties sous le sol (sommets < -0,5 m), + 8 m
import sys as _sys; _sys.path.insert(0, 'C:/dev/game/resultats_codex/remplacement_villas_cotieres/scripts')
def emprise(nom, cadre):
    f = os.path.join(JEU, nom.replace('/', os.sep))
    try:
        from glb import GLB
        P = np.concatenate([np.asarray(p_, float) for _, _, p_, _ in GLB(f).geometry((0, 0, 0))])
        b = P[P[:, 1] < -0.5]
        if len(b) > 3: return shapely.MultiPoint(b[:, [0, 2]]).convex_hull.buffer(8)
    except Exception as e: print('emprise', nom, e)
    return cadre
for cx0, cz0, cx1, cz1, nom in CREUX: mer = mer.difference(emprise(nom, box(cx0, cz0, cx1, cz1)))
# (2026-11-22) plages ajoutées par-dessus la mer (tools/anfa_cote/plage.json « retirer_mer ») : pas d'eau dessous
for _pj in ('C:/dev/game/tools/anfa_cote/plage.json',):
    if os.path.exists(_pj): mer = mer.difference(Polygon(json.load(open(_pj))['retirer_mer']).buffer(0))
mer = mer.simplify(1.0)
print('mer : %.1f km², %d polygones' % (mer.area / 1e6, len(getattr(mer, 'geoms', [mer]))))
tris = []
for pg in getattr(mer, 'geoms', [mer]):
    for t in shapely.constrained_delaunay_triangles(pg).geoms:
        tris.append(np.array(t.exterior.coords)[:3])
quads = []
# au large : quatre grandes bandes autour de la carte (on ne voit que la mer de ce côté)
X0, Z0 = carte['minX'], carte['minZ']; X1, Z1 = X0 + carte['size'], Z0 + carte['size']; M = 25000
quads += [(X0 - M, Z0 - M, X1 + M, Z0), (X0 - M, Z1, X1 + M, Z1 + M), (X0 - M, Z0, X0, Z1), (X1, Z0, X1 + M, Z1)]
# terre au-delà de la carte côté continent ? (la carte va jusqu'au bord : on garde seulement les bandes côté mer)
bords = {'nord': rive[:3].mean(), 'sud': rive[-3:].mean(), 'ouest': rive[:, :3].mean(), 'est': rive[:, -3:].mean()}
print('mer aux bords de la carte (moyenne, 0 = terre) :', {k: round(float(v), 1) for k, v in bords.items()})
garde = [bords['nord'] > 200, bords['sud'] > 200, bords['ouest'] > 200, bords['est'] > 200]   # (bord surtout en mer seulement)
quads = quads[:-4] + [q for q, g in zip(quads[-4:], garde) if g]
pos, nor, uv, idx = [], [], [], []
for t in tris:
    k = len(pos)
    for x, z in t: pos.append((x, Y, z)); nor.append((0, 1, 0)); uv.append((x / 50.0, z / 50.0))
    a_, b_, c_ = np.array(t[0]), np.array(t[1]), np.array(t[2])
    # face vers le haut : (b-a) x (c-a) en (x, z) doit donner y > 0 -> sens horaire vu du dessus dans (x, z)
    cr = (b_[0] - a_[0]) * (c_[1] - a_[1]) - (b_[1] - a_[1]) * (c_[0] - a_[0])
    idx += [k, k + 1, k + 2] if cr < 0 else [k, k + 2, k + 1]
for x0, z0, x1, z1 in quads:
    k = len(pos)
    for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
        pos.append((x, Y, z)); nor.append((0, 1, 0)); uv.append((x / 50.0, z / 50.0))
    idx += [k, k + 2, k + 1, k, k + 3, k + 2]   # face vers le haut (y)
pos, nor, uv, idx = (np.array(pos, np.float32), np.array(nor, np.float32), np.array(uv, np.float32), np.array(idx, np.uint32))
# toutes les faces vers le haut (+y)
T = idx.reshape(-1, 3); a, b, c = pos[T[:, 0]], pos[T[:, 1]], pos[T[:, 2]]
bas = np.cross(b - a, c - a)[:, 1] < 0; T[bas] = T[bas][:, [0, 2, 1]]; idx = T.reshape(-1)
corps = bytearray(); vues = []; acces = []
def ajouter(a, typ, cible, mn=False, comp=5126):
    global corps
    off = len(corps); corps += a.tobytes()
    while len(corps) % 4: corps += b'\0'
    vues.append({'buffer': 0, 'byteOffset': off, 'byteLength': a.nbytes, 'target': cible})
    d = {'bufferView': len(vues) - 1, 'componentType': comp, 'count': int(len(a) if a.ndim > 1 else a.size), 'type': typ}
    if mn: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
    acces.append(d); return len(acces) - 1
p = ajouter(pos, 'VEC3', 34962, True); nn = ajouter(nor, 'VEC3', 34962); u = ajouter(uv, 'VEC2', 34962); i = ajouter(idx, 'SCALAR', 34963, comp=5125)
gl = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'name': 'SM_Casa_Mer', 'nodes': [0]}],
      'nodes': [{'name': 'SM_Casa_Mer', 'mesh': 0}], 'materials': [{'name': 'M_Casa_Eau'}],
      'meshes': [{'primitives': [{'attributes': {'POSITION': p, 'NORMAL': nn, 'TEXCOORD_0': u}, 'indices': i, 'material': 0}]}],
      'buffers': [{'byteLength': len(corps)}], 'bufferViews': vues, 'accessors': acces}
j = json.dumps(gl).encode()
while len(j) % 4: j += b' '
open(os.path.join(SORTIE, 'SM_Casa_Mer.glb'), 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(j) + len(corps)) + struct.pack('<I', len(j)) + b'JSON' + j + struct.pack('<I', len(corps)) + b'BIN\0' + bytes(corps))
print(len(tris), 'triangles du contour,', len(quads), 'bandes au large,', len(CREUX), 'creux exclus ->', os.path.join(SORTIE, 'SM_Casa_Mer.glb'))
