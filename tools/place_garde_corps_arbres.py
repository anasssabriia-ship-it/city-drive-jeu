"""The tree-lined railing of tools/build_garde_corps_arbres.py (the user's
picture) run along the 60 m pieces the user placed in Godot
(tools/garde_corps_arbres_user.json, 2026-10-25), on the map's own sidewalk
(the user: nothing past it): pieces overlapping merged, the rest joined, the
turns rounded; the railing stands on the sidewalk's back edge, read off the
game tiles across the user's line; the bollards along its curb; behind it
the earth strip, the trees and the beige garden wall; no walk of its own.

    blender -b --python tools/place_garde_corps_arbres.py -- assets/garde_corps_arbres_rue.glb

Writes <out>.glb (game coordinates: a landmark at the origin) and <out>.json
(replace, noTrees: the map's buildings and trees behind the railing).
"""
import sys, os, json, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.abspath('tools'))
import glb_reader

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
WALL_H, BACK_WALL, ROUND, K = 0.45, 3.5, 6.0, 4


def left(t):
    return np.array([-t[1], t[0]])


# --- The user's line: overlapping pieces merged, chained, joined where their lines meet -----------
P = json.load(open('tools/garde_corps_arbres_user.json'))['pieces']
# ...continued east to Anfa Place's pit corner (the user's green arrows, 2026-10-31)
P.append({'name': 'prolongement_anfa', 'a': [-3105.31, 886.48], 'b': [-3031.5, 817.5], 'street': [0.694, 0.72]})
street = np.mean([g['street'] for g in P], axis=0); street /= np.linalg.norm(street)
segs = []
for g in P:
    a, b = np.array(g['a']), np.array(g['b'])
    d = (b - a) / np.linalg.norm(b - a)
    if np.dot(left(d), street) < 0: a, b = b, a           # (all one way: the street on their left)
    segs.append([a, b])
merged = []
for a, b in sorted(segs, key=lambda sg: -np.dot(sg[0], left(street))):
    for m in merged:
        da = (m[1] - m[0]) / np.linalg.norm(m[1] - m[0])
        if np.dot(da, (b - a) / np.linalg.norm(b - a)) > 0.99 and abs(np.dot(a - m[0], left(da))) < 2.0 \
                and np.dot(a - m[1], da) < 1.0 and np.dot(b - m[0], da) > -1.0:
            ends = sorted([m[0], m[1], a, b], key=lambda p: np.dot(p, da))
            m[0], m[1] = ends[0], ends[-1]; break
    else: merged.append([a, b])
# chained by nearest ends
chain = [merged.pop(0)]
while merged:
    j = min(range(len(merged)), key=lambda k: min(np.linalg.norm(merged[k][0] - chain[-1][1]), np.linalg.norm(merged[k][1] - chain[0][0])))
    m = merged.pop(j)
    if np.linalg.norm(m[0] - chain[-1][1]) <= np.linalg.norm(m[1] - chain[0][0]): chain.append(m)
    else: chain.insert(0, m)
pts = [chain[0][0]]
for (a1, b1), (a2, b2) in zip(chain, chain[1:]):
    d1, d2 = b1 - a1, b2 - a2
    M = np.array([d1, -d2]).T
    p = (b1 + a2) / 2
    if abs(np.linalg.det(M)) > 1e-3:
        t, _ = np.linalg.solve(M, a2 - a1)
        q = a1 + t * d1
        if np.linalg.norm(q - b1) < 25 and np.linalg.norm(q - a2) < 25: p = q
    pts.append(p)
pts.append(chain[-1][1])
U = np.array(pts)
print('USER LINE: %d pieces -> %d, %d points' % (len(P), len(chain), len(U)))

