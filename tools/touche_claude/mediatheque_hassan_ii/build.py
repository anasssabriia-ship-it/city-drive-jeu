"""Touche Claude — Médiathèque Hassan II.
Part du GLB V23 (patches photo conservés) et :
 1. rehausse la tour (+1,5 m sous la baie haute, +3 m au-dessus : baie à ~55 % de la hauteur comme sur la planche) ;
 2. creuse toutes les baies cintrées vitrées (vitrage + menuiseries reculés, tableaux d'arc réels en profondeur) ;
 3. ajoute une loggia/oriel en saillie autour des deux grandes baies de la tour ;
 4. couronnement de tour : corniche à deux gradins sur corbeaux, merlons à degrés, tours d'angle et fronton à degrés ;
 5. merlons à degrés sur les ailes, pavillons et ailes frontales ;
 6. piliers d'arcade en pierre ocre avec soubassement zellige et pots/épis au-dessus (ailes frontales et pavillons) ;
 7. teintes : enduit ivoire légèrement plus clair/rosé, pierre sculptée plus ocre et plus sombre (contraste).
blender -b -t 4 --python build.py -- <sortie.glb>
"""
import sys, math
from pathlib import Path
from collections import defaultdict
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/all_new_models_v23/mediatheque_hassan_ii/mediatheque_hassan_ii_3d_v2.glb'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(args[0]) if args else ROOT / 'assets/models_touche_claude/mediatheque_hassan_ii/mediatheque_hassan_ii_claude.glb'

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
bpy.context.view_layer.update()
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o, do_unlink=True); continue
    w = o.matrix_world.copy(); o.parent = None; o.data.transform(w); o.matrix_world = Matrix.Identity(4)
OBJ = {o.name: o for o in bpy.context.scene.objects}
MAT = {m.name: m for m in bpy.data.materials}

def get_co(ob):
    a = np.empty(len(ob.data.vertices) * 3, dtype=np.float64); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def set_co(ob, c):
    ob.data.vertices.foreach_set('co', c.reshape(-1).astype(np.float32)); ob.data.update()

# ---------------------------------------------------------------- 1. tour
TOWER = (-1.6, 21.6, -1.6, 19.0)
DZ1, Z1, DZ2, Z2 = 1.5, 14.4, 3.0, 25.5        # coupes : sous la baie haute / au-dessus de son couronnement
def tower_dz(z):
    return DZ1 * (z > Z1) + DZ2 * (z > Z2)
for ob in OBJ.values():
    c = get_co(ob)
    x, y, z = c[:, 0], c[:, 1], c[:, 2]
    inside = (x > TOWER[0]) & (x < TOWER[1]) & (y > TOWER[2]) & (y < TOWER[3])
    back = (x > TOWER[0]) & (x < TOWER[1]) & (y >= TOWER[3]) & (y < 19.62) & (z > 20)
    m = inside | back
    if m.any():
        c[m, 2] += tower_dz(z[m]); set_co(ob, c)
TH = 26.0 + DZ1 + DZ2                           # 30,5 m

# ---------------------------------------------------------------- outils de construction
NEW = defaultdict(list)          # groupe -> liste de (verts, faces, uvs, mat)
def add_mesh(group, verts, faces, mat, uvs=None):
    NEW[group].append((verts, faces, uvs, mat))
def box(group, x0, x1, y0, y1, z0, z1, mat, fit=False):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    add_mesh(group, v, f, mat, 'fit' if fit else None)
def prism(group, profile, axis, fixed, depth, mat):
    """Profil (u,z) extrudé de fixed-depth/2 à fixed+depth/2 ; axis='X' : u le long de x."""
    n = len(profile); v = []
    for d in (fixed - depth / 2, fixed + depth / 2):
        for u, z in profile:
            v.append((u, d, z) if axis == 'X' else (d, u, z))
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    add_mesh(group, v, f, mat)
def lathe(group, cx, cy, prof, mat, sides=8):
    v = []; f = []
    for r, z in prof:
        for i in range(sides):
            a = math.tau * i / sides; v.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(sides):
            a, b = j * sides + i, j * sides + (i + 1) % sides
            f.append((a, b, b + sides, a + sides))
    f.append(tuple(range((len(prof) - 1) * sides, len(prof) * sides)))
    add_mesh(group, v, f, mat)

