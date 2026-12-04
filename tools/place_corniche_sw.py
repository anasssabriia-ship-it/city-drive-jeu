"""The corniche south-west of the Cabestan's green wall, as the user marked it
(tools/reality/sources/models6/placement_corniche.png): from the wall's end,
the Cascade (green), then the seafront railing (red) all along the
boulevard's sea side to the roundabout by West.91, then past it the police
station (blue), each against the next. The models are used as built
(assets/models6/*.glb, full detail: the user's word), on the back of the
sea side's sidewalk (the street mask assets/corniche_sw_mask.npz), their
street face on it.

    blender -b --python tools/place_corniche_sw.py -- assets/corniche_sw.glb

Writes <out>.glb (game coordinates: a landmark at the origin) and <out>.json
(replace, noTrees: the map's buildings and trees under them).
"""
import sys, os, json, math
import numpy as np
import bpy
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
MK = np.load('assets/corniche_sw_mask.npz')
G, (X0, Z0) = MK['grid'], MK['origin']
WALL_END = np.array([-2252.6, -168.6])          # the green wall's south-west end (tools/build_cabestan_strip.py)


def back_edge_x(x):
    """The corniche's sea-side sidewalk back, at column x: (x, z)."""
    c = G[:, int(x - X0)]
    zs = np.nonzero(c == 1)[0]
    i = zs.min()
    while i > 0 and c[i - 1] in (2, 4): i -= 1
    return np.array([x, Z0 + i - 0.3])


def back_edge_z(z):
    """The road south-west of the roundabout, its sea side's sidewalk back at row z."""
    r = G[int(z - Z0)]
    xs = np.nonzero(r == 1)[0]
    xs = xs[(xs + X0 > -2700) & (xs + X0 < -2520)]
    i = xs.min()
    while i > 0 and r[i - 1] in (2, 4): i -= 1
    return np.array([X0 + i - 0.3, z])


def back_edge_mid(z):
    """The boulevard's bend down to the roundabout: its sea side's sidewalk back at row z."""
    r = G[int(z - Z0)]
    xs = np.nonzero(r == 1)[0]
    xs = xs[(xs + X0 > -2570) & (xs + X0 < -2440)]
    i = xs.min()
    while i > 0 and r[i - 1] in (2, 4): i -= 1
    return np.array([X0 + i - 0.3, z])


def smooth(P, k=5):
    Q = P.copy()
    for i in range(len(P)):
        Q[i] = P[max(0, i - k):i + k + 1].mean(0)
    return Q


# the boulevard, south-west (the roundabout) to north-east (the wall); the road past the roundabout
CORN = smooth(np.array([back_edge_x(x) for x in np.arange(-2478, -2252, 1.0)]))
CORN = np.vstack([CORN, WALL_END])
SOUTH = smooth(np.array([back_edge_z(z) for z in np.arange(330, 232, -1.0)]))     # (south-west to north-east too)
# the police station's north-east end: where the user marked it (a cafes.glb put there in Godot)
MARK = np.array([-2563.1, 254.7])
iM = int(np.argmin([np.linalg.norm(p - MARK) for p in SOUTH]))
# one line for the railing, from the mark round the roundabout and up the boulevard to the wall
MID = smooth(np.array([back_edge_mid(z) for z in np.arange(232, 86, -1.0)]))
CORN = np.vstack([SOUTH[iM:], MID, CORN])


def length(P):
    return float(sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:])))


def at(P, s):
    for a, b in zip(P, P[1:]):
        L = float(np.linalg.norm(b - a))
        if s <= L: return a + (b - a) * s / L
        s -= L
    return P[-1]


def frame(P, s0, s1):
    """Model frame from arc length s0 to s1: x along the line (north-east), y to the sea, z up."""
    a, b = at(P, s0), at(P, s1)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([t[1], -t[0]])                   # (left of north-east: the sea, north-west)
    if np.dot(n, [-1, -1]) < 0: n = -n
    T3, N3 = Vector((t[0], -t[1], 0)), Vector((n[0], -n[1], 0))
    assert T3.cross(N3).z > 0
    M = Matrix((T3, N3, Vector((0, 0, 1)))).transposed().to_4x4()
    M.translation = Vector((a[0], -a[1], 0))
    return M


def load(name):
    """A model's objects (its roots: imported once, then linked copies)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(f'assets/models6/{name}.glb'))
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs: o.select_set(False)
    return objs


def place(objs, M, name):
    """The objects' roots put under a new empty at M."""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.matrix_world = M
    for o in objs:
        if o.parent is None: o.parent = e
    return e


def copy_tree(root):
    """A linked copy of an object and its children."""
    c = root.copy(); bpy.context.scene.collection.objects.link(c)
    for ch in root.children:
        cc = copy_tree(ch); cc.parent = c; cc.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
    return c


bpy.ops.wm.read_factory_settings(use_empty=True)
L = length(CORN)
foot = []

# the Cascade: its x from -24.5 to 9.0; between the wall and it, the railing (the user's: the railing
# against the wall, the Cascade ~50 m on, at the Av. TanTan corner, railing again after it)
cas = load('cascade')
RAIL_BEFORE = 50.0
S_CAS = L - RAIL_BEFORE - 9.0
place(cas, frame(CORN, S_CAS, S_CAS + 1.0), 'cascade')
foot.append((S_CAS - 24.6, S_CAS + 9.0, CORN, 8.5))

# the railing: 10 m segments from the Cascade's far end south-west to the roundabout, the end piece there
rail = load('garde_corps')
seg = next(o for o in rail if o.name == 'segment'); end = next(o for o in rail if o.name == 'end')
for o in [o for o in rail if o.parent is None and o.name not in ('segment', 'end')]:
    for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch)
