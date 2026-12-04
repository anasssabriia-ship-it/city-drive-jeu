"""The rocky bank of tools/build_talus.py (the user's picture) run along the
60 m pieces the user placed in Godot (tools/talus_user.json, 2026-10-25),
as one bank: pieces placed twice dropped, pieces in line merged, the rest
joined where their lines meet, the turns rounded (the user: no sharp
angle); the bank's top a plateau over all the ground it encloses (its open
end closed by an earth face); its hedge, walk, bollards and palms along it.

    blender -b --python tools/place_talus.py -- assets/talus_mound.glb

Writes <out>.glb (game coordinates: a landmark at the origin), <out>.json
(replace, noTrees: the map's buildings and trees under it all) and
<out>.props.json (its palms, the game's: src/main.js extraProps).
"""
import sys, os, json, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
TEX = os.path.abspath('assets/models9/talus')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
WALK, HEDGE_H, HEDGE_D = 3.5, 1.3, 1.2
FOOT, LEAN, FACE_U = HEDGE_D - 0.2, 1.8, 24.0              # (as tools/build_talus.py)
CREST_IN = FOOT + LEAN
ROUND = 7.0                                                  # m each side over which a turn is rounded


def left(t):
    return np.array([-t[1], t[0]])


def crest_h(s):
    return 4.7 + 0.3 * math.sin(s * 0.21 + 0.7) + 0.2 * math.sin(s * 0.53 + 2.1)


# --- The pieces: twice placed dropped, chained by their street side -------------------------------
P = json.load(open('tools/talus_user.json'))['pieces']
pieces = []
for g in P:
    if any(np.linalg.norm(np.array(g['c']) - np.array(h['c'])) < 0.5 for h in pieces): continue
    pieces.append(dict(g, a=np.array(g['a'], float), b=np.array(g['b'], float), street=np.array(g['street'], float)))
groups = []
for g in pieces:
    for G in groups:
        if np.dot(G[0]['street'], g['street']) > 0.8: G.append(g); break
    else: groups.append([g])


def chain_line(G):
    """A group's pieces along their mean direction (street on its left): in-line ones merged."""
    d = sum((g['b'] - g['a']) / np.linalg.norm(g['b'] - g['a']) * (1 if np.dot(left((g['b'] - g['a'])), g['street']) > 0 else -1) for g in G)
    d /= np.linalg.norm(d)
    segs = []
    for g in G:
        a, b = (g['a'], g['b']) if np.dot(g['b'] - g['a'], d) > 0 else (g['b'], g['a'])
        segs.append([a, b])
    segs.sort(key=lambda sg: np.dot(sg[0], d))
    merged = [segs[0]]
    for a, b in segs[1:]:
        pa, pb = merged[-1]
        da, db = (pb - pa) / np.linalg.norm(pb - pa), (b - a) / np.linalg.norm(b - a)
        lateral = abs(np.dot(a - pa, left(da)))
        if np.dot(da, db) > 0.997 and lateral < 2.0 and np.dot(a - pb, d) < 1.0:
            merged[-1] = [pa, b if np.dot(b, d) > np.dot(pb, d) else pb]   # (in line, overlapping: one)
        else: merged.append([a, b])
    pts = [merged[0][0]]
    for (a1, b1), (a2, b2) in zip(merged, merged[1:]):
        d1, d2 = b1 - a1, b2 - a2
        M = np.array([d1, -d2]).T
        p = (b1 + a2) / 2
        if abs(np.linalg.det(M)) > 1e-3:
            t, u = np.linalg.solve(M, a2 - a1)
            q = a1 + t * d1
            if np.linalg.norm(q - b1) < 25 and np.linalg.norm(q - a2) < 25: p = q
        pts.append(p)
    pts.append(merged[-1][1])
    return np.array(pts)


lines = [chain_line(G) for G in groups]
# the chains end to end (nearest ends), one line: their street sides agree along it
LINE = lines.pop(0)
while lines:
    j = min(range(len(lines)), key=lambda k: np.linalg.norm(lines[k][0] - LINE[-1]))
    LINE = np.vstack([LINE, lines.pop(j)])
print('PIECES %d (of %d placed), %d groups' % (len(pieces), len(P), len(groups)))


