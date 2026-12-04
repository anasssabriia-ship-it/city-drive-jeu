# Retire la terrasse floue (chaises, tables, clients, parasols fondus dans le maillage) du café Aria, directement dans le glb :
# seuls les indices du maillage « rebuilt » changent (triangles de la terrasse enlevés) ; sommets, UV, matériaux, textures,
# enseigne et nœuds intacts. Sauvegarde : assets/godot/angle_cafe_light.glb.avant_terrasse.
#   python tools/terrasse_aria/retirer_terrasse.py [--essai sortie.glb]
# Critères par îlot (composante connexe) : au-dessus du sol de la terrasse (h >= -0,06 m : les bornes du trottoir, plus bas,
# restent), sous 4,1 m (auvent, poteaux, façade gardés), moins de 3,3 m de large (sol, comptoirs, vitrines gardés), centre dans
# le polygone de la terrasse, pas dans la liste des pièces de façade basses (panneaux, comptoirs, caisson central).
import json, struct, sys, os, shutil
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import cv2
SRC = r'C:\dev\game\assets\godot\angle_cafe_light.glb'
SAUVE = SRC + '.avant_terrasse'
S = 33.687; Z0 = -0.3144
essai = sys.argv[sys.argv.index('--essai')+1] if '--essai' in sys.argv else None
if not os.path.exists(SAUVE): shutil.copy2(SRC, SAUVE)
b = open(SAUVE, 'rb').read()
L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+L])
bin0 = 20 + L + 8
BL = struct.unpack('<I', b[20+L:24+L])[0]
binb = bytearray(b[bin0:bin0+BL])
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]
    n = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(binb[o:o+a['count']*n*np.dtype(dt).itemsize]), dtype=dt).reshape(-1, n) if n > 1 else np.frombuffer(bytes(binb[o:o+a['count']*np.dtype(dt).itemsize]), dtype=dt)
prim = j['meshes'][1]['primitives'][0]
pos = acc(prim['attributes']['POSITION']); idx = acc(prim['indices']).reshape(-1, 3)
m = np.c_[pos[:, 0]*S, -pos[:, 2]*S, (pos[:, 1]-Z0)*S]            # repère du relevé (x, y Blender, h)
nv = len(pos)
e = np.r_[idx[:, [0, 1]], idx[:, [1, 2]]]
nc, comp = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
mn = np.full((nc, 3), 1e9); mx = np.full((nc, 3), -1e9); np.minimum.at(mn, comp, m); np.maximum.at(mx, comp, m)
cen = (mn+mx)/2; ext = mx-mn
# polygone de la terrasse (relevé sur raster_couleur.png, px -> m : x = -16 + 0,02 px, y = 3 - 0,02 px), façade exclue
PX = [(40, 30), (190, 30), (232, 105), (290, 245), (310, 330), (600, 468), (680, 468), (690, 492), (910, 492), (920, 468),
      (1000, 468), (1290, 330), (1310, 245), (1368, 105), (1410, 30), (1570, 30), (1560, 170), (1420, 700), (1010, 895), (590, 895), (175, 700), (45, 175)]
poly = np.array([(-16+x*0.02, 3-y*0.02) for x, y in PX], np.float32)
dedans = np.array([cv2.pointPolygonTest(poly, (float(c[0]), float(c[1])), False) >= 0 for c in cen])
FACADE = {2472, 2517, 2573, 19513, 19518, 19884, 4540, 4706, 5018, 15053, 15123, 15187, 6363, 6423, 6545}
# les îlots du relevé (composantes Blender) n'ont pas les mêmes numéros : on reconnaît les pièces de façade à leur boîte
fac_boites = []
for nom, c0, e0 in (('panneau', (-10.45, -0.5), (1.3, 2.7)), ('panneau', (10.4, -0.6), (1.3, 2.8)), ('comptoir', (-5.6, -5.4), (3.2, 2.0)),
                    ('comptoir', (5.6, -5.4), (3.2, 2.0)), ('caisson', (0.03, -6.0), (3.7, 0.95))):
    fac_boites.append((np.array(c0), np.array(e0)/2 + 0.25))
PAS_FACADE = {2354, 19569, 19570, 19608, 19610, 19659, 4678, 5000, 5007, 5008, 5009, 5046, 5047, 17770, 17771, 17781, 17868, 17869, 17880}
def facade(i):
    # (après contrôle des îlots protégés par ces boîtes : des morceaux de toile des parasols à 2,7-3,4 m et deux clients
    # près des panneaux n'en sont pas -> retirés quand même ; numéros = composantes connexes du glb, stables)
    if i in PAS_FACADE: return False
    return any(np.all(np.abs(cen[i, :2]-c) <= hw) and np.all(ext[i, :2] <= 2*hw) for c, hw in fac_boites) and mx[i, 2] > 1.75