# (the low wall under it, the user's: the railing raised by WALL_H on a concrete wall as wide as its beam)
WALL_H = 0.45
import bmesh
bm = bmesh.new()
r = bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(10.0, 0.60, WALL_H + 0.30), verts=r['verts'])
bmesh.ops.translate(bm, vec=(5.0, 0.20, (WALL_H + 0.30) / 2 - 0.30), verts=r['verts'])
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    f.normal_update(); n = f.normal
    for l in f.loops:
        c = l.vert.co
        l[uv].uv = ((c.x if abs(n.x) < 0.5 else c.y) / 2.0, (c.z if abs(n.z) < 0.5 else c.y) / 2.0)
wme = bpy.data.meshes.new('gc_wall'); bm.to_mesh(wme); bm.free()
conc = next(c for c in seg.children_recursive if c.type == 'MESH' and 'concrete' in c.name)
post = next(c for c in seg.children_recursive if c.type == 'MESH' and 'post' in c.name)
wme.materials.append(post.data.materials[0])          # (white, as the posts: the user's)
wall = bpy.data.objects.new('gc_wall', wme); bpy.context.scene.collection.objects.link(wall)
wall.parent = seg
for o in [seg, end]:
    for ch in o.children: ch.location.z += WALL_H
wall.location.z = 0.0
k = 0
BENT = []
WHITE = post.data.materials[0].copy(); WHITE.name = 'gc_white_wall'
_b = WHITE.node_tree.nodes.get('Principled BSDF')
if _b:
    _b.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1)
    for l in list(WHITE.node_tree.links):
        if l.to_socket == _b.inputs['Base Color'] and l.from_node.type == 'TEX_IMAGE':
            # (the posts' texture brightened: its average to near white)
            import numpy as _np
            im = l.from_node.image; w_, h_ = im.size
            px = _np.array(im.pixels[:], _np.float32).reshape(h_, w_, 4)
            px[..., :3] = _np.clip(px[..., :3] / max(1e-3, float(px[..., :3].mean())) * 0.92, 0, 1)
            im2 = bpy.data.images.new('gc_white_wall', w_, h_); im2.pixels.foreach_set(px.ravel()); im2.pack()
            l.from_node.image = im2


def bend(P, s_lo, s_hi):
    """The segment (its pieces, wall included) bent along the line from s_lo to s_hi:
    smooth round the curves, no gap nor kink between segments (the user's)."""
    global k
    seg.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
    for ch in [c for c in seg.children_recursive if c.type == 'MESH']:
        me = ch.data.copy()
        mw = ch.matrix_world.copy()
        for v in me.vertices:
            q = mw @ v.co                                   # (segment frame: x 0..10 along, y to the sea)
            sp = s_lo + (q.x / 10.0) * (s_hi - s_lo)
            p = at(P, sp)
            a, b = at(P, max(0.0, sp - 0.5)), at(P, sp + 0.5)
            t = (b - a) / np.linalg.norm(b - a); n = np.array([t[1], -t[0]])
            if np.dot(n, [-1, -1]) < 0: n = -n
            v.co = Vector((p[0] + n[0] * q.y, -(p[1] + n[1] * q.y), q.z))
        if 'concrete' in ch.name or 'wall' in ch.name:      # (its beam and wall white, as the posts: the user's)
            me.materials.clear(); me.materials.append(WHITE)
        o = bpy.data.objects.new(f'rail_{k}_{ch.name}', me); bpy.context.scene.collection.objects.link(o)
        BENT.append(o)
    k += 1


def lay_rail(s_hi, s_lo):
    n = max(1, round((s_hi - s_lo) / 10.0))
    d = (s_hi - s_lo) / n
    for i_ in range(n): bend(CORN, s_hi - (i_ + 1) * d, s_hi - i_ * d)


lay_rail(L, S_CAS + 9.0 + 0.3)                     # (from the wall to the Cascade)
lay_rail(S_CAS - 24.6 - 0.3, 0.0)                  # (from the Cascade to the police station, against it)
for o in list(seg.children_recursive) + [seg] + list(end.children_recursive) + [end]: bpy.data.objects.remove(o)
s = 0.0
foot.append((0.0, S_CAS - 24.6, CORN, 1.5))
foot.append((S_CAS + 9.0, L, CORN, 1.5))
print('railing: %d segments, %.0f m' % (k, k * 10))

# the police station past the roundabout: its +x end (28) at the road's start
com = load('commissariat')
SOUTH = SOUTH[:iM + 1]
L2 = length(SOUTH)
place(com, frame(SOUTH, L2 - 28.0, L2), 'commissariat')
foot.append((L2 - 28.0, L2, SOUTH, 12.0))

for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')

# what they replace: the map's buildings and trees on their footprints
polys = []
for s0, s1, P, depth in foot:
    pts = [at(P, s) for s in np.linspace(s0, s1, max(2, int((s1 - s0) / 5) + 1))]
    front, back = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = (b - a) / np.linalg.norm(b - a); n = np.array([t[1], -t[0]])
        if np.dot(n, [-1, -1]) < 0: n = -n
        front.append(p - n * 0.2); back.append(p + n * depth)
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in front + back[::-1]])
json.dump({'_doc': 'tools/place_corniche_sw.py: the Cascade, the seafront railing and the police station on the corniche south-west of the Cabestan',
           'replace': polys, 'noTrees': True}, open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
print('corniche %.0f m, cascade at s %.0f, station %.0f m past the roundabout' % (L, S_CAS, L2))
