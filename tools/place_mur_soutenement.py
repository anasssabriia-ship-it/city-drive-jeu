"""The stone retaining wall of tools/build_mur_soutenement.py (the user's
picture), run all along the line of the 60 m pieces the user placed in Godot
(tools/mur_soutenement_user.json, 2026-10-25): one continuous wall, its pieces
joined where their lines meet, the turns rounded; panels of ~10 m stepping
6.0 / 5.5 / 5.0 / 5.5 m, every other one 3 cm proud; on its street side the
walk (3.5 m, curb), the Ain Diab bollards every 4 m, a palm every ~40 m and
a lamp pole every ~30 m; on the other side the planted terrace (7 m: soil,
the picture's plants as cards, the game's palms).

    blender -b --python tools/place_mur_soutenement.py -- assets/mur_soutenement_loop.glb

The line stops against the mosque the user placed on it (stop_at in the
json: its footprint).

Writes <out>.glb (game coordinates: a landmark at the origin), <out>_inside.json
(replace: the map's buildings inside the enclosure), <out>.json
(replace, noTrees: the map's buildings and trees under the walk, the wall
and the terrace) and <out>.props.json (its palms, the game's: src/main.js
extraProps).
"""
import sys, os, json, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
TEX = os.path.abspath('assets/models9/mur_soutenement')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
HEIGHTS = [6.0, 5.5, 5.0, 5.5]
TEX_H, TOP_BAND, T, WALK, DEPTH = 6.5, 1.2, 0.6, 3.5, 7.0
ROUND = 4.0                     # m each side over which a turn is rounded


def left(t):
    return np.array([-t[1], t[0]])


# --- The line: the pieces chained, each joined to the next where their lines meet --------------
W = json.load(open('tools/mur_soutenement_user.json'))['walls']
segs = [dict(g, a=np.array(g['a']), b=np.array(g['b']), street=np.array(g['street'])) for g in W]
order = [segs.pop(0)]
while segs:
    end = order[-1]['b']
    j = min(range(len(segs)), key=lambda k: min(np.linalg.norm(segs[k]['a'] - end), np.linalg.norm(segs[k]['b'] - end)))
    g = segs.pop(j)
    if np.linalg.norm(g['b'] - end) < np.linalg.norm(g['a'] - end): g['a'], g['b'] = g['b'], g['a']
    order.append(g)
closed = np.linalg.norm(order[-1]['b'] - order[0]['a']) < 25
n = len(order)


def meet(g, h):
    """Where piece g's line meets piece h's (or the middle of their ends when nearly parallel)."""
    d1, d2 = g['b'] - g['a'], h['b'] - h['a']
    M = np.array([d1, -d2]).T
    if abs(np.linalg.det(M)) > 1e-3:
        t, u = np.linalg.solve(M, h['a'] - g['a'])
        p = g['a'] + t * d1
        if np.linalg.norm(p - g['b']) < 25 and np.linalg.norm(p - h['a']) < 25: return p
    return (g['b'] + h['a']) / 2


corners = [meet(order[i - 1], order[i]) for i in range(n)] if closed else \
    [order[0]['a']] + [meet(order[i - 1], order[i]) for i in range(1, n)] + [order[-1]['b']]
P = np.array(corners + ([corners[0]] if closed else []))
# every 0.5 m, the turns rounded (averaged over +-ROUND m, wrapping round a closed line)
L = float(sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:])))


def at(Q, s):
    for a, b in zip(Q, Q[1:]):
        l = float(np.linalg.norm(b - a))
        if s <= l: return a + (b - a) * s / l
        s -= l
    return Q[-1]


D = np.array([at(P, s) for s in np.arange(0, L, 0.5)])
k = int(ROUND / 0.5)
R = np.array([D[[(i + j) % len(D) for j in range(-k, k + 1)]].mean(0) for i in range(len(D))]) if closed else D
LINE = np.vstack([R, R[:1]]) if closed else R
INSIDE = LINE.copy()                                        # (the enclosure, before any cut)