# --- The map's sidewalk across it --------------------------------------------------------------------
lo_, hi_ = U.min(0) - 25, U.max(0) + 25
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
walk = np.zeros((H_, W_), bool); road = np.zeros((H_, W_), bool)
# (tiles are named by x and z thousands: x -4000..-3000 is tile_-4_*, z 0..1000 is tile_*_-1)
names = {f'tile_{int(math.floor(x / 1000))}_{-int(math.floor(z / 1000)) - 1}' for x in (X0, X1) for z in (Z0, Z1)}
for t in names:
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        target = walk if name == 'sidewalks' else road if 'roads' in name else None
        if target is None: continue
        for _, pos, idx in parts:
            for tri in pos[idx][:, :, [0, 2]]:
                if tri[:, 0].max() < X0 or tri[:, 0].min() > X1 or tri[:, 1].max() < Z0 or tri[:, 1].min() > Z1: continue
                lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
                a, b, c = tri
                d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
                d1, d2, d3 = d(px, a, b), d(px, b, c), d(px, c, a)
                ins = ~(((d1 < 0) | (d2 < 0) | (d3 < 0)) & ((d1 > 0) | (d2 > 0) | (d3 > 0)))
                target[ys[ins], xs[ins]] = True
walk &= ~road


def at_px(p):
    j, i = int((p[0] - X0) * K), int((p[1] - Z0) * K)
    if 0 <= i < H_ and 0 <= j < W_: return walk[i, j], road[i, j]
    return False, False


def at(Q, s):
    for a, b in zip(Q, Q[1:]):
        l = float(np.linalg.norm(b - a))
        if s <= l: return a + (b - a) * s / l
        s -= l
    return Q[-1]


LU = float(sum(np.linalg.norm(b - a) for a, b in zip(U, U[1:])))
back, curb = [], []
for s in np.arange(0, LU + 0.01, 1.0):
    p = at(U, s)
    t = at(U, min(LU, s + 0.5)) - at(U, max(0, s - 0.5)); t /= np.linalg.norm(t)
    n = left(t)                                            # (toward the street)
    # from 8 m behind the user's line toward the street: the first sidewalk run
    k0 = None
    for k in np.arange(-8.0, 14.0, 0.1):
        w, r = at_px(p + n * k)
        if k0 is None and w: k0 = k
        if k0 is not None and (r or not w):
            back.append(p + n * k0); curb.append(p + n * k); break
    else:
        back.append(None); curb.append(None)
ok = [i for i, b in enumerate(back) if b is not None]
print('sidewalk found on %d of %d samples' % (len(ok), len(back)))
# the gaps (crossings, a missing piece of walk) bridged from their neighbours
def fill(L_):
    A = np.array([L_[i] if L_[i] is not None else (np.nan, np.nan) for i in range(len(L_))], float)
    idx = np.arange(len(A))
    for c in range(2): A[:, c] = np.interp(idx, idx[~np.isnan(A[:, c])], A[~np.isnan(A[:, c]), c])
    return A


def smooth(A, k):
    return np.array([A[i - min(k, i, len(A) - 1 - i):i + min(k, i, len(A) - 1 - i) + 1].mean(0) for i in range(len(A))])


BACK = smooth(fill(back), int(ROUND))
CURB = smooth(fill(curb), int(ROUND))
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(BACK, axis=0), axis=1))])
L = float(S[-1])
widths = np.linalg.norm(CURB - BACK, axis=1)
print('RAIL %.0f m on the sidewalk, %.1f..%.1f m wide' % (L, widths.min(), widths.max()))


def frame(Q, Sq, s):
    s = min(max(s, 0), Sq[-1])
    i = min(int(np.searchsorted(Sq, s, side='right') - 1), len(Sq) - 2)
    f = (s - Sq[i]) / max(1e-9, Sq[i + 1] - Sq[i])
    p = Q[i] * (1 - f) + Q[i + 1] * f
    t = Q[min(i + 1, len(Q) - 1)] - Q[i]; t /= np.linalg.norm(t)
    return p, left(t)                                       # (point, toward the street)


SC = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(CURB, axis=0), axis=1))])