enduit, pierre, frise = MAT['Enduit ivoire'], MAT['Pierre ocre sculptee'], MAT['Frise zellige']
ombre = bpy.data.materials.new('Tableau arc pierre ombree'); ombre.use_nodes = True
_b = ombre.node_tree.nodes['Principled BSDF']; _b.inputs['Base Color'].default_value = (.25, .165, .095, 1); _b.inputs['Roughness'].default_value = .9

# ---------------------------------------------------------------- 2. baies profondes
EXTRA = 0.95
gl, mn, mo = OBJ['Vitrages_arques'], OBJ['Menuiseries'], OBJ['Moulures_arcs']
G, MN, MO = get_co(gl), get_co(mn), get_co(mo)
# les sommets glTF sont dupliqués aux coutures : on soude par position (clés)
_, kid = np.unique(np.round(G, 4), axis=0, return_inverse=True); kid = kid.reshape(-1)
NK = kid.max() + 1; KC = np.zeros((NK, 3)); KC[kid] = G
me = gl.data
ev = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', ev); EK = kid[ev.reshape(-1, 2)]
EK = EK[EK[:, 0] != EK[:, 1]]
parent = np.arange(NK)
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i
for a_, b_ in EK:
    ra, rb = find(a_), find(b_)
    if ra != rb: parent[ra] = rb
roots = np.array([find(i) for i in range(NK)])
FK = [tuple(set(kid[list(pl.vertices)])) for pl in me.polygons]
edge_faces = defaultdict(list)
for fk in FK:
    for i in fk:
        for j in fk:
            if i < j: edge_faces[(i, j)].append(fk)
moved_mn = np.zeros(len(MN), bool); deep = 0
for r in np.unique(roots):
    keys = np.nonzero(roots == r)[0]; c = KC[keys]; lo, hi = c.min(0), c.max(0); ext = hi - lo
    a = 0 if ext[0] < ext[1] else 1; u = 1 - a
    if ext[a] > .1 or ext[2] < 1 or ext[u] < .5: print('SKIP shape', lo, hi); continue
    p = c[:, a].mean()
    sel = (MO[:, u] > lo[u] - .3) & (MO[:, u] < hi[u] + .3) & (MO[:, 2] > lo[2]) & (MO[:, 2] < hi[2]) & (np.abs(MO[:, a] - p) < .7)
    if sel.sum() < 4: print('SKIP island', lo, hi); continue
    out = 1.0 if (MO[sel, a] - p).mean() > 0 else -1.0
    front_val = c[:, a].max() if out > 0 else c[:, a].min()
    capf = set(int(k) for k in keys if abs(KC[k, a] - front_val) < .004)
    nb = defaultdict(set)
    for i, j in {tuple(sorted(e)) for e in EK.tolist()}:
        if i in capf and j in capf and any(any(q not in capf for q in fk) for fk in edge_faces.get((i, j), [])):
            nb[i].add(j); nb[j].add(i)
    if not nb or any(len(v) != 2 for v in nb.values()): print('BAD loop', lo, hi, len(nb)); continue
    start = next(iter(nb)); loop = [start]; prev = None
    while True:
        nx = [k for k in nb[loop[-1]] if k != prev][0]
        if nx == start: break
        prev = loop[-1]; loop.append(nx)
    if len(loop) != len(nb): print('MULTI loop', lo, hi); continue
    # recul du vitrage et des menuiseries de cette baie
    vids = np.isin(kid, keys); G[vids, a] -= out * EXTRA
    ms = (MN[:, u] > lo[u] - .06) & (MN[:, u] < hi[u] + .06) & (MN[:, 2] > lo[2] - .06) & (MN[:, 2] < hi[2] + .06) & (np.abs(MN[:, a] - (p + out * .05)) < .15) & ~moved_mn
    MN[ms, a] -= out * EXTRA; moved_mn |= ms
    # tableau d'arc : du dos du mur (~0,49 m) jusqu'au nouveau vitrage
    f0 = front_val - out * .19; f1 = front_val - out * EXTRA
    pts = [(KC[i, u], KC[i, 2]) for i in loop]
    cu = sum(q[0] for q in pts) / len(pts); cz = sum(q[1] for q in pts) / len(pts)
    n = len(pts); v = []
    for d in (f0, f1):
        for uu, zz in pts: v.append((uu, d, zz) if a == 1 else (d, uu, zz))
    faces = []
    for k in range(n):
        k2 = (k + 1) % n; fc = [k, k2, n + k2, n + k]
        P = [Vector(v[q]) for q in fc]; nrm = (P[1] - P[0]).cross(P[3] - P[0])
        mid = (P[0] + P[1]) / 2; to_c = Vector((cu - mid[u], 0, cz - mid.z)) if a == 1 else Vector((0, cu - mid[u], cz - mid.z))
        if nrm.dot(to_c) < 0: fc.reverse()
        faces.append(tuple(fc))
    add_mesh("Tableaux_arcs", v, faces, ombre); deep += 1
