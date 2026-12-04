# (2026-12-02) « affine le maillot, il n'est pas bien fini au bord » : la coque du t-shirt de separer_tshirt.py était
# découpée face par face d'après la couleur de la texture -> bas, manches et col dentelés (dents de triangles), éclats
# isolés (filet rouge sur le cou, morceaux sur le jean), fentes sous les bras (traînées couleur peau de la texture),
# bord d'épaisseur nulle, maillot peint du corps visible sous le bord.
# Ici la coque est refaite depuis le corps (même maillage, mêmes UV, mêmes poids de peau) :
#   - zone par les os (poids dominant : bassin / colonne / torse / épaules ; bras jusqu'au bout de manche peint), pas par
#     la couleur -> ni fente ni trou ; le col seul suit la couleur (encolure en V), puis son bord est lissé ;
#   - bas et bouts de manches coupés par des plans (bisect) à la hauteur du maillot peint -> bords nets et réguliers ;
#   - les sommets dont la texture n'est pas le maillot (peau des fentes, jean) prennent l'UV du sommet maillot le plus
#     proche -> plus de traînée de peau / de jean sur la coque ;
#   - coque poussée de 0,8 cm (bas +2,2 cm, manches +1,2 cm), puis ourlet : bord roulé et bande retournée vers
#     l'intérieur (1,6 cm, 0,55 cm sous la coque) -> vraie épaisseur, et le corps n'est pas visible sous le bord ;
#   - couture : sillon de 1,5 mm à 1,6 cm du bas et des bouts de manches.
#   blender -b -P tools/tissu/refaire_tshirt.py -- <entrée.glb (morocco_peau)> <sortie.glb> [rapport.json]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--') + 1:]
src, dst = args[:2]
R = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Ico'): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
ancien = next((o for o in bpy.data.objects if o.type == 'MESH' and 'tshirt' in o.name.lower()), None)
corps = max((o for o in bpy.data.objects if o.type == 'MESH' and o is not ancien), key=lambda o: len(o.data.vertices))
mat_ts = ancien.data.materials[0] if ancien else corps.data.materials[0]
if ancien: bpy.data.objects.remove(ancien)
img = next(n.image for n in corps.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'diffuse' in n.image.name.lower())
W, H = img.size; px = img.pixels[:]
def couleur(uv):
    x = min(W - 1, max(0, int((uv[0] % 1) * W))); y = min(H - 1, max(0, int((uv[1] % 1) * H)))
    i = (y * W + x) * 4; return px[i], px[i + 1], px[i + 2]
def rouge(c): r, g, b = c; return r > .35 and g < .22 and b < .22 and r > 2.2 * g
def vert(c): r, g, b = c; return g > .12 and g > 1.3 * r and g > 1.2 * b and r < .35
def peau(c): r, g, b = c; return r > .35 and g > .22 and r > g > b and (r - b) > .12 and not (g > .6 and b > .55)
def jean(c): r, g, b = c; return b > r + .05 and b > .2
def etranger(c): return peau(c) or jean(c)
os_ = {b.name: arm.matrix_world @ b.head_local for b in arm.data.bones}

bpy.ops.object.select_all(action='DESELECT'); corps.select_set(True); bpy.context.view_layer.objects.active = corps
bpy.ops.object.duplicate()
ts = bpy.context.active_object; ts.name = 'tshirt'; ts.data.name = 'tshirt'
me = ts.data; me.materials.clear(); me.materials.append(mat_ts)
try: bpy.ops.mesh.customdata_custom_splitnormals_clear()   # normales lissées du corps (lisser_peau) : recalculées ici
except Exception as e: print('normales', e)
bm = bmesh.new(); bm.from_mesh(me)
cbras = bm.faces.layers.int.new('bras')
uvl = bm.loops.layers.uv.active; dl = bm.verts.layers.deform.active
noms = {g.index: g.name for g in ts.vertex_groups}
bm.faces.ensure_lookup_table()
def dominant(f):
    s = {}
    for v in f.verts:
        for k, w in v[dl].items(): s[noms[k]] = s.get(noms[k], 0) + w
    return max(s, key=s.get) if s else ''