def inside(poly, p):
    c = False
    for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
        if (z1 > p[1]) != (z2 > p[1]) and p[0] < x1 + (p[1] - z1) * (x2 - x1) / (z2 - z1): c = not c
    return c


# The wall stops against the mosque the user placed on its line (stop_at): the
# closed line opened along the mosque (where it runs within STOP_GAP m of its
# footprint, the walk between them), each end then joined straight to the
# nearest point of the mosque's wall
STOP_GAP = 5.0
STOP = json.load(open('tools/mur_soutenement_user.json')).get('stop_at')


def seg_dist(p, a, b):
    t = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1)
    return float(np.linalg.norm(p - (a + t * (b - a))))


if STOP and closed:
    poly = np.array(STOP['polygon'])
    pts = LINE[:-1]
    near = np.array([inside(STOP['polygon'], p) or min(seg_dist(p, a, b) for a, b in zip(poly, np.roll(poly, -1, axis=0))) < STOP_GAP for p in pts])
    if near.any() and not near.all():
        first_out = int(np.argmax(~near & np.roll(near, 1)))  # (the first point past the mosque)
        pts = np.roll(pts, -first_out, axis=0); near = np.roll(near, -first_out)
        pts = pts[:int(np.argmax(near))]
        # each end joined to the nearest point of the mosque's wall
        ends = []
        for p in (pts[0], pts[-1]):
            best = None
            for a, b in zip(poly, np.roll(poly, -1, axis=0)):
                t = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1)
                q = a + t * (b - a)
                if best is None or np.linalg.norm(q - p) < np.linalg.norm(best - p): best = q
            dist = float(np.linalg.norm(best - p))
            ends.append([p + (best - p) * k / dist for k in np.arange(0.5, dist, 0.5)] + [best])
        LINE = np.array(ends[0][::-1] + list(pts) + ends[1])
        closed = False
        print('LINE opened at the mosque: ends joined to it over %.1f and %.1f m' % (len(ends[0]) * 0.5, len(ends[1]) * 0.5))
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(LINE, axis=0), axis=1))])
L = float(S[-1])
TAN = np.array([LINE[min(i + 1, len(LINE) - 1) if not closed else (i + 1) % len(LINE)] - LINE[max(i - 1, 0) if not closed else i - 1] for i in range(len(LINE))])
TAN /= np.linalg.norm(TAN, axis=1)[:, None]
TAN[-1] = TAN[0] if closed else TAN[-1]
# the street side: as the user turned most pieces (left or right of the line's direction)
votes = 0
for g in order:
    i = int(np.argmin(np.linalg.norm(LINE - (g['a'] + g['b']) / 2, axis=1)))
    votes += 1 if np.dot(left(TAN[i]), g['street']) > 0 else -1
STREET = 1 if votes > 0 else -1
NOUT = np.array([left(t) * STREET for t in TAN])            # toward the street
print('LINE %d pieces, %s, %.0f m, street on its %s' % (n, 'closed' if closed else 'open', L, 'left' if STREET > 0 else 'right'))


def lerp_at(s):
    """Point, outward normal and tangent at arc length s."""
    s = s % L if closed else min(max(s, 0), L)
    i = int(np.searchsorted(S, s, side='right') - 1); i = min(i, len(S) - 2)
    f = (s - S[i]) / max(1e-9, S[i + 1] - S[i])
    p = LINE[i] * (1 - f) + LINE[i + 1] * f
    nn = NOUT[i] * (1 - f) + NOUT[i + 1] * f
    tt = TAN[i] * (1 - f) + TAN[i + 1] * f
    return p, nn / np.linalg.norm(nn), tt / np.linalg.norm(tt)


def V(p, z):
    return (float(p[0]), float(-p[1]), float(z))