def at(Q, s):
    for a, b in zip(Q, Q[1:]):
        l = float(np.linalg.norm(b - a))
        if s <= l: return a + (b - a) * s / l
        s -= l
    return Q[-1]


L0 = float(sum(np.linalg.norm(b - a) for a, b in zip(LINE, LINE[1:])))
D = np.array([at(LINE, s) for s in np.arange(0, L0, 0.5)] + [LINE[-1]])
k = int(ROUND / 0.5)
R = np.array([D[i - min(k, i, len(D) - 1 - i):i + min(k, i, len(D) - 1 - i) + 1].mean(0) for i in range(len(D))])
LINE = R
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(LINE, axis=0), axis=1))])
L = float(S[-1])
TAN = np.array([LINE[min(i + 1, len(LINE) - 1)] - LINE[max(i - 1, 0)] for i in range(len(LINE))])
TAN /= np.linalg.norm(TAN, axis=1)[:, None]
NOUT = np.array([left(t) for t in TAN])                     # (the street: on the line's left)
print('LINE %.0f m' % L)


def frame(s):
    s = min(max(s, 0), L)
    i = min(int(np.searchsorted(S, s, side='right') - 1), len(S) - 2)
    f = (s - S[i]) / max(1e-9, S[i + 1] - S[i])
    p = LINE[i] * (1 - f) + LINE[i + 1] * f
    n = NOUT[i] * (1 - f) + NOUT[i + 1] * f
    return p, n / np.linalg.norm(n)


def V(p, z):
    return (float(p[0]), float(-p[1]), float(z))