def uvc(f): return sum((l[uvl].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
TORSE = {'Hips', 'Spine', 'Chest', 'LeftShoulder', 'RightShoulder', 'LeftUpLeg', 'RightUpLeg'}
def t_bras(p, cote):
    a, b = os_[cote + 'Arm'], os_[cote + 'ForeArm']; ax = b - a
    return (p - a).dot(ax) / ax.length_squared
info = [(f, dominant(f), f.calc_center_median(), couleur(uvc(f))) for f in bm.faces]
# hauteur du bas peint : 8 % les plus bas des faces rouges du torse (hors bras)
zr = sorted(min(v.co.z for v in f.verts) for f, d, c, col in info if d in ('Hips', 'Spine') and rouge(col) and abs(c.x) < .2)
z_bas = zr[int(.08 * len(zr))]
# bout de manche peint : 98 % des faces rouges / vertes du bras
t_fin = {}
for cote in ('Left', 'Right'):
    ts_ = sorted(t_bras(c, cote) for f, d, c, col in info if d == cote + 'Arm' and (rouge(col) or vert(col)))
    t_fin[cote] = ts_[int(.98 * len(ts_))]
R['z_bas_m'] = round(z_bas, 3); R['t_manche'] = {k: round(v, 3) for k, v in t_fin.items()}
z_col = os_['Neck'].z - .10
garder = set()
for f, d, c, col in info:
    if d in TORSE:
        if c.z < z_bas - .03: continue
        if c.z > z_col and math.hypot(c.x, c.y) < .11 and peau(col): continue   # encolure en V (près du cou seulement : sinon fente le long de l'épaule)
        garder.add(f)
    elif d == 'Neck' and not peau(col) and c.z < os_['Neck'].z + .08:
        garder.add(f)   # liseré du col peint sur la base du cou (poids du cou) : il manquait, le corps dépassait au-dessus
    elif d in ('LeftArm', 'RightArm'):
        if t_bras(c, d[:-3]) < t_fin[d[:-3]] + .04: garder.add(f)
for f, d, c, col in info:
    if d in ('LeftArm', 'RightArm') and f in garder: f[cbras] = 1 if c.x > 0 else 2
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in garder], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
# coupes nettes : bas (plan horizontal) puis chaque manche (plan perpendiculaire au bras, seulement sur le bras)
r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, z_bas)), plane_no=Vector((0, 0, 1)))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < z_bas], context='FACES')
for cote in ('Left', 'Right'):
    a, b = os_[cote + 'Arm'], os_[cote + 'ForeArm']; ax = (b - a).normalized(); p0 = a + (b - a) * t_fin[cote]
    s = 1 if cote == 'Left' else -1
    k = 1 if cote == 'Left' else 2
    bras = [f for f in bm.faces if f[cbras] == k]
    geom = list({x for f in bras for x in list(f.verts) + list(f.edges)}) + bras
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p0, plane_no=ax)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[cbras] == k and (f.calc_center_median() - p0).dot(ax) > 0], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# îlots : on garde le plus grand
bm.faces.ensure_lookup_table()
vu = set(); comps = []
for f in bm.faces:
    if f.index in vu: continue
    pile = [f]; c = []; vu.add(f.index)
    while pile:
        g = pile.pop(); c.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in vu: vu.add(h.index); pile.append(h)
    comps.append(c)