ret = np.zeros(nc, bool); proteges = []
for i in range(nc):
    if not dedans[i] or mn[i, 2] < -0.06 or mx[i, 2] > 4.4 or max(ext[i, 0], ext[i, 1]) > 3.3: continue
    if mx[i, 2] < 0.06 and max(ext[i, 0], ext[i, 1]) > 0.6: continue     # sol (les petites semelles plates des pieds partent)
    if facade(i): proteges.append(i); continue
    ret[i] = True
for i in (16196, 16292): ret[i] = True     # haut du poteau brun penché (x 8, y -11,75) qui montait jusqu'à l'auvent
# bornes bleu-blanc du bord de la terrasse (mobilier de la rue, pas du café) : gardées (relevé : têtes de borne à 1,0-1,15 m)
BORNES = [(-13.55, -4.29), (-14.42, -0.46), (-14.68, 1.20), (-6.04, -13.10), (0.0, -13.61), (6.05, -13.11), (8.32, -12.43),
          (13.53, -4.31), (14.42, -0.45), (14.67, 1.21)]
for i in np.nonzero(ret)[0]:
    if mx[i, 2] < 1.25 and min(np.hypot(cen[i, 0]-x, cen[i, 1]-y) for x, y in BORNES) < 0.32: ret[i] = False
for i in proteges: print('protégé', i, 'c=(%.2f,%.2f) ext=%.2fx%.2f h=%.2f..%.2f' % (cen[i, 0], cen[i, 1], ext[i, 0], ext[i, 1], mn[i, 2], mx[i, 2]))
tri_ret = ret[comp[idx[:, 0]]]
garde = idx[~tri_ret]
print('îlots', nc, 'retirés', int(ret.sum()), 'triangles', len(idx), '->', len(garde), '(-%d)' % int(tri_ret.sum()))
np.save(r'C:\dev\game\tools\terrasse_aria\iles_retirees.npy', np.nonzero(ret)[0])
# trous du sol : le sol de la terrasse était percé sous chaque pied de meuble et chaque client (les pieds bouchaient le
# trou). Bords du sol gardé (sommets soudés par position : ils sont dédoublés aux coutures d'UV), entre -0,2 et +0,25 m,
# dans le polygone -> shapely.polygonize -> trous < 2 m² refermés par triangulation contrainte sur leurs propres sommets ;
# chaque sommet reprend un sommet d'origine d'un triangle de SOL gardé (mêmes UV que le sol autour), aucun sommet ajouté.
import shapely
from shapely.geometry import LineString
from collections import defaultdict
_, rep_inv = np.unique(np.round(pos, 6), axis=0, return_inverse=True); rep_inv = rep_inv.ravel()
g_soude = rep_inv[garde]
tv_ = pos[garde]; nrm_ = np.cross(tv_[:, 1]-tv_[:, 0], tv_[:, 2]-tv_[:, 0]); nrm_ /= np.maximum(np.linalg.norm(nrm_, axis=1, keepdims=True), 1e-12)
represent = {}
for k_sol in (True, False):                              # d'abord les sommets des triangles de sol (normale vers le haut)
    sel = garde[(nrm_[:, 1] > 0.9) == k_sol].ravel()
    for o_ in sel:
        represent.setdefault(int(rep_inv[o_]), int(o_))
ed = defaultdict(int)
for tri in g_soude:
    for a_, b_ in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])): ed[(min(a_, b_), max(a_, b_))] += 1
coord = {}
lignes = []
for (a_, b_), n_ in ed.items():
    if n_ != 1: continue
    pa, pb = m[represent[a_]], m[represent[b_]]
    if not (-0.2 < pa[2] < 0.25 and -0.2 < pb[2] < 0.25): continue
    if cv2.pointPolygonTest(poly, (float(pa[0]), float(pa[1])), False) < 0: continue
    ka = (round(float(pa[0]), 5), round(float(pa[1]), 5)); kb = (round(float(pb[0]), 5), round(float(pb[1]), 5))
    coord[ka] = represent[a_]; coord[kb] = represent[b_]
    lignes.append(LineString([ka, kb]))
trous = [g for g in shapely.polygonize(lignes).geoms if g.area < 2.0]
# Les UV des bords de trou tombent dans des îlots d'atlas différents (cuisson « recuit ») : refermer avec les sommets
# d'origine donnait des taches rayées. Les bouchons sont donc une 2e primitive (même matériau « rebuilt ») avec leurs propres
# sommets : position du bord, normale vers le haut, UV constante = centre d'un triangle de sol voisin (couleur du sol local).
uv0 = acc(prim['attributes']['TEXCOORD_0'])
tri_de = defaultdict(list)
for t_i, tri in enumerate(garde):
    if nrm_[t_i, 1] > 0.9:
        for o_ in tri: tri_de[int(o_)].append(t_i)