set_co(gl, G); set_co(mn, MN)
print('BAIES CREUSEES', deep, 'menuiseries', int(moved_mn.sum()))

# ---------------------------------------------------------------- 3. oriels de la tour
d = DZ1
for side in ('X', 'Y'):
    a0, a1 = (6.15, 13.85) if side == 'X' else (5.65, 13.35)
    def B(u0, u1, o0, o1, z0, z1, mat, g='Oriels_tour'):
        if side == 'X': box(g, u0, u1, o0, o1, z0, z1, mat)
        else: box(g, o0, o1, u0, u1, z0, z1, mat)
    for u0, u1 in ((a0, a0 + .35), (a1 - .35, a1)):
        B(u0, u1, -1.0, 0, 14.95 + d, 25.45 + d, pierre)               # joues saillantes
    B(a0 - .15, a1 + .15, -1.15, 0, 14.55 + d, 14.95 + d, pierre)       # tablette
    B(a0 + .6, a1 - .6, -0.95, -.05, 14.15 + d, 14.55 + d, pierre)      # culot
    B(a0 - .25, a1 + .25, -1.25, 0, 25.45 + d, 25.95 + d, pierre)       # auvent
    B(a0 + .9, a1 - .9, -1.0, -.1, 25.95 + d, 26.45 + d, pierre)        # crête à degrés
    m = (a0 + a1) / 2
    B(m - 1.2, m + 1.2, -.85, -.15, 26.45 + d, 26.95 + d, pierre)

# ---------------------------------------------------------------- 4. couronnement de la tour
TX0, TX1, TY0, TY1 = 0, 20, 0, 19
def ring(z0, z1, pr, mat, g='Couronnement_claude'):
    box(g, TX0 - pr, TX1 + pr, TY0 - pr, TY0, z0, z1, mat); box(g, TX0 - pr, TX1 + pr, TY1, TY1 + pr, z0, z1, mat)
    box(g, TX0 - pr, TX0, TY0, TY1, z0, z1, mat); box(g, TX1, TX1 + pr, TY0, TY1, z0, z1, mat)
ring(TH - .75, TH - .25, .45, pierre)
ring(TH - 1.15, TH - .75, .25, pierre)
ring(TH - 2.6, TH - 2.35, .12, pierre)      # filet bas de l'attique
for u in np.arange(.5, 20, .8):
    box('Couronnement_claude', u - .13, u + .13, -.22, 0, TH - 1.55, TH - 1.15, pierre)
    box('Couronnement_claude', u - .13, u + .13, TY1, TY1 + .22, TH - 1.55, TH - 1.15, pierre)