comps.sort(key=len, reverse=True)
bmesh.ops.delete(bm, geom=[f for c in comps[1:] for f in c], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
R['ilots_retires'] = sum(len(c) for c in comps[1:])

def boucles():
    bords = {e for e in bm.edges if e.is_boundary}; res = []
    while bords:
        e0 = bords.pop(); v0, v = e0.verts; ch = [v0, v]
        while v is not v0:
            s_ = [x for x in v.link_edges if x in bords]
            if not s_: break
            e = s_[0]; bords.discard(e); v = e.other_vert(v); ch.append(v)
        if ch[-1] is v0: ch.pop()
        res.append(ch)
    return res
def perim(c): return sum((c[i].co - c[(i + 1) % len(c)].co).length for i in range(len(c)))
B = sorted(boucles(), key=perim, reverse=True)
R['boucles'] = [round(perim(c) * 100, 1) for c in B[:8]]
# petits trous (< 30 cm) bouchés
for c in B[4:]:
    if perim(c) > .30: continue
    es = [e for i in range(len(c)) for e in c[i].link_edges if e.other_vert(c[i]) is c[(i + 1) % len(c)]]
    uvs = {v: v.link_loops[0][uvl].uv.copy() for v in c}
    try:
        r_ = bmesh.ops.holes_fill(bm, edges=es, sides=len(c) + 1)
        for f in r_['faces']:
            for l in f.loops: l[uvl].uv = uvs.get(l.vert, l[uvl].uv)
        bmesh.ops.triangulate(bm, faces=r_['faces'])
    except Exception as ex: print('trou', ex)
B = sorted(boucles(), key=perim, reverse=True)[:4]
def nom_boucle(c):
    z = sum(v.co.z for v in c) / len(c); x = sum(v.co.x for v in c) / len(c)
    if abs(z - z_bas) < .03: return 'bas'
    if abs(x) > .12: return 'manche_g' if x > 0 else 'manche_d'
    return 'col'
N = {id(c): nom_boucle(c) for c in B}
def dentele(c): return 1000 * sum((c[i].co - (c[i - 1].co + c[(i + 1) % len(c)].co) / 2).length for i in range(len(c))) / len(c)
R['bords'] = {N[id(c)]: {'perimetre_cm': round(perim(c) * 100, 1), 'dentele_mm': round(dentele(c), 2)} for c in B}
# col : bord lissé le long de la boucle et reprojeté sur la surface
ref = bm.copy(); bvh = BVHTree.FromBMesh(ref)
for c in B:
    if N[id(c)] != 'col': continue
    an1 = {e.other_vert(v) for v in c for e in v.link_edges if not e.other_vert(v).is_boundary}
    for it in range(160):   # encolure : lissage de Taubin (sans rétrécir : le Laplacien simple tirait le bord du col
        # 2-3 cm sous le liseré peint du corps, qui dépassait au-dessus avec un trait sombre), puis anneau voisin détendu
        P = [v.co.copy() for v in c]; n = len(c); k_ = .5 if it % 2 == 0 else -.53
        for i, v in enumerate(c): v.co = bvh.find_nearest(P[i] + k_ * ((P[i - 1] + P[(i + 1) % n]) / 2 - P[i]))[0]
        if it % 4 == 3:
            for w in an1:
                nb = [e.other_vert(w).co for e in w.link_edges]
                w.co = bvh.find_nearest(.6 * w.co + .4 * sum(nb, Vector()) / len(nb))[0]
    R['bords']['col']['perimetre_lisse_cm'] = round(perim(c) * 100, 1)
    R['bords']['col']['dentele_lisse_mm'] = round(dentele(c), 2)
ref.free()
# UV par face (une face aux coins d'UV mélangés traversait l'atlas : traînées bleues / blanches) :
#  - face dont la texture n'est pas le maillot (peau des fentes sous les bras, jean) -> UV unique d'une face rouge proche ;
#  - liseré des manches : coupe parallèle au bout de manche (2,2 cm) et faces au-delà d'un vert uni ; le col garde le
#    liseré vert peint (il était propre).
bm.faces.ensure_lookup_table()
def uvf(f): return sum((l[uvl].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
rouges = [f for f in bm.faces if rouge(couleur(uvf(f))) and all(rouge(couleur(l[uvl].uv)) for l in f.loops)]
kd = KDTree(len(rouges))
for i, f in enumerate(rouges): kd.insert(f.calc_center_median(), i)
kd.balance()
uv_rouge = [uvf(f) for f in rouges]
corriges = 0
for f in bm.faces:
    c_ = f.calc_center_median()
    if not ((abs(c_.x) > .12 and c_.z < 1.30) or c_.z < z_bas + .06): continue   # côtés sous les bras et bas seulement : écusson, numéro, motifs intacts
    if any(etranger(couleur(l[uvl].uv)) for l in f.loops) or etranger(couleur(uvf(f))):
        uv = uv_rouge[kd.find(f.calc_center_median())[1]]; corriges += 1
        for l in f.loops: l[uvl].uv = uv
R['faces_uv_corrigees'] = corriges
verts_vert = sorted((f for f in bm.faces if f[cbras] and vert(couleur(uvf(f)))), key=lambda f: -(lambda c: c[1] - max(c[0], c[2]))(couleur(uvf(f))))
# texel du liseré choisi au milieu d'une zone verte uniforme (fenêtre 17 x 17 px) : en jeu, les mips de la texture
# mélangeaient le texel isolé avec le rouge / le brun voisin (liseré brun foncé)
import numpy as np
IMG = np.array(px, dtype=np.float32).reshape(H, W, 4)[:, :, :3]
def fenetre(uv, r=8):
    x = min(W - 1 - r, max(r, int((uv[0] % 1) * W))); y = min(H - 1 - r, max(r, int((uv[1] % 1) * H)))
    z = IMG[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 3)
    vert_ = (z[:, 1] > 1.3 * z[:, 0]) & (z[:, 1] > 1.2 * z[:, 2]) & (z[:, 1] > .15)
    return vert_.mean(), z.mean(0)
cands = []
for f in verts_vert[:400]:
    part, moy = fenetre(uvf(f))
    cands.append((part, moy[1], f))
cands.sort(key=lambda c: (-round(c[0], 2), -c[1]))
uv_vert = uvf(cands[0][2]) if cands else None
if cands: R['liseré_texel'] = {'part_verte': round(float(cands[0][0]), 2), 'vert': round(float(cands[0][1]), 3)}
R['liseres'] = 0
for cote in ('Left', 'Right'):
    a_, b_ = os_[cote + 'Arm'], os_[cote + 'ForeArm']; ax = (b_ - a_).normalized(); k = 1 if cote == 'Left' else 2
    p1 = a_ + (b_ - a_) * t_fin[cote] - ax * .032
    # bras : faces du bras ET faces du torse sous l'aisselle qui touchent la manche (sinon encoche rouge / vert peint)
    s_ = 1 if cote == 'Left' else -1
    for f in bm.faces:
        c_ = f.calc_center_median()
        if f[cbras] or s_ * c_.x < .10: continue
        tb = t_bras(c_, cote); pa = a_ + (b_ - a_) * tb
        if t_fin[cote] - .25 < tb < t_fin[cote] + .06 and (c_ - pa).length < .115 and s_ * c_.x > s_ * pa.x - .035: f[cbras] = k   # autour du bras, pas sur le flanc
    bras = [f for f in bm.faces if f[cbras] == k]
    geom = list({x for f in bras for x in list(f.verts) + list(f.edges)}) + bras
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p1, plane_no=ax)
    if uv_vert is None: continue
    for f in bm.faces:
        p0_ = a_ + (b_ - a_) * t_fin[cote]
        cc_ = f.calc_center_median(); pa_ = a_ + (b_ - a_) * t_bras(cc_, cote)
        if f[cbras] == k and (cc_ - p1).dot(ax) > 0 and (cc_ - p0_).dot(ax) < .005 and (s_ * cc_.x > s_ * pa_.x - .035 or (cc_ - pa_).length < .07):   # pas les faces du flanc (côté torse)
            for l in f.loops: l[uvl].uv = uv_vert
            R['liseres'] += 1
def uv_v(v): return v.link_loops[0][uvl].uv.copy()
col_v = [v for c in B if N[id(c)] == 'col' for v in c if v.is_valid]
kc = KDTree(max(1, len(col_v)))
for i, v in enumerate(col_v): kc.insert(v.co, i)
kc.balance()
def d_col(v): return kc.find(v.co)[2] if col_v else 9
# haut du col : faces au bord (1,5 cm) et faces couleur peau proches -> vert uni du liseré (le bord prenait la peau du cou)
R['col_vert'] = 0
if uv_vert is not None and col_v:
    for f in bm.faces:
        if f[cbras]: continue
        dm = max(d_col(v) for v in f.verts)
        if dm < .015 or (dm < .03 and any(peau(couleur(l[uvl].uv)) for l in f.loops)):
            for l in f.loops: l[uvl].uv = uv_vert
            R['col_vert'] += 1
# (2026-12-02, 2e demande) restes du liseré peint au-dessus du liseré uni des manches (encoche rouge / verte) et trait
# sombre peint près du col : retouche de la TEXTURE du maillot (texture propre au t-shirt, T_Tshirt_Couleur) -> les
# pixels verts (manches) / sombres (col) des faces de ces zones sont repeints (inpainting OpenCV) avec le rouge voisin
polys_m, polys_c = [], []
for f in bm.faces:
    c_ = f.calc_center_median()
    poly = [[round((l[uvl].uv[0] % 1), 5), round(1 - (l[uvl].uv[1] % 1), 5)] for l in f.loops]
    if f[cbras]:
        s_ = 'Left' if f[cbras] == 1 else 'Right'; a_, b_ = os_[s_ + 'Arm'], os_[s_ + 'ForeArm']
        d_ = (t_fin[s_] - t_bras(c_, s_)) * (b_ - a_).length
        if .025 < d_ < .08 and f.loops[0][uvl].uv != uv_vert: polys_m.append(poly)
    elif col_v and .016 < kc.find(c_)[2] < .07 and c_.z > z_col - .08:
        polys_c.append(poly)
json.dump({'manches': polys_m, 'col': polys_c}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'retouche_polys.json'), 'w'))
R['retouche_faces'] = [len(polys_m), len(polys_c)]
# poussée vers l'extérieur
bm.normal_update()
NV = {v: v.normal.copy() for v in bm.verts}
for _ in range(4):   # normales adoucies (la taille du jean replie la surface : la poussée faisait des pointes)
    NV = {v: (NV[v] + sum((NV[e.other_vert(v)] for e in v.link_edges), Vector())).normalized() for v in bm.verts}