def material(name, image=None, color=(0.8, 0.8, 0.8), rough=0.9, alpha=False, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(image if os.path.isabs(image) else os.path.join(TEX, image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            r = m.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0])
            m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m.use_backface_culling = False
    else:
        b.inputs['Base Color'].default_value = (*color, 1)
    return m


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


def quad(bm, uvl, pts, uvs, mi=0):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f


# --- The wall: panels along the line ---------------------------------------------------------------
n_pan = max(1, round(L / 10.0))
PL = L / n_pan
stone = [material('mur_panel_a', 'panel_a.jpg', rough=0.92), material('mur_panel_b', 'panel_b.jpg', rough=0.92)]
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
ST = 1.0                                                     # m between the strips' cuts
for j in range(n_pan):
    h = HEIGHTS[j % len(HEIGHTS)]
    off = 0.03 if j % 2 else 0.0
    mi = (j // 2) % 2
    flip = j % 3 == 2
    zb = h - TOP_BAND
    vb, vt = zb / TEX_H, (TEX_H - TOP_BAND) / TEX_H
    cuts = np.linspace(j * PL, (j + 1) * PL, max(2, int(PL / ST) + 1))
    for s0, s1 in zip(cuts, cuts[1:]):
        p0, n0, _ = lerp_at(s0); p1, n1, _ = lerp_at(s1)
        u0, u1 = (s0 - j * PL) / PL, (s1 - j * PL) / PL
        if flip: u0, u1 = 1 - u0, 1 - u1
        f0, f1 = p0 + n0 * off, p1 + n1 * off                # front
        b0, b1 = p0 - n0 * T, p1 - n1 * T                    # back (the terrace side)
        quad(bm, uvl, [V(f0, 0), V(f1, 0), V(f1, zb), V(f0, zb)], [(u0, 0), (u1, 0), (u1, vb), (u0, vb)], mi)
        quad(bm, uvl, [V(f0, zb), V(f1, zb), V(f1, h), V(f0, h)], [(u0, vt), (u1, vt), (u1, 1), (u0, 1)], mi)
        quad(bm, uvl, [V(f0, h), V(f1, h), V(b1, h), V(b0, h)], [(u0, 0.97), (u1, 0.97), (u1, 1), (u0, 1)], mi)
    # its ends: the steps up or down to the neighbours
    for s_e, other in ((j * PL, j - 1), ((j + 1) * PL, j + 1)):
        if not closed and (other < 0 or other >= n_pan): h2 = 0
        else: h2 = HEIGHTS[other % n_pan % len(HEIGHTS)] if True else 0
        if h2 >= h: continue
        p, nn, _ = lerp_at(s_e)
        f, b = p + nn * off, p - nn * T
        pts = [V(f, h2), V(b, h2), V(b, h), V(f, h)]
        if s_e == j * PL: pts = pts[::-1]
        quad(bm, uvl, pts, [(0, h2 / TEX_H), (0.06, h2 / TEX_H), (0.06, h / TEX_H), (0, h / TEX_H)], mi)
obj('mur', bm, stone)

# --- The terrace behind ---------------------------------------------------------------------------
soil = material('mur_terrace', os.path.abspath('assets/textures/road/grass.jpg'), rough=1.0)
tex = next(nd for nd in soil.node_tree.nodes if nd.type == 'TEX_IMAGE')
mix = soil.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
mix.inputs['Factor'].default_value = 0.6
soil.node_tree.links.new(tex.outputs['Color'], mix.inputs['A'])
mix.inputs['B'].default_value = (0.55, 0.45, 0.3, 1)
soil.node_tree.links.new(mix.outputs['Result'], soil.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for j in range(n_pan):
    z = HEIGHTS[j % len(HEIGHTS)] - 0.15
    cuts = np.linspace(j * PL, (j + 1) * PL, max(2, int(PL / ST) + 1))
    for s0, s1 in zip(cuts, cuts[1:]):
        p0, n0, _ = lerp_at(s0); p1, n1, _ = lerp_at(s1)
        a0, a1, c0, c1 = p0 - n0 * T, p1 - n1 * T, p0 - n0 * (T + DEPTH), p1 - n1 * (T + DEPTH)
        quad(bm, uvl, [V(a0, z), V(a1, z), V(c1, z), V(c0, z)], [(s0 / 4, 0), (s1 / 4, 0), (s1 / 4, DEPTH / 4), (s0 / 4, DEPTH / 4)])
        quad(bm, uvl, [V(c0, z), V(c1, z), V(c1, 0), V(c0, 0)], [(s0 / 4, 0), (s1 / 4, 0), (s1 / 4, 1), (s0 / 4, 1)])
    for s_e, other in ((j * PL, j - 1), ((j + 1) * PL, j + 1)):
        z2 = HEIGHTS[other % n_pan % len(HEIGHTS)] - 0.15
        if z2 >= z: continue
        p, nn, _ = lerp_at(s_e)
        a, c = p - nn * T, p - nn * (T + DEPTH)
        quad(bm, uvl, [V(a, z2), V(c, z2), V(c, z), V(a, z)], [(0, 0), (DEPTH / 4, 0), (DEPTH / 4, 0.1), (0, 0.1)])
terr = obj('mur_terrasse', bm, [soil])
bm = bmesh.new(); bm.from_mesh(terr.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(terr.data); bm.free()

# --- Plants: the picture's cut-outs as cards along the terrace, two rows ----------------------------
CARDS = {'plants_left': (10.6, 5.9), 'plants_mid': (10.1, 4.5), 'plants_right': (8.7, 9.3)}
mats = [material('mur_' + nm, nm + '.png', rough=0.85, alpha=True) for nm in CARDS]
names = list(CARDS)
seq = ['plants_left', 'plants_mid', 'plants_right', 'plants_mid', 'plants_left', 'plants_mid', 'plants_right']
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
s, c = 0.0, 0
while s < L - 2:
    nm = seq[c % len(seq)]
    w, hg = CARDS[nm]
    for row, (dy, shift, sc) in enumerate(((0.9, 0.0, 1.0), (3.4, w * 0.45, 0.85))):
        sa = s + shift
        if sa > L - 2: continue
        sb = min(sa + w * sc, L if not closed else sa + w * sc)
        j = int((sa % L) // PL)
        z0 = HEIGHTS[j % len(HEIGHTS)] - 0.25
        # (on its own straight chord: a card does not bend)
        pa, na, _ = lerp_at(sa); pb, nb, _ = lerp_at(sb)
        qa, qb = pa - na * (T + dy), pb - nb * (T + dy)
        u0, u1 = (1, 0) if (c + row) % 2 else (0, 1)
        hh = hg * sc
        quad(bm, uvl, [V(qa, z0), V(qb, z0), V(qb, z0 + hh), V(qa, z0 + hh)], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], names.index(nm))
    s += w * 0.8
    c += 1
obj('mur_plantes', bm, mats)


# --- Palms (the game's models) ----------------------------------------------------------------------
def import_palm(path, height):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]

    def chain(o):
        while o: yield o; o = o.parent
    meshes = [o for o in new if o.type == 'MESH']
    lod0 = [o for o in meshes if any(p.name.startswith('lod0') for p in chain(o))] or meshes
    for o in new:
        if o not in lod0: bpy.data.objects.remove(o)
    lo = min((o.matrix_world @ Vector(cc)).z for o in lod0 for cc in o.bound_box)
    hi = max((o.matrix_world @ Vector(cc)).z for o in lod0 for cc in o.bound_box)
    sc_ = height / (hi - lo)
    for o in lod0:
        o.data = o.data.copy()
        o.data.transform(Matrix.Scale(sc_, 4) @ Matrix.Translation((0, 0, -lo)) @ o.matrix_world)
        o.parent = None; o.matrix_world = Matrix.Identity(4)
    return lod0


def plant(protos, p, z, yaw):
    for q in protos:
        cc = q.copy(); scene.collection.objects.link(cc)
        cc.matrix_world = Matrix.Translation(V(p, z)) @ Matrix.Rotation(yaw, 4, 'Z')


# (as the game's own trees, <out>.props.json: instanced, with their levels of detail)
PALMS = []
for i, s in enumerate(np.arange(12, L - 5, 26.0)):
    p, nn, _ = lerp_at(s)
    j = int((s % L) // PL)
    q = p - nn * (T + 4.6 + (i % 3))
    PALMS.append(['palm_la_free' if i % 2 else 'palm_free', round(float(q[0]), 2), round(HEIGHTS[j % len(HEIGHTS)] - 0.15, 2), round(float(q[1]), 2), 0.0])
for s in np.arange(25, L - 5, 41.0):
    p, nn, _ = lerp_at(s)
    q = p + nn * 1.6
    PALMS.append(['palm_free', round(float(q[0]), 2), 0.15, round(float(q[1]), 2), 0.0])
json.dump(PALMS, open(os.path.splitext(out)[0] + '.props.json', 'w'))
FRONT_PALMS = list(np.arange(25, L - 5, 41.0))

# --- The walk --------------------------------------------------------------------------------------
pav = material('mur_trottoir', os.path.abspath('assets/textures/sidewalk/paving_grey.jpg'), rough=0.9)
curb = material('mur_bordure', os.path.abspath('assets/textures/sidewalk/curb_grey.jpg'), rough=0.9)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
cuts = np.arange(0, L + 0.01, ST)
for s0, s1 in zip(cuts, cuts[1:]):
    p0, n0, _ = lerp_at(s0); p1, n1, _ = lerp_at(s1)
    w0, w1, k0, k1 = p0, p1, p0 + n0 * WALK, p1 + n1 * WALK
    quad(bm, uvl, [V(k0, 0.15), V(k1, 0.15), V(w1, 0.15), V(w0, 0.15)], [(s0 / 3, 0), (s1 / 3, 0), (s1 / 3, WALK / 3.09), (s0 / 3, WALK / 3.09)])
    quad(bm, uvl, [V(k1, 0), V(k0, 0), V(k0, 0.15), V(k1, 0.15)], [(s1 / 3, 0), (s0 / 3, 0), (s0 / 3, 1), (s1 / 3, 1)], 1)
walk = obj('mur_trottoir', bm, [pav, curb])
bm = bmesh.new(); bm.from_mesh(walk.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(walk.data); bm.free()

before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.expanduser('~/mygame/props/borne_ain_diab.glb'))
borne = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
LAMPS = list(np.arange(15, L - 5, 30.0))
for s in np.arange(2, L - 1, 4.0):
    if any(abs(s - q) < 1.5 for q in FRONT_PALMS + LAMPS): continue
    p, nn, _ = lerp_at(s)
    cc = borne.copy(); scene.collection.objects.link(cc)
    cc.matrix_world = Matrix.Translation(V(p + nn * (WALK - 0.55), 0.15))
bpy.data.objects.remove(borne)

metal = material('mur_poteau', color=(0.08, 0.085, 0.09), rough=0.45, metal=0.7)
bm = bmesh.new()
for s in LAMPS:
    p, nn, _ = lerp_at(s)
    q = p + nn * (WALK - 0.5)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.13, radius2=0.08, depth=10.0, matrix=Matrix.Translation(V(q, 0.15 + 5.0)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.11, radius2=0.11, depth=0.25, matrix=Matrix.Translation(V(q, 0.15 + 10.1)))
obj('mur_lampadaires', bm, [metal])

for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('MUR written', out, '%d panels, %d faces' % (n_pan, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')))

# --- What it replaces: under the walk, the wall and the terrace, in 10 m pieces ---------------------
polys = []
for s0 in np.arange(0, L, 10.0):
    s1 = min(L, s0 + 10.0)
    pa, na, _ = lerp_at(s0); pb, nb, _ = lerp_at(s1)
    ring = [pa + na * (WALK + 0.2), pb + nb * (WALK + 0.2), pb - nb * (T + DEPTH + 0.2), pa - na * (T + DEPTH + 0.2)]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
json.dump({'_doc': "tools/place_mur_soutenement.py: the retaining wall along the user's pieces, its walk and terrace",
           'replace': polys, 'noTrees': True}, open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
# and the map's buildings inside the enclosure (its trees kept: the park's)
json.dump({'_doc': "tools/place_mur_soutenement.py: the map's buildings inside the wall's enclosure",
           'replace': [[[round(float(x), 2), round(float(z), 2)] for x, z in INSIDE[::4]]]},
          open(os.path.splitext(out)[0] + '_inside.json', 'w'), indent=1)