def V(p, z):
    return Vector((float(p[0]), float(-p[1]), float(z)))


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, color=None, image=None, rough=0.9, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(image))
        if color:
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*srgb(color), 1)
            m.node_tree.links.new(t.outputs['Color'], mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        else: m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    elif color: b.inputs['Base Color'].default_value = (*srgb(color), 1)
    return m


def obj(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


def ribbon(name, mats, d0, d1, z0, z1, uscale=2.0):
    """A box along the railing line, from d0 to d1 m behind it (- toward the street), z0..z1."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    cuts = np.arange(0, L + 1e-6, 1.0)
    if cuts[-1] < L: cuts = np.append(cuts, L)
    rows = []
    for s in cuts:
        p, n = frame(BACK, S, s)
        a, b = p - n * d0, p - n * d1
        rows.append([bm.verts.new(V(a, z0)), bm.verts.new(V(a, z1)), bm.verts.new(V(b, z1)), bm.verts.new(V(b, z0))])
    for (r0, r1), s0, s1 in zip(zip(rows, rows[1:]), cuts, cuts[1:]):
        for k in range(4):
            f = bm.faces.new((r0[k], r1[k], r1[(k + 1) % 4], r0[(k + 1) % 4]))
            for l, uv in zip(f.loops, [(s0, k), (s1, k), (s1, k + 1), (s0, k + 1)]): l[uvl].uv = (uv[0] / uscale, uv[1] * 0.25)
    for r, rev in ((rows[0], True), (rows[-1], False)):
        f = bm.faces.new(r[::-1] if rev else r)
    return obj(name, bm, mats)


# --- The railing: the corniche's segment bent along the back edge -----------------------------------
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('assets/models6/garde_corps.glb'))
rail = [o for o in bpy.data.objects if o not in before]
seg = next(o for o in rail if o.name == 'segment')
for o in [o for o in rail if o.parent is None and o.name != 'segment']:
    for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch)
post = next(c for c in seg.children_recursive if c.type == 'MESH' and 'post' in c.name)
white = post.data.materials[0]
n_seg = max(1, round(L / 10.0))
seg.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
for i in range(n_seg):
    s_lo, s_hi = i * L / n_seg, (i + 1) * L / n_seg
    for ch in [c for c in seg.children_recursive if c.type == 'MESH']:
        me = ch.data.copy(); mw = ch.matrix_world.copy()
        for v in me.vertices:
            q = mw @ v.co
            p, n = frame(BACK, S, s_lo + q.x / 10.0 * (s_hi - s_lo))
            g = p - n * (q.y + 0.11)                          # (its walk face, y -0.11, on the edge; +y away from the street)
            v.co = V(g, q.z + WALL_H)
        o = bpy.data.objects.new(f'gca_{i}_{ch.name}', me); scene.collection.objects.link(o)
for o in list(seg.children_recursive) + [seg]: bpy.data.objects.remove(o)
stone = material('gca_pied', '#8a7a64', 'assets/textures/sidewalk/curb_grey.jpg', rough=0.95)
ribbon('gca_muret', [white], 0.0, 0.66, 0.15, WALL_H)
ribbon('gca_muret_pied', [stone], -0.02, 0.68, 0.0, 0.25)
# the pointed end blocks at both ends
bm = bmesh.new()
for s in (0.0, L):
    p, n = frame(BACK, S, s)
    t = np.array([n[1], -n[0]])
    c = p - n * 0.33
    for z0, z1, w in ((0.0, 1.75, 0.4),):
        corners = [c + t * w + n * 0.42, c - t * w + n * 0.42, c - t * w - n * 0.42, c + t * w - n * 0.42]
        lo = [bm.verts.new(V(q, z0)) for q in corners]; hi = [bm.verts.new(V(q, z1)) for q in corners]
        bm.faces.new(lo[::-1])
        for k in range(4): bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
        apex = bm.verts.new(V(c, 2.15))
        for k in range(4): bm.faces.new((hi[k], hi[(k + 1) % 4], apex))
obj('gca_bornes_fin', bm, [white])

# --- Behind: earth strip, garden wall with pilasters, trees -------------------------------------------
earth = material('gca_terre', '#9c8a6c', 'assets/textures/soil/soil.jpg', rough=1.0)
beige = material('gca_mur', '#e6dcc4', 'assets/textures/v2/plaster.jpg', rough=0.9)
ribbon('gca_terre', [earth], 0.66, BACK_WALL, 0.0, 0.05, 4.0)
ribbon('gca_mur_jardin', [beige], BACK_WALL, BACK_WALL + 0.3, 0.0, 3.2, 3.0)
bm = bmesh.new()
for s in np.arange(6.0, L - 1, 12.0):
    p, n = frame(BACK, S, s); t = np.array([n[1], -n[0]])
    c = p - n * (BACK_WALL - 0.05)
    corners = [c + t * 0.35 + n * 0.2, c - t * 0.35 + n * 0.2, c - t * 0.35 - n * 0.35, c + t * 0.35 - n * 0.35]
    lo = [bm.verts.new(V(q, 0)) for q in corners]; hi = [bm.verts.new(V(q, 3.35)) for q in corners]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for k in range(4): bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
obj('gca_pilastres', bm, [beige])


def import_tree(path, height, level):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]

    def ch_(o):
        while o: yield o; o = o.parent
    meshes = [o for o in new if o.type == 'MESH']
    keep = [o for o in meshes if any(p.name.startswith(level) for p in ch_(o))] or meshes
    for o in new:
        if o not in keep: bpy.data.objects.remove(o)
    lo = min((o.matrix_world @ Vector(c)).z for o in keep for c in o.bound_box)
    hi = max((o.matrix_world @ Vector(c)).z for o in keep for c in o.bound_box)
    sc = height / (hi - lo)
    for o in keep:
        o.data = o.data.copy()
        o.data.transform(Matrix.Scale(sc, 4) @ Matrix.Translation((0, 0, -lo)) @ o.matrix_world)
        o.parent = None; o.matrix_world = Matrix.Identity(4)
    return keep


# the trees: the villas' ficus, dense leaves (the user, 2026-10-31), as the game's instanced trees
# (<out>.props.json: drawn together, lighter far away) rather than in the model
tree_props = []
for i, s in enumerate(np.arange(4.0, L - 2, 8.5)):
    p, n = frame(BACK, S, s); g = p - n * 1.9
    tree_props.append(['ficus_villa_free' if i % 3 else 'ficus_villa_small_free', round(float(g[0]), 2), 0.05, round(float(g[1]), 2), round(i * 1.3 % 6.2832, 3)])
json.dump(tree_props, open(os.path.splitext(out)[0] + '.props.json', 'w'))
print('trees', len(tree_props))

# --- Bollards along the map's curb, 0.55 m in from it, every 3 m ---------------------------------------
steel = material('gca_potelet', '#5d6166', rough=0.4, metal=0.8)
blue = material('gca_bande_bleue', '#1f6fc0', rough=0.4)
refl = material('gca_bande_blanche', '#e6e6e6', rough=0.3)
bm = bmesh.new(); bands = []
for k, s in enumerate(np.arange(1.5, SC[-1], 3.0)):
    p, n = frame(CURB, SC, s); g = p - n * 0.55
    c = Matrix.Translation(V(g, 0.15))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.075, radius2=0.075, depth=0.95, matrix=c @ Matrix.Translation((0, 0, 0.475)))
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=4, radius=0.075, matrix=c @ Matrix.Translation((0, 0, 0.95)))
    bands.append((g, 0 if k % 3 else 1))
obj('gca_potelets', bm, [steel])
bm = bmesh.new()
for g, mi in bands:
    r = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.078, radius2=0.078, depth=0.07, matrix=Matrix.Translation(V(g, 0.93)))
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = mi
obj('gca_bandes', bm, [blue, refl])

for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('GCA written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')

# --- What it replaces: behind the railing to the garden wall ---------------------------------------------
polys = []
for s0 in np.arange(0, L, 10.0):
    s1 = min(L, s0 + 10.0)
    (pa, na), (pb, nb) = frame(BACK, S, s0), frame(BACK, S, s1)
    ring = [pa - na * 0.1, pb - nb * 0.1, pb - nb * (BACK_WALL + 0.5), pa - na * (BACK_WALL + 0.5)]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
json.dump({'_doc': "tools/place_garde_corps_arbres.py: the tree-lined railing on the map's sidewalk, along the user's pieces",
           'replace': polys, 'noTrees': True}, open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