def d_bas(v): return v.co.z - z_bas
def d_manche(v):
    s = 'Left' if v.co.x > 0 else 'Right'
    if not any(f[cbras] for f in v.link_faces): return 9
    a, b = os_[s + 'Arm'], os_[s + 'ForeArm']; return (t_fin[s] - t_bras(v.co, s)) * (b - a).length
for v in bm.verts:
    bas = max(0., 1 - d_bas(v) / .10); man = max(0., 1 - d_manche(v) / .07)
    v.co += NV[v] * (.008 + .022 * bas + .004 * man)   # manches : peu évasées (on voyait l'intérieur sombre)
    # couture : sillon de 1,5 mm à 1,6 cm des bords
    if abs(d_bas(v) - .016) < .004 or abs(d_manche(v) - .016) < .004: v.co -= NV[v] * .0015
# bande du bas et des manches lissée (Laplacien), le bord du bas reste à plat
bande = [v for v in bm.verts if d_bas(v) < .09 or d_manche(v) < .05 or d_col(v) < .04]
for _ in range(12):
    P = {v: v.co.copy() for v in bande}
    for v in bande:
        nb = [e.other_vert(v).co for e in v.link_edges]
        m = sum(nb, Vector()) / len(nb)
        q = .5 * P[v] + .5 * m
        if v.is_boundary and d_bas(v) < .01: q.z = P[v].z
        v.co = q