def material(name, image=None, color=(0.8, 0.8, 0.8), rough=0.9, alpha=False, metal=0.0, normal=None):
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
    if normal:
        nt = m.node_tree.nodes.new('ShaderNodeTexImage')
        nt.image = bpy.data.images.load(os.path.join(TEX, normal)); nt.image.colorspace_settings.name = 'Non-Color'
        nm = m.node_tree.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
        m.node_tree.links.new(nt.outputs['Color'], nm.inputs['Color'])
        m.node_tree.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def obj(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


def quad(bm, uvl, pts, uvs, mi=0):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f


ST = 1.0
cuts = np.arange(0, L + 1e-6, ST)
if cuts[-1] < L: cuts = np.append(cuts, L)

# --- The bank: its face (two bands, leaning back), the plateau over all it encloses ----------------
face_m = material('talus_face', 'face.jpg', rough=0.95, normal='face_n.jpg')
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
crest_pts = []
for s0, s1 in zip(cuts, cuts[1:]):
    p0, n0 = frame(s0); p1, n1 = frame(s1)
    h0, h1 = crest_h(s0), crest_h(s1)
    u0, u1 = s0 / FACE_U, s1 / FACE_U
    f0, f1 = p0 - n0 * FOOT, p1 - n1 * FOOT
    m0, m1 = p0 - n0 * (FOOT + LEAN * 0.35), p1 - n1 * (FOOT + LEAN * 0.35)
    c0, c1 = p0 - n0 * CREST_IN, p1 - n1 * CREST_IN
    quad(bm, uvl, [V(f0, 0), V(f1, 0), V(m1, h1 * 0.55), V(m0, h0 * 0.55)], [(u0, 0), (u1, 0), (u1, 0.55), (u0, 0.55)])
    quad(bm, uvl, [V(m0, h0 * 0.55), V(m1, h1 * 0.55), V(c1, h1), V(c0, h0)], [(u0, 0.55), (u1, 0.55), (u1, 1), (u0, 1)])
    crest_pts.append((c0, h0))
crest_pts.append((frame(L)[0] - frame(L)[1] * CREST_IN, crest_h(L)))
# the open end closed straight, by an earth face from the last crest point to the first
(ce, he), (cs, hs) = crest_pts[-1], crest_pts[0]
span = float(np.linalg.norm(cs - ce))
nseg = max(1, int(span / ST))
for i in range(nseg):
    a, b = ce + (cs - ce) * i / nseg, ce + (cs - ce) * (i + 1) / nseg
    ha, hb = he + (hs - he) * i / nseg, he + (hs - he) * (i + 1) / nseg
    u0, u1 = i * span / nseg / FACE_U, (i + 1) * span / nseg / FACE_U
    quad(bm, uvl, [V(a, 0), V(b, 0), V(b, hb), V(a, ha)], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
# (its two ends: the profile between the face's foot and the crest)
for s, rev in ((0.0, True), (L, False)):
    p, n = frame(s); h = crest_h(s)
    pts = [V(p - n * FOOT, 0), V(p - n * CREST_IN, 0), V(p - n * CREST_IN, h), V(p - n * (FOOT + LEAN * 0.35), h * 0.55)]
    quad(bm, uvl, pts[::-1] if rev else pts, [(0, 0), (0.08, 0), (0.08, 1), (0, 0.55)])
bank = obj('talus', bm, [face_m])
# the plateau: the crest's ring, filled
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
ring = crest_pts[::2] if len(crest_pts) > 400 else crest_pts
vs = [bm.verts.new(V(c, h + 0.05)) for c, h in ring]
bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=[bm.edges.new((a, b)) for a, b in zip(vs, vs[1:] + vs[:1])])
for f in bm.faces:
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 4.0, l.vert.co.y / 4.0)
# (laid flat: the game's soil, sandier, 4 m a tile)
soil = material('talus_sol', os.path.abspath('assets/textures/soil/soil.jpg'), rough=1.0)
_mix = soil.node_tree.nodes.new('ShaderNodeMix'); _mix.data_type = 'RGBA'; _mix.blend_type = 'MULTIPLY'
_mix.inputs['Factor'].default_value = 0.5; _mix.inputs['B'].default_value = (0.95, 0.78, 0.55, 1)
_tex = next(nd for nd in soil.node_tree.nodes if nd.type == 'TEX_IMAGE')
soil.node_tree.links.new(_tex.outputs['Color'], _mix.inputs['A'])
soil.node_tree.links.new(_mix.outputs['Result'], soil.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
me = bpy.data.meshes.new('talus_plateau'); bm.to_mesh(me); bm.free(); me.materials.append(soil)
plateau = bpy.data.objects.new('talus_plateau', me); scene.collection.objects.link(plateau)
# (enclosed ground: the polygon of the crest, for what it replaces)
ENCLOSED = [c for c, _ in ring]

# --- The crest's tufts -----------------------------------------------------------------------------
top_m = material('talus_top', 'top.png', rough=0.9, alpha=True)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
CW, CH = 6.0, 1.6                                            # (6 m chords: a fifth of top.png each)
for row, (dy, shift) in enumerate(((0.25, 0.0), (2.4, 3.0))):
    s = shift
    while s < L - 1:
        sb = min(s + CW, L)
        pa, na = frame(s); pb, nb = frame(sb)
        qa, qb = pa - na * (CREST_IN + dy), pb - nb * (CREST_IN + dy)
        u0 = ((s // CW) % 5) / 5.0; u1 = u0 + (sb - s) / CW / 5.0
        if row: u0, u1 = 1 - u0, 1 - u1
        za, zb = crest_h(s) - 0.08, crest_h(sb) - 0.08
        quad(bm, uvl, [V(qa, za), V(qb, zb), V(qb, zb + CH), V(qa, za + CH)], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
        s = sb
obj('talus_touffes', bm, [top_m])

# --- The hedge, the walk ---------------------------------------------------------------------------
hedge_m = material('talus_haie', 'hedge.jpg', rough=0.95)
pav = material('talus_trottoir', os.path.abspath('assets/textures/sidewalk/paving_grey.jpg'), rough=0.9)
curb = material('talus_bordure', os.path.abspath('assets/textures/sidewalk/curb_grey.jpg'), rough=0.9)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for s0, s1 in zip(cuts, cuts[1:]):
    p0, n0 = frame(s0); p1, n1 = frame(s1)
    i0, i1 = p0 - n0 * HEDGE_D, p1 - n1 * HEDGE_D
    quad(bm, uvl, [V(p0, 0.15), V(p1, 0.15), V(p1, 0.15 + HEDGE_H), V(p0, 0.15 + HEDGE_H)], [(s0 / 3, 0), (s1 / 3, 0), (s1 / 3, 1), (s0 / 3, 1)])
    quad(bm, uvl, [V(p0, 0.15 + HEDGE_H), V(p1, 0.15 + HEDGE_H), V(i1, 0.15 + HEDGE_H), V(i0, 0.15 + HEDGE_H)], [(s0 / 3, 0.6), (s1 / 3, 0.6), (s1 / 3, 1), (s0 / 3, 1)])
    w0, w1 = p0 + n0 * WALK, p1 + n1 * WALK
    quad(bm, uvl, [V(w0, 0.15), V(w1, 0.15), V(p1, 0.15), V(p0, 0.15)], [(s0 / 3, 0), (s1 / 3, 0), (s1 / 3, WALK / 3.09), (s0 / 3, WALK / 3.09)], 1)
    quad(bm, uvl, [V(w1, 0), V(w0, 0), V(w0, 0.15), V(w1, 0.15)], [(s1 / 3, 0), (s0 / 3, 0), (s0 / 3, 1), (s1 / 3, 1)], 2)
for s, rev in ((0.0, True), (L, False)):
    p, n = frame(s)
    pts = [V(p, 0.15), V(p - n * HEDGE_D, 0.15), V(p - n * HEDGE_D, 0.15 + HEDGE_H), V(p, 0.15 + HEDGE_H)]
    quad(bm, uvl, pts[::-1] if rev else pts, [(0, 0), (0.4, 0), (0.4, 1), (0, 1)])
obj('talus_haie_trottoir', bm, [hedge_m, pav, curb])

# bollards: brushed steel, a dark band near the top (as tools/build_talus.py)
steel = material('talus_borne', color=(0.62, 0.63, 0.64), rough=0.35, metal=0.9)
dark = material('talus_borne_bande', color=(0.05, 0.05, 0.05), rough=0.5)
PALMS_S = list(np.arange(14, L - 4, 30.0))
bm = bmesh.new()
for s in np.arange(2, L - 1, 4.0):
    if any(abs(s - q) < 1.5 for q in PALMS_S): continue
    p, n = frame(s)
    c = Matrix.Translation(V(p + n * (WALK - 0.6), 0.15))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.07, radius2=0.07, depth=0.78, matrix=c @ Matrix.Translation((0, 0, 0.39)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.072, radius2=0.072, depth=0.06, matrix=c @ Matrix.Translation((0, 0, 0.81)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.07, radius2=0.06, depth=0.06, matrix=c @ Matrix.Translation((0, 0, 0.87)))
borne = obj('talus_bornes', bm, [steel, dark])
for f in borne.data.polygons:
    if 0.78 < f.center.z - 0.15 < 0.84: f.material_index = 1

for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('TALUS written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')

# --- Palms (the game's Washingtonias): in the walk every 30 m, on the plateau ---------------------
palms = []
for s in PALMS_S:
    p, n = frame(s); q = p + n * 1.7
    palms.append(['palm_la_free', round(float(q[0]), 2), 0.15, round(float(q[1]), 2), 0.0])
for i, s in enumerate(np.arange(10, L - 5, 22.0)):
    p, n = frame(s); q = p - n * (CREST_IN + 3.0 + (i % 3) * 2.0)
    palms.append(['palm_la_tall_free' if i % 2 else 'palm_la_free', round(float(q[0]), 2), round(crest_h(s) + 0.05, 2), round(float(q[1]), 2), 0.0])
base = os.path.splitext(out)[0]
json.dump(palms, open(base + '.props.json', 'w'))

# --- What it replaces: under the walk, hedge and bank (10 m pieces), and the ground it encloses -------
polys = []
for s0 in np.arange(0, L, 10.0):
    s1 = min(L, s0 + 10.0)
    (pa, na), (pb, nb) = frame(s0), frame(s1)
    ring4 = [pa + na * (WALK + 0.2), pb + nb * (WALK + 0.2), pb - nb * (CREST_IN + 0.2), pa - na * (CREST_IN + 0.2)]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring4])
polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ENCLOSED[::2]])
json.dump({'_doc': "tools/place_talus.py: the rocky bank along the user's pieces, its walk, and the ground it encloses",
           'replace': polys, 'noTrees': True}, open(base + '.json', 'w'), indent=1)
print('PALMS %d' % len(palms))