for u in np.arange(.5, 19, .8):
    box('Couronnement_claude', -.22, 0, u - .13, u + .13, TH - 1.55, TH - 1.15, pierre)
    box('Couronnement_claude', TX1, TX1 + .22, u - .13, u + .13, TH - 1.55, TH - 1.15, pierre)
PAR = TH + .605                                       # dessus de l'acrotère existant
def merlon(axis, u, fixed, base, w=.7, h=1.0, depth=.32, mat=enduit, g='Merlons'):
    s = [(-.5, 0), (.5, 0), (.5, .45), (.3, .45), (.3, .75), (.12, .75), (.12, 1), (-.12, 1), (-.12, .75), (-.3, .75), (-.3, .45), (-.5, .45)]
    prism(g, [(u + x * w, base + z * h) for x, z in s], axis, fixed, depth, mat)
# tours d'angle et frontons à degrés
for cx, cy in ((0, 0), (20, 0), (0, 19), (20, 19)):
    x0, x1 = (cx - .1, cx + 1.7) if cx == 0 else (cx - 1.7, cx + .1)
    y0, y1 = (cy - .1, cy + 1.7) if cy == 0 else (cy - 1.7, cy + .1)
    box('Couronnement_claude', x0, x1, y0, y1, TH, TH + 1.9, enduit)
    box('Couronnement_claude', x0 - .12, x1 + .12, y0 - .12, y1 + .12, TH + 1.9, TH + 2.1, pierre)
    box('Couronnement_claude', x0 + .4, x1 - .4, y0 + .4, y1 - .4, TH + 2.1, TH + 2.55, enduit)
for axis, fixed, mid in (('X', .15, 10.0), ('Y', .15, 9.5)):
    for k, (hw, z1) in enumerate(((3.4, PAR + .55), (2.3, PAR + 1.1), (1.2, PAR + 1.65))):
        z0 = TH if k == 0 else PAR + .55 * k
        if axis == 'X': box('Couronnement_claude', mid - hw, mid + hw, -.05, .35, z0, z1, enduit)
        else: box('Couronnement_claude', -.05, .35, mid - hw, mid + hw, z0, z1, enduit)
    if axis == 'X': box('Couronnement_claude', mid - 1.35, mid + 1.35, -.17, .47, PAR + 1.65, PAR + 1.83, pierre)
    else: box('Couronnement_claude', -.17, .47, mid - 1.35, mid + 1.35, PAR + 1.65, PAR + 1.83, pierre)
for axis, fixed, length, mid in (('X', .15, 20, 10.0), ('X', 18.85, 20, None), ('Y', .15, 19, 9.5), ('Y', 19.85, 19, None)):
    for u in np.arange(2.5, length - 2.2, 1.25):
        if mid is not None and abs(u - mid) < 3.9: continue
        merlon(axis, u, fixed, PAR)

# ---------------------------------------------------------------- 5. merlons des autres corps
BLOCKS = [(0, 8, 19, 94, 15.6), (20, 40, 4, 14, 9.3), (78, 110, 5, 16, 9.3), (0, 40, 94, 108, 13.0), (78, 110, 94, 108, 12.6)]
for x0, x1, y0, y1, h in BLOCKS:
    top = h + .605
    for yy in (y0 + .15, y1 - .15):
        for u in np.arange(x0 + 1.0, x1 - .7, 1.5): merlon('X', u, yy, top, .55, .75, .3)
    for xx in (x0 + .15, x1 - .15):
        for u in np.arange(y0 + 1.0, y1 - .7, 1.5): merlon('Y', u, xx, top, .55, .75, .3)

# ---------------------------------------------------------------- 6. piliers d'arcade ocre + zellige + épis
HALLS = [(4, [23.3, 28, 32.7, 37.0], 9.3), (5, [82, 87.6, 93.2, 98.8, 104.4], 9.3),
         (94, [5, 11, 17, 23, 29, 35], 13.0), (94, [82, 88, 94, 100, 106], 12.6)]