bm.normal_update()
# manches : doublure (copie retournée des 6 derniers cm, 2,5 mm à l'intérieur) -> l'intérieur vu d'en dessous est du
# tissu éclairé, pas l'envers sombre de la coque
doublure = 0; copie = {}
def copie_de(v):
    if v not in copie:
        nv_ = bm.verts.new(v.co - v.normal * .0025)
        for k_, w_ in v[dl].items(): nv_[dl][k_] = w_
        copie[v] = nv_
    return copie[v]
for f in [f for f in bm.faces if f[cbras] and all(d_manche(v) < .06 for v in f.verts)]:
    vs = [copie_de(v) for v in reversed(f.verts)]
    try:
        g = bm.faces.new(vs); g[cbras] = f[cbras]; doublure += 1
        uvs_ = [l[uvl].uv.copy() for l in reversed(f.loops)]
        for l, uv in zip(g.loops, uvs_): l[uvl].uv = uv
    except ValueError: pass
R['faces_doublure'] = doublure
bm.normal_update()
# ourlet
faces_ourlet = 0
for c in B:
    nom = N[id(c)]; n = len(c)
    T = []; NN = []
    for i, v in enumerate(c):
        e_dir = (c[(i + 1) % n].co - c[i - 1].co).normalized(); nv = v.normal.normalized()
        t = e_dir.cross(nv).normalized(); ctr = v.link_faces[0].calc_center_median()
        if (v.co - ctr).dot(t) < 0: t = -t
        T.append(t); NN.append(nv)
    uvs = [uv_v(v) for v in c]
    A_, B_ = [], []
    for i, v in enumerate(c):
        a = bm.verts.new(v.co + T[i] * .0025 - NN[i] * .003); b = bm.verts.new(v.co - T[i] * .016 - NN[i] * .0055)
        for k, w in v[dl].items(): a[dl][k] = w; b[dl][k] = w
        A_.append(a); B_.append(b)
    for i in range(n):
        j = (i + 1) % n
        for q in ((c[i], c[j], A_[j], A_[i]), (A_[i], A_[j], B_[j], B_[i])):
            try:
                f = bm.faces.new(q); faces_ourlet += 1
                for l in f.loops: l[uvl].uv = uvs[i if l.vert in (c[i], A_[i], B_[i]) else j]
            except ValueError: pass
R['faces_ourlet'] = faces_ourlet
for f in bm.faces: f.smooth = True
bm.normal_update(); R['faces'] = len(bm.faces); R['sommets'] = len(bm.verts)
bm.to_mesh(me); bm.free(); me.update()
if len(args) > 2: json.dump(R, open(args[2], 'w'), indent=1)
print('RAPPORT', json.dumps(R))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=False, export_skins=True, export_animations=False)
print('->', dst)