_tex = np.load(r'C:\dev\game\tools\terrasse_aria\cafe_m.npz')['tex']          # c_net (lignes du bas vers le haut, comme Blender)
_uvc = uv0[garde].mean(1)
coul_tri = _tex[np.clip(((1-_uvc[:, 1])*_tex.shape[0]).astype(int), 0, _tex.shape[0]-1), np.clip((_uvc[:, 0]*_tex.shape[1]).astype(int), 0, _tex.shape[1]-1)].astype(float)
ctr_m = m[garde].mean(1)
sol_tri = (nrm_[:, 1] > 0.9) & (ctr_m[:, 2] > -0.2) & (ctr_m[:, 2] < 0.25)
bp, bu, bi = [], [], []
for pg in trous:
    ks0 = [coord.get((round(x, 5), round(y, 5))) for x, y in list(pg.exterior.coords)[:-1]]
    tt = next((tri_de[k][0] for k in ks0 if k is not None and tri_de.get(k)), None)
    if tt is None: continue
    # couleur : parmi les triangles de sol à moins de 0,7 m, celui dont le texel est le plus proche de la médiane
    # (le premier voisin tombait souvent sur un texel clair : bouchons visibles en taches pâles)
    c_ = np.array(pg.centroid.coords[0])
    proches = np.nonzero(sol_tri & (np.hypot(ctr_m[:, 0]-c_[0], ctr_m[:, 1]-c_[1]) < 1.5))[0]
    if len(proches) >= 3:
        cols = coul_tri[proches]; med = np.median(cols, 0)
        tt = int(proches[np.argmin(np.abs(cols-med).sum(1))])
    uvc = uv0[garde[tt]].mean(0)
    for t_ in shapely.constrained_delaunay_triangles(pg).geoms:
        ks = [coord.get((round(x, 5), round(y, 5))) for x, y in list(t_.exterior.coords)[:3]]
        if None in ks or len(set(ks)) < 3: continue
        A, B, C = pos[ks[0]], pos[ks[1]], pos[ks[2]]
        if np.cross(B-A, C-A)[1] < 0: ks = [ks[0], ks[2], ks[1]]
        base = len(bp)
        for k in ks: bp.append(pos[k] + np.array([0, 0.00006, 0], np.float32)); bu.append(uvc)   # +2 mm
        bi.append([base, base+1, base+2])
print('trous du sol refermés :', len(trous), 'trous,', len(bi), 'triangles (2e primitive)')
# écriture : indices filtrés au même endroit (le reste de la vue reste, inutilisé), count mis à jour
a = j['accessors'][prim['indices']]; v = j['bufferViews'][a['bufferView']]
o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
data = garde.astype(np.uint32).tobytes()
binb[o:o+len(data)] = data
a['count'] = int(garde.size)
if bi:
    def ajoute(arr, cible, typ, comp_type, minmax=False):
        global binb
        while len(binb) % 4: binb.append(0)
        o_ = len(binb); data_ = arr.tobytes(); binb += data_
        j['bufferViews'].append(dict(buffer=0, byteOffset=o_, byteLength=len(data_), target=cible))
        ac = dict(bufferView=len(j['bufferViews'])-1, componentType=comp_type, count=int(len(arr) if arr.ndim > 1 else arr.size), type=typ)
        if minmax: ac['min'] = [float(x) for x in arr.min(0)]; ac['max'] = [float(x) for x in arr.max(0)]
        j['accessors'].append(ac); return len(j['accessors'])-1
    P_ = np.array(bp, np.float32); N_ = np.tile(np.array([0, 1, 0], np.float32), (len(P_), 1)); U_ = np.array(bu, np.float32)
    I_ = np.array(bi, np.uint32).ravel()
    prim2 = dict(attributes=dict(POSITION=ajoute(P_, 34962, 'VEC3', 5126, True), NORMAL=ajoute(N_, 34962, 'VEC3', 5126), TEXCOORD_0=ajoute(U_, 34962, 'VEC2', 5126)),
                 indices=ajoute(I_, 34963, 'SCALAR', 5125), material=prim['material'])
    j['meshes'][1]['primitives'].append(prim2)
    j['buffers'][0]['byteLength'] = len(binb)
js = json.dumps(j, separators=(',', ':')).encode()
js += b' '*((4-len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12+8+len(js)+8+len(binb)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + bytes(binb)
dest = essai or SRC
open(dest, 'wb').write(out)
print('écrit', dest, len(out))