for y, cs, h in HALLS:
    for c0, c1 in zip(cs, cs[1:]):
        m = (c0 + c1) / 2; hw = min(.5, (c1 - c0) / 2 - 1.85)
        box('Piliers_arcade', m - hw, m + hw, y - .2, y + .01, .35, h - .45, pierre)
        box('Piliers_arcade', m - hw - .05, m + hw + .05, y - .26, y + .01, .35, 1.55, frise, fit=True)
        box('Piliers_arcade', m - hw - .1, m + hw + .1, y - .3, y + .01, h - .45, h - .25, pierre)
        # épi : socle + pot tourné sur l'acrotère
        z = h + .605
        box('Epis_toiture', m - .28, m + .28, y + .15 - .28, y + .15 + .28, z, z + .35, pierre)
        lathe('Epis_toiture', m, y + .15, [(.12, z + .35), (.26, z + .55), (.3, z + .75), (.2, z + .95), (.08, z + 1.05), (.14, z + 1.12), (.04, z + 1.35)], pierre)
for x in (28, 92):                              # épis sur les pilastres des galeries
    for yy in (20, 35, 50, 65, 80, 94):
        z = 10.11
        lathe('Epis_toiture', x, yy, [(.2, z), (.32, z + .25), (.34, z + .45), (.22, z + .7), (.08, z + .8), (.15, z + .88), (.04, z + 1.15)], pierre)

# ---------------------------------------------------------------- matérialisation des nouveaux groupes
def uv_for(verts, faces, mode):
    out = []
    for fc in faces:
        P = [Vector(verts[i]) for i in fc]; n = (P[1] - P[0]).cross(P[2] - P[0])
        if n.length < 1e-9: n = Vector((0, 0, 1))
        n.normalize(); ax = max(range(3), key=lambda k: abs(n[k]))
        uu = [(q.x, q.y) if ax == 2 else ((q.x, q.z) if ax == 1 else (q.y, q.z)) for q in P]
        if mode == 'fit':
            mi = [min(t[k] for t in uu) for k in (0, 1)]; ma = [max(t[k] for t in uu) for k in (0, 1)]
            uu = [((t[0] - mi[0]) / max(ma[0] - mi[0], 1e-6), (t[1] - mi[1]) / max(ma[1] - mi[1], 1e-6)) for t in uu]
        else:
            uu = [(t[0] / 3, t[1] / 3) for t in uu]
        out.append(uu)
    return out
for group, items in NEW.items():
    verts, faces, uvs, mats, fm = [], [], [], [], []
    for v, f, mode, m in items:
        k = len(verts); verts += v; faces += [tuple(i + k for i in fc) for fc in f]
        uvs += uv_for(v, f, mode)
        if m not in mats: mats.append(m)
        fm += [mats.index(m)] * len(f)
    me = bpy.data.meshes.new(group); me.from_pydata(verts, [], faces); me.update()
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', fm)
    lay = me.uv_layers.new(name='UVMap')
    for poly, uu in zip(me.polygons, uvs):
        for li, t in zip(poly.loop_indices, uu): lay.data[li].uv = t
    ob = bpy.data.objects.new(group, me); bpy.context.collection.objects.link(ob)

# ---------------------------------------------------------------- 7. teintes
def tint(img_name, fac):
    for img in bpy.data.images:
        if img.name.startswith(img_name):
            px = np.empty(len(img.pixels), np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
            px[:, :3] = np.clip(px[:, :3] * np.array(fac, np.float32), 0, 1)
            img.pixels.foreach_set(px.reshape(-1)); img.update(); img.pack(); print('TINT', img.name)
tint('enduit', (1.0, .975, .985))            # ivoire légèrement rosé, moins jaune
tint('pierre_sculptee', (.97, .87, .80))      # ocre plus soutenu, plus sombre

# ---------------------------------------------------------------- export
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='AUTO')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
tri = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
allc = np.vstack([get_co(o) for o in meshes])
print('EXPORT', OUT, 'triangles', tri, 'bounds', allc.min(0).round(2).tolist(), allc.max(0).round(2).tolist(), 'octets', OUT.stat().st_size, flush=True)
