"""The Anfaplace Mall entrance (Casablanca, on the corniche), after the picture
tools/reality/sources/models6/anfaplace.jpeg (textures: tools/prep_anfaplace_tex.py),
at real size: the great curved board-formed ochre wall with the « AP » logo, the
deep entrance under its concrete slab, the wide stairs (20 steps, a landing),
the curved stone planter with its clipped hedge, fan palms and a date palm, the
white letters ANFAPLACE MALL on posts along the roof's edge, the crowd barriers
on the roof and at the bottom right, the low stone wall, bollards and a bin.
Model coordinates: x along the front (left to right as seen), y back (Blender),
z up; the street level at z = 0, the stairs' foot at y = 0.

    blender -b --python tools/build_anfaplace.py -- <out.glb> [--render shot.png]

ANF_CAM='{"loc": [...], "target": [...], "lens": 18}': the render's camera.
(Helpers: copied from tools/build_cabestan.py.)
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
STREET = RENDER is not None
TEX = os.path.abspath('assets/cabestan')               # (the palms' leaflets and bark)
ATEX = os.path.abspath('assets/models6/anfaplace')
RNG = np.random.default_rng(8)
UP = Vector((0, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
XF = Matrix.Identity(4)
X = lambda p: XF @ Vector(p)
BUSH_DENSITY = 3.4
MATS = {}


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0:
        b.inputs['Specular IOR Level'].default_value = 0.15     # (matte: no grey sheen at a grazing angle)
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(X(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None: want = XF.to_3x3() @ Vector(want)
    if want is not None and f.normal.dot(want) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            else:
                hh = Vector((n.x, n.y, 0)).normalized()
                uv = (c.x * -hh.y + c.y * hh.x, c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]
    return f


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0, rot=0.0, about=None):
    c = Vector(about) if about else Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    R = Matrix.Rotation(rot, 4, 'Z')
    P = lambda x, y, z: c + R @ (Vector((x, y, z)) - Vector((c.x, c.y, 0)))
    v = [P(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    ctr = sum(v, Vector()) / 8
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        q = [v[i] for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - ctr)


def bar(key, a, b, r=0.02, seg=10):
    ax = (b - a); L = ax.length; ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    ring = lambda c: [c + (side * math.cos(2 * math.pi * i / seg) + up * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r0, r1 = ring(a), ring(b)
    for i in range(seg):
        j = (i + 1) % seg
        face(key, [r0[i], r0[j], r1[j], r1[i]], want=(r0[i] + r0[j]) / 2 - a)


def extrude(key, poly2d, y0, depth, tile=1.0):
    """A flat outline (x, z) standing upright, depth thick along y (its front at y0)."""
    bm = bm_of(key)
    vf = [bm.verts.new(X((x, y0, z))) for x, z in poly2d]
    vb = [bm.verts.new(X((x, y0 + depth, z))) for x, z in poly2d]
    lay = bm.loops.layers.uv.verify()
    f1 = bm.faces.new(vf); f2 = bm.faces.new(vb[::-1])
    for f in (f1, f2):
        f.normal_update()
    if f1.normal.y > 0: f1.normal_flip(); f2.normal_flip()
    n = len(poly2d)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([vf[i], vf[j], vb[j], vb[i]])
    for f in bm.faces:
        for l in f.loops: l[lay].uv = ((l.vert.co.x + l.vert.co.y) / tile, l.vert.co.z / tile)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def ribbon(key, pts2d, width, y0, depth, closed=True):
    """A flat stroke along a polyline (x, z) of the given width, depth thick."""
    P = np.array(pts2d, float)
    n = len(P)
    nrm = []
    for i in range(n):
        a, b = P[i - 1] if (closed or i > 0) else P[i], P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = b - a; t /= np.linalg.norm(t)
        nrm.append(np.array([-t[1], t[0]]))
    L = [P[i] + nrm[i] * width / 2 for i in range(n)]
    R = [P[i] - nrm[i] * width / 2 for i in range(n)]
    rng_ = range(n) if closed else range(n - 1)
    for i in rng_:
        j = (i + 1) % n
        for yy, flip in ((y0, False), (y0 + depth, True)):
            q = [Vector((L[i][0], yy, L[i][1])), Vector((R[i][0], yy, R[i][1])), Vector((R[j][0], yy, R[j][1])), Vector((L[j][0], yy, L[j][1]))]
            face(key, q, want=Vector((0, 1 if flip else -1, 0)), tile=0.5)
        for A, B in ((L, L), (R, R)):
            q = [Vector((A[i][0], y0, A[i][1])), Vector((A[j][0], y0, A[j][1])), Vector((A[j][0], y0 + depth, A[j][1])), Vector((A[i][0], y0 + depth, A[i][1]))]
            mid = Vector(((A[i][0] + A[j][0]) / 2, 0, (A[i][1] + A[j][1]) / 2)) - Vector(((P[i][0] + P[j][0]) / 2, 0, (P[i][1] + P[j][1]) / 2))
            face(key, q, want=mid, tile=0.5)


def blob(key, x0, x1, y0, y1, z0, z1, lumps=0.18, sub=2, tile=1.5):
    """A foliage mass: a subdivided box, its surface pushed in and out."""
    bm_ = bmesh.new()
    bmesh.ops.create_cube(bm_, size=1.0)
    bmesh.ops.subdivide_edges(bm_, edges=bm_.edges[:], cuts=sub * 3, use_grid_fill=True)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    for v in bm_.verts:
        p = v.co.copy()
        n = p.normalized()
        k = 1 + lumps * (math.sin(p.x * 13.1 + p.z * 7.3) * 0.5 + math.sin(p.y * 11.7 + p.x * 5.1) * 0.5 + RNG.uniform(-0.6, 0.6))
        p = Vector((p.x * sx, p.y * sy, (p.z + 0.5) * sz)) + Vector((n.x * sx, n.y * sy, max(n.z, 0) * sz)) * (k - 1) * 0.35
        v.co = Vector((x0 + sx / 2 + p.x, y0 + sy / 2 + p.y, z0 + max(0.0, p.z)))
    dst = bm_of(key); lay = dst.loops.layers.uv.verify()
    vm = {v: dst.verts.new(v.co) for v in bm_.verts}
    for f in bm_.faces:
        nf = dst.faces.new([vm[v] for v in f.verts]); nf.normal_update()
        n = nf.normal
        for l in nf.loops:
            c = l.vert.co
            l[lay].uv = (((c.x if abs(n.x) < 0.7 else c.y) + c.y * 0.3) / tile, (c.z if abs(n.z) < 0.7 else c.y) / tile)
    bm_.free()


def bush(key, x0, x1, y0, y1, z0, z1, r=(0.35, 0.75), tile=None, crown=False):
    """A foliage mass: a dark green core (the box, rounded), clumps of leaves all
    over its surface toward the street: each clump three crossed cards of the
    picture's leaves (assets/cabestan/leaves_<key>.png, see-through between them)."""
    leaf = 'leaves_' + key
    if leaf not in MATS:
        MATS[leaf] = mat('cab_' + leaf, (1, 1, 1), 0.9, tex=load(os.path.join(TEX, leaf + '.png')), alpha=True, cull=False)
    # the core, a little inside
    m = (r[0] + r[1]) / 2 * 0.6
    box('core', x0 + m, x1 - m, y0 + m, y1, z0, max(z0 + 0.1, z1 - m), tile=1.0)
    dst = bm_of(leaf); lay = dst.loops.layers.uv.verify()
    area = (x1 - x0) * (z1 - z0) + 2 * (y1 - y0) * (z1 - z0) + (x1 - x0) * (y1 - y0)
    n = int(area / (((r[0] + r[1]) / 2) ** 2) * BUSH_DENSITY) + 6     # (dense: in the game no light goes through the gaps)
    for _ in range(n):
        side = RNG.choice(4, p=[0.55, 0.15, 0.15, 0.15])          # front, top, left end, right end
        rr = RNG.uniform(*r) * RNG.uniform(0.75, 1.15)
        if side == 0: c = Vector((RNG.uniform(x0, x1), y0 + RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(z0, z1)))
        elif side == 1: c = Vector((RNG.uniform(x0, x1), RNG.uniform(y0, y1), z1 + RNG.uniform(-0.2, 0.15) * rr))
        elif side == 2: c = Vector((x0 + RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(y0, y1), RNG.uniform(z0, z1)))
        else: c = Vector((x1 - RNG.uniform(-0.1, 0.3) * rr, RNG.uniform(y0, y1), RNG.uniform(z0, z1)))
        if crown and c.z < z0 + (z1 - z0) * 0.3: rr *= 0.7
        base = Matrix.Rotation(RNG.uniform(0, math.pi), 4, 'Z') @ Matrix.Rotation(RNG.uniform(-0.4, 0.4), 4, 'X')
        u0, v0 = RNG.integers(2) * 0.0, 0.0
        flip = RNG.random() < 0.5
        for k, R3 in enumerate((Matrix.Identity(4), Matrix.Rotation(math.pi / 3, 4, 'Z'), Matrix.Rotation(math.pi / 2, 4, 'X'))):
            M = base @ R3
            q = [c + (M @ Vector((a, 0, b))).to_3d() * rr for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            q = [Vector((p.x, p.y, max(p.z, z0 - 0.02))) for p in q]
            vs = [dst.verts.new(X(p)) for p in q]
            f = dst.faces.new(vs)
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if flip: uv = [(1 - a, b) for a, b in uv]
            for l, t in zip(f.loops, uv): l[lay].uv = t


def card(name, x0, x1, y, z0, z1, rot=0.0):
    """A plant cut out of the picture, standing (its front toward the street)."""
    key = 'card_' + name
    MATS[key] = mat('cab_' + key, (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'cards', name + '.png')), alpha=True, cull=False)
    c = Vector(((x0 + x1) / 2, y, 0)); R = Matrix.Rotation(rot, 4, 'Z')
    P = lambda x, z: c + R @ Vector((x - c.x, 0, z))
    face(key, [P(x0, z0), P(x1, z0), P(x1, z1), P(x0, z1)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])



# --- Plant makers --------------------------------------------------------------------------------
# the fan palms: their trunks (the picture's criss-cross bark), their crowns the card in front
def trunk(x, y, h, r0=0.2, r1=0.16, seg=14):
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        q = [Vector((x + r0 * math.cos(a0), y + r0 * math.sin(a0), 0)), Vector((x + r0 * math.cos(a1), y + r0 * math.sin(a1), 0)),
             Vector((x + r1 * math.cos(a1), y + r1 * math.sin(a1), h)), Vector((x + r1 * math.cos(a0), y + r1 * math.sin(a0), h))]
        face('trunk', q, uvs=[(k / seg * 2, 0), ((k + 1) / seg * 2, 0), ((k + 1) / seg * 2, h / 1.6), (k / seg * 2, h / 1.6)],
             want=Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)))


MATS['fan'] = mat('cab_fan', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'fan.png')), alpha=True, cull=False)
MATS['leaflet'] = mat('cab_leaflet', (1, 1, 1), 0.8, tex=load(os.path.join(TEX, 'leaflet.png')), alpha=True, cull=False)
MATS['leaflet_dark'] = mat('cab_leaflet_dark', (1, 1, 1), 0.8, tex=load(os.path.join(TEX, 'leaflet_dark.png')), alpha=True, cull=False)
MATS['fan_dark'] = mat('cab_fan_dark', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'fan_dark.png')), alpha=True, cull=False)
MATS['banana'] = mat('cab_banana', (1, 1, 1), 0.8, tex=load(os.path.join(TEX, 'banana_leaf.png')), alpha=True, cull=False)
MATS['petiole'] = mat('cab_petiole', (0.16, 0.20, 0.09), 0.85)
MATS['culm'] = mat('cab_culm', (0.52, 0.55, 0.22), 0.6)


def leaf_quad(key, base, d, t, length, width, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """A leaf card: from base along d (length), across t (width)."""
    q = [base - t * width / 2, base + t * width / 2, base + t * width / 2 + d * length, base - t * width / 2 + d * length]
    face(key, q, uvs=list(uv))


def fan_leaf(base, d, L, dark=False, n=42):
    """A fan palm's leaf in 3D: n leaflets spread over ~200 deg from the petiole's
    end, each a strip of three sections, its tip drooping; the fan itself turned
    across the petiole and a little cupped."""
    key = 'leaflet_dark' if dark else 'leaflet'
    side = d.cross(UP); side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    up = side.cross(d).normalized()                                  # the fan's plane: side x (d, up)
    roll = RNG.uniform(-0.6, 0.6)
    s2 = (side * math.cos(roll) + up * math.sin(roll)).normalized()
    u2 = d.cross(s2).normalized() * -1
    span = math.radians(RNG.uniform(180, 220))
    for k in range(n):
        a = -span / 2 + span * (k + 0.5) / n + RNG.uniform(-0.03, 0.03)
        # leaflet direction in the fan plane (around the petiole's axis d, across s2)
        dirv = (d * math.cos(a) + s2 * math.sin(a)).normalized()
        w = 0.034 * L / 0.8
        cup = u2 * (0.12 * abs(math.sin(a)))
        pts = []
        for j, f in enumerate((0.0, 0.45, 0.75, 1.0)):
            droop = Vector((0, 0, -0.55 * f * f * L * (0.6 + 0.4 * abs(math.sin(a)))))
            pts.append(base + dirv * L * f + cup * L * f + droop)
        tw = dirv.cross(u2).normalized()
        for j in range(3):
            w0, w1 = w * (1 - 0.3 * j / 3), w * (1 - 0.3 * (j + 1) / 3)
            v0, v1 = j / 3, (j + 1) / 3
            # (the fold: the strip's two halves a little V-shaped)
            fold = u2 * w0 * 0.6                                    # (the leaflet's fold: a shallow V)
            m0, m1 = pts[j] + fold, pts[j + 1] + fold * (w1 / w0)
            face(key, [pts[j] - tw * w0, m0, m1, pts[j + 1] - tw * w1], uvs=[(0, v0), (0.5, v0), (0.5, v1), (0, v1)])
            face(key, [m0, pts[j] + tw * w0, pts[j + 1] + tw * w1, m1], uvs=[(0.5, v0), (1, v0), (1, v1), (0.5, v1)])


def fan_crown(x, y, ztop, n=22, size=1.0):
    """A fan palm's crown: n fan leaves on their petioles, all round, the lower ones drooping."""
    top = Vector((x, y, ztop))
    for k in range(n):
        az = 2 * math.pi * k / n + RNG.uniform(-0.15, 0.15)
        el = RNG.uniform(-0.55, 1.2)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        pl = RNG.uniform(0.7, 1.1) * size
        end = top + d * pl
        bar('petiole', top, end, 0.025, 6)
        # the fan: its plane across the petiole, tilted at random, a little drooping
        side = d.cross(UP); side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        up = side.cross(d).normalized()
        roll = RNG.uniform(-0.5, 0.5)
        t = side * math.cos(roll) + up * math.sin(roll)
        dd = (d + Vector((0, 0, -0.25))).normalized()
        L = RNG.uniform(0.6, 0.95) * size
        fan_leaf(end, d, L, RNG.random() < 0.35)


def ravenala(x, y, z0, h, n=9, plane=0.0):
    """A traveller's palm (the picture's): its trunk, then long paddle leaves on
    petioles fanning in one vertical plane."""
    trunk(x, y, z0 + h, 0.17, 0.14)
    top = Vector((x, y, z0 + h))
    ax = Vector((math.cos(plane), math.sin(plane), 0))
    for k in range(n):
        a = math.radians(-70 + 140 * k / (n - 1)) + RNG.uniform(-0.06, 0.06)
        d = (ax * math.sin(a) + UP * math.cos(a)).normalized()
        pl = RNG.uniform(1.0, 1.4)
        end = top + d * pl
        bar('petiole', top, end, 0.04, 6)
        dd = (d + Vector((0, 0, -0.15 * abs(math.sin(a))))).normalized()
        t = dd.cross(Vector((-ax.y, ax.x, 0))).normalized()
        t = (t + Vector((-ax.y, ax.x, 0)) * 0.6).normalized()
        leaf_quad('banana', end, dd, t, RNG.uniform(1.6, 2.1), 0.55)




# --- Materials ---------------------------------------------------------------------------------------------
MATS['ochre'] = mat('anf_ochre', (1, 1, 1), 0.9, tex=load(os.path.join(ATEX, 'ochre.jpg')))
MATS['ochre_dark'] = mat('anf_ochre_dark', (0.62, 0.58, 0.54), 0.9, tex=load(os.path.join(ATEX, 'ochre.jpg')))
MATS['stone'] = mat('anf_stone', (1, 1, 1), 0.9, tex=load(os.path.join(ATEX, 'stone.jpg')))
MATS['stone_light'] = mat('anf_stone_light', (1, 1, 1), 0.9, tex=load(os.path.join(ATEX, 'stone_light.jpg')))
MATS['portal'] = mat('anf_portal', (1, 1, 1), 0.9, tex=load(os.path.join(ATEX, 'portal.jpg')))
MATS['stair'] = mat('anf_stair', (1, 1, 1), 0.8, tex=load(os.path.join(ATEX, 'stair.jpg')))
MATS['step_dark'] = mat('anf_step_dark', (0.13, 0.13, 0.14), 0.8)
MATS['glass'] = mat('anf_glass', (0.05, 0.06, 0.07), 0.08, 0.4)
MATS['frame'] = mat('anf_frame', (0.10, 0.10, 0.11), 0.5, 0.6)
MATS['letters'] = mat('anf_letters', (0.62, 0.62, 0.61), 0.55)
MATS['post'] = mat('anf_post', (0.55, 0.56, 0.57), 0.45, 0.6, cull=False)
MATS['steel'] = mat('anf_steel', (0.72, 0.73, 0.74), 0.3, 0.9, cull=False)
MATS['black'] = mat('anf_black', (0.04, 0.04, 0.045), 0.6)
MATS['band'] = mat('anf_band', (0.85, 0.85, 0.85), 0.4)
MATS['soil'] = mat('anf_soil', (0.20, 0.15, 0.10), 0.95)
MATS['core'] = mat('anf_core', (0.05, 0.09, 0.04), 0.95)
MATS['logo'] = mat('anf_logo', (1, 1, 1), 0.5, tex=load(os.path.join(ATEX, 'logo.png')), alpha=True, cull=False)
MATS['logo_side'] = mat('anf_logo_side', (0.10, 0.14, 0.30), 0.5)
MATS['frond'] = mat('anf_frond', (1, 1, 1), 0.85, tex=load(os.path.join(ATEX, 'frond.png')), alpha=True, cull=False)
MATS['leaves_anfahedge'] = mat('anf_leaves_hedge', (1, 1, 1), 0.9, tex=load(os.path.join(ATEX, 'leaves_anfahedge.png')), alpha=True, cull=False)
MATS['trunk'] = mat('anf_trunk', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'trunk.jpg')))

# --- The layout (meters): x along the front (left to right as seen), y back, z up --------------------------------
RISE, TREAD = 0.16, 0.34
N_LOW, N_UP, LANDING = 12, 8, 1.3
Y_TOP = (N_LOW + N_UP) * TREAD + LANDING            # the upper landing's front edge
Z_TOP = (N_LOW + N_UP) * RISE                       # 3.2 m
SLAB_Z0, SLAB_Z1 = Z_TOP + 2.45, Z_TOP + 3.55       # the portal's slab (its opening 0.25 x the wall's height)
WALL_H = 9.8                              # the curved wall's top


# the curved wall: an arc through A (by the portal), M, B (its near end)
# the big wall: a straight panel facing the street (its logo), its left end curving
# back to the entrance (a quarter circle of 7.5 m)
WALL_Y = 0.9
# (the picture's ratios to the wall's height H: the stair 0.75 H wide at its foot, 0.45 H at its top)
CC = np.array([7.4, Y_TOP + 0.3]); RX, RY = 7.4 - 4.4, Y_TOP + 0.3 - WALL_Y
ARC = [CC + np.array([RX * math.cos(a), RY * math.sin(a)]) for a in np.linspace(math.pi, 1.5 * math.pi, 22)]
ARC += [np.array([x, WALL_Y]) for x in np.linspace(7.4, 21.0, 12)[1:]]
A, B = ARC[0], ARC[-1]


def arc_x(y):
    """The curved wall's x where its face is at depth y (its left part), or None."""
    for p, q in zip(ARC, ARC[1:]):
        if (p[1] - y) * (q[1] - y) <= 0 and p[1] != q[1]:
            return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
    return None


def stair_right(y):
    x = arc_x(y)
    return min(x if x is not None else 7.4, 7.4)


# --- The stairs: a lower flight, a landing, an upper flight, the upper landing --------------------------------------
y = 0.0
for k in range(N_LOW + N_UP):
    z0, z1 = k * RISE, (k + 1) * RISE
    if k == N_LOW:
        xr = stair_right(y + LANDING)
        box('stair', 0, xr, y, y + LANDING, 0, z0, tile=2.0)
        y += LANDING
    xr = stair_right(y + TREAD)
    box('stair', 0, xr, y, y + 40.0 if False else Y_TOP + 9, z0, z1, tile=2.0) if False else None
    # (each step a slab from its riser to the top: the flights read as solid stairs)
    box('stair', 0, xr, y, Y_TOP + 0.01, z0, z1, tile=2.0)
    face('step_dark', [Vector((0, y - 0.005, z0 + 0.01)), Vector((xr, y - 0.005, z0 + 0.01)), Vector((xr, y - 0.005, z1 - 0.01)), Vector((0, y - 0.005, z1 - 0.01))], want=Vector((0, -1, 0)))
    y += TREAD
# the upper landing and the portal's floor
box('stair', -14, 9.5, Y_TOP, Y_TOP + 8, 0, Z_TOP, tile=3.0)

# --- The portal: its slab, its left pier, its side walls, the glass doors at the back ------------------------------------
box('portal', -2.0, 6.0, Y_TOP - 0.6, Y_TOP + 7.0, SLAB_Z0, SLAB_Z1, tile=4.0)
box('ochre', -15.0, 0.0, Y_TOP + 1.2, Y_TOP + 2.0, Z_TOP, SLAB_Z1, tile=4.2)       # the front wall left of the opening
box('ochre', -2.0, 0.0, Y_TOP - 0.6, Y_TOP + 1.2, Z_TOP, SLAB_Z0, tile=4.2)       # the left pier
box('glass', 0.0, 4.6, Y_TOP + 9.2, Y_TOP + 9.6, Z_TOP, SLAB_Z0)                    # the back: deep, dark
box('glass', 0.0, 0.2, Y_TOP + 1.2, Y_TOP + 9.6, Z_TOP, SLAB_Z0)
box('portal', -2.0, 6.0, Y_TOP + 7.0, Y_TOP + 9.6, SLAB_Z0, SLAB_Z1, tile=4.0)
for k in range(3):                                                                   # the glass doors
    x0 = 0.4 + k * 1.3
    box('glass', x0, x0 + 1.2, Y_TOP + 9.1, Y_TOP + 9.15, Z_TOP, Z_TOP + 2.3)
    box('frame', x0 - 0.05, x0 + 0.05, Y_TOP + 9.05, Y_TOP + 9.15, Z_TOP, Z_TOP + 2.35)
box('frame', 0.3, 4.3, Y_TOP + 9.05, Y_TOP + 9.15, Z_TOP + 2.3, Z_TOP + 2.4)
box('ochre', -15.0, 0.0, Y_TOP + 2.0, Y_TOP + 9.0, SLAB_Z0, SLAB_Z1 - 0.3, tile=4.2)  # the building's roof left
# its roof's edge (the slab's top) on which the letters stand

# --- The curved wall with the logo ------------------------------------------------------------------------------------
T = 0.6
for p, q in zip(ARC, ARC[1:]):
    pa, pb = Vector((p[0], p[1], 0)), Vector((q[0], q[1], 0))
    n = (pb - pa).cross(UP).normalized()
    inner = Vector((CC[0], CC[1], 0)) if pa.x < CC[0] - 0.01 else Vector((pa.x, WALL_Y + 5.0, 0))
    if n.dot(inner - pa) > 0: n = -n                                                # (outward: toward the street)
    face('ochre', [pa, pb, pb + UP * WALL_H, pa + UP * WALL_H], want=n, tile=4.2)
    face('ochre', [pa - n * T + UP * WALL_H, pb - n * T + UP * WALL_H, pb + UP * WALL_H, pa + UP * WALL_H], want=UP, tile=4.2)
# its left end by the portal, its near end: a pier turning back, the glazing beyond
pa = Vector((ARC[0][0], ARC[0][1], 0))
box('ochre_dark', pa.x - 0.1, pa.x + 1.0, pa.y, pa.y + 7.0, 0, WALL_H, tile=4.2)
pb = Vector((ARC[-1][0], ARC[-1][1], 0))
box('ochre_dark', pb.x - 0.2, pb.x + 0.8, pb.y, pb.y + 2.5, 0, WALL_H, tile=4.2)
box('glass', pb.x + 0.8, pb.x + 8.0, pb.y + 2.3, pb.y + 2.4, 0.0, WALL_H - 0.6)
box('ochre', pb.x + 0.8, pb.x + 8.0, pb.y + 2.0, pb.y + 2.4, WALL_H - 0.6, WALL_H, tile=4.2)
# its roof: from the arc back to the portal's depth (flat, a little under its top)
bm_r = bm_of('portal'); lay_r = bm_r.loops.layers.uv.verify()
rp = [Vector((p[0], p[1], WALL_H - 0.25)) for p in ARC] + [Vector((pb.x + 8.0, Y_TOP + 7.0, WALL_H - 0.25)), Vector((8.0, Y_TOP + 7.0, WALL_H - 0.25))]
fr_ = bm_r.faces.new([bm_r.verts.new(v) for v in rp]); fr_.normal_update()
if fr_.normal.z < 0: fr_.normal_flip()
for l in fr_.loops: l[lay_r].uv = (l.vert.co.x / 4, l.vert.co.y / 4)

# the logo, on the wall's face (its tangent there), its letters standing 8 cm off it with their edge
LOGO_X, LOGO_W, LOGO_H, LOGO_Z = 16.2, 8.0, 5.8, 2.9
best = min(range(len(ARC) - 1), key=lambda i: abs((ARC[i][0] + ARC[i + 1][0]) / 2 - LOGO_X))
p, q = ARC[best], ARC[best + 1]
c = Vector(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0))
t = (Vector((q[0], q[1], 0)) - Vector((p[0], p[1], 0))).normalized()
n = t.cross(UP).normalized()
if n.y > 0: n = -n
for k, (off, key) in enumerate(((0.10, 'logo'), (0.06, 'logo_edge'), (0.03, 'logo_edge'))):
    if key == 'logo_edge' and key not in MATS:
        MATS['logo_edge'] = mat('anf_logo_edge', (0.25, 0.25, 0.35), 0.6, tex=MATS['logo'].node_tree.nodes['Image Texture'].image, alpha=True, cull=False)
    o = c + n * off
    q4 = [o - t * LOGO_W / 2 + UP * LOGO_Z, o + t * LOGO_W / 2 + UP * LOGO_Z, o + t * LOGO_W / 2 + UP * (LOGO_Z + LOGO_H), o - t * LOGO_W / 2 + UP * (LOGO_Z + LOGO_H)]
    face(key, q4, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

# --- The letters ANFAPLACE MALL on posts, on the roof's edge ---------------------------------------------------------
FONT = '/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf'
L0, L1 = Vector((-3.0, Y_TOP + 2.6, WALL_H + 0.4)), Vector((9.0, 3.0, WALL_H + 0.4))
LH = 2.15
txt = 'ANFAPLACE MALL'
font = bpy.data.fonts.load(FONT)
cu = bpy.data.curves.new('anf_txt', 'FONT'); cu.body = txt; cu.font = font
cu.size = LH / 0.72; cu.extrude = 0.16; cu.space_character = 1.06
to = bpy.data.objects.new('anf_txt', cu); coll.objects.link(to)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
me_t = bpy.data.meshes.new_from_object(to.evaluated_get(dg))
bpy.data.objects.remove(to)
vs = np.array([v.co[:] for v in me_t.vertices])
w_txt = vs[:, 0].max() - vs[:, 0].min()
dirv = (L1 - L0); Ltot = dirv.length; dirv.normalize()
s_ = LH / (vs[:, 1].max() - vs[:, 1].min())                # (the letters LH tall; their line as long as that makes it)
COND = 0.62                                                 # (the sign's letters: tall and narrow)
Ltot = w_txt * s_ * COND
print('letters line', round(Ltot, 1), 'm')
side = dirv.cross(UP).normalized()                                 # (the letters' face: toward the viewer, -y)
if side.y > 0: side = -side
R3 = Matrix((dirv, -side, UP)).transposed()
for v in me_t.vertices:
    co = Vector(((v.co.x - vs[:, 0].min()) * s_ * COND, v.co.z * s_, v.co.y * s_))      # text x along (condensed), its depth back, its y up
    v.co = L0 + R3 @ Vector((co.x, co.y, co.z - vs[:, 1].min() * s_))
me_t.materials.clear(); me_t.materials.append(MATS['letters'])
let_ob = bpy.data.objects.new('anf_letters', me_t); coll.objects.link(let_ob)
# their posts and braces: two under each letter
xs = []
for k, ch in enumerate(txt):
    if ch == ' ': continue
    f = (k + 0.5) / len(txt)
    base = L0 + dirv * (Ltot * f)
    for d in (-0.3, 0.3):
        p0 = base + dirv * d
        bar('post', Vector((p0.x, p0.y, SLAB_Z1)), Vector((p0.x, p0.y, L0.z + 0.2)), 0.04, 6)
    bar('post', Vector((base.x, base.y, SLAB_Z1)) - side * -0.0 + Vector((0, 0.9, 0)), base + Vector((0, 0, 0.6)), 0.03, 6)
box('post', min(L0.x, L1.x) - 0.5, max(L0.x, L1.x) + 0.5, min(L0.y, L1.y), max(L0.y, L1.y), SLAB_Z1 - 0.01, SLAB_Z1, tile=1.0) if False else None

# --- The crowd barriers: on the roof's edge, and at the bottom right ---------------------------------------------------
def barrier(p, d, L=2.3, H=1.1, mesh_=False, feet=True):
    """A crowd barrier: its tube frame (rounded top corners), bars or a mesh, its feet."""
    d = d.normalized(); n = d.cross(UP).normalized()
    a, b = p, p + d * L
    r = 0.12
    bar('steel', a + UP * 0.12, a + UP * (H - r), 0.025, 8)
    bar('steel', b + UP * 0.12, b + UP * (H - r), 0.025, 8)
    for k in range(5):
        t0, t1 = k / 5 * math.pi / 2, (k + 1) / 5 * math.pi / 2
        bar('steel', a + d * (r - r * math.cos(t0)) + UP * (H - r + r * math.sin(t0)), a + d * (r - r * math.cos(t1)) + UP * (H - r + r * math.sin(t1)), 0.025, 8)
        bar('steel', b - d * (r - r * math.cos(t0)) + UP * (H - r + r * math.sin(t0)), b - d * (r - r * math.cos(t1)) + UP * (H - r + r * math.sin(t1)), 0.025, 8)
    bar('steel', a + d * r + UP * H, b - d * r + UP * H, 0.025, 8)
    bar('steel', a + UP * 0.2, b + UP * 0.2, 0.022, 8)
    if mesh_:
        for k in range(1, 18): bar('steel', a + d * (L * k / 18) + UP * 0.2, a + d * (L * k / 18) + UP * H, 0.008, 4)
        for z in np.linspace(0.35, H - 0.1, 6): bar('steel', a + UP * z, b + UP * z, 0.008, 4)
    else:
        for k in range(1, 15): bar('steel', a + d * (L * k / 15) + UP * 0.2, a + d * (L * k / 15) + UP * (H - 0.06), 0.012, 6)
    if feet:
        for e in (a, b):
            bar('steel', e + UP * 0.12, e + n * 0.45, 0.02, 6); bar('steel', e + UP * 0.12, e - n * 0.25, 0.02, 6)


# on the roof: along the curved wall's top, then by the letters' left
for k in range(len(ARC) // 2, len(ARC) - 1, 3):
    p, q = ARC[k], ARC[min(k + 3, len(ARC) - 1)]
    pa = Vector((p[0], p[1], WALL_H)) + Vector((0, 0.5, 0)); pb = Vector((q[0], q[1], WALL_H)) + Vector((0, 0.5, 0))
    barrier(pa, pb - pa, L=(pb - pa).length - 0.08, H=1.9, mesh_=True)
for k in range(3):
    barrier(Vector((-6.6 + k * 2.4, Y_TOP + 1.3, SLAB_Z1 - 0.3)), Vector((1, 0, 0)), L=2.3, H=1.4, mesh_=True)
# at the bottom right, before the low wall
LW0, LW1 = Vector((7.6, WALL_Y - 1.4, 0)), Vector((22.0, WALL_Y - 1.4, 0))
dl = (LW1 - LW0).normalized()
nb = dl.cross(UP).normalized()
if nb.y > 0: nb = -nb
for k in range(3):
    barrier(LW0 + dl * (0.8 + k * 2.5) + nb * 1.2, dl, L=2.4, H=1.1)

# --- The low stone wall at the bottom right, before the curved wall ------------------------------------------------------
nl = dl.cross(UP).normalized()
if nl.y > 0: nl = -nl
LWH = 0.28 * WALL_H                                          # (0.28 x the wall's height, as in the picture)
q = [LW0, LW1, LW1 + UP * LWH, LW0 + UP * LWH]
face('stone_light', q, want=nl, uvs=[(0, 0), ((LW1 - LW0).length / 1.1, 0), ((LW1 - LW0).length / 1.1, 1), (0, 1)])
face('stone_light', [LW0 + UP * LWH, LW1 + UP * LWH, LW1 - nl * 1.4 + UP * LWH, LW0 - nl * 1.4 + UP * LWH], want=UP, tile=1.4)
face('stone_light', [LW0, LW0 + UP * LWH, LW0 - nl * 1.5 + UP * LWH, LW0 - nl * 1.5], want=-dl, tile=1.4)

# --- The planter on the left: its stone wall (rounded by the stairs), its hedge, its palms ------------------------------------
PH = 1.15                                                             # the wall's height over the street
pts = [(-26.0, -0.4), (-2.2, -0.2)]
for a_ in np.linspace(-math.pi / 2, 0, 7):                           # the corner rounded (r 1.8) toward the stairs
    pts.append((-1.8 + 1.8 * math.cos(a_) - 0.25, 1.6 + 1.8 * math.sin(a_)))
pts += [(-0.25, Y_TOP)]
def wall_top(y_): return PH + max(0.0, y_ - 1.6) / Y_TOP * Z_TOP            # (rising along the stairs)
for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
    pa, pb = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    L = (pb - pa).length
    if L < 1e-3: continue
    n = (pb - pa).cross(UP).normalized()
    if n.dot(Vector((-5, 10, 0)) - pa) > 0: n = -n
    h0, h1 = wall_top(y0), wall_top(y1)
    face('stone', [pa, pb, pb + UP * h1, pa + UP * h0], want=n, uvs=[(0, 0), (L / 1.6, 0), (L / 1.6, h1 / 1.1), (0, h0 / 1.1)])
    face('stone', [pa + UP * h0, pb + UP * h1, pb + UP * h1 - n * 0.35, pa + UP * h0 - n * 0.35], want=UP, tile=1.6)
face('soil', [Vector((-26, -0.05, PH - 0.05)), Vector((-0.6, -0.05, PH - 0.05)), Vector((-0.6, 12, PH - 0.05)), Vector((-26, 12, PH - 0.05))], want=UP, tile=2)
# the clipped hedge along its front: a thick band of leaves
BUSH_DENSITY = 3.0
bush('anfahedge', -26.0, -3.0, 0.15, 1.5, PH, PH + 1.25, r=(0.28, 0.45))
bush('anfahedge', -3.5, -0.8, 0.6, 2.6, PH, PH + 1.0, r=(0.28, 0.45))


def trunk_at(x, y, z0, h, r0=0.22, r1=0.17, seg=12):
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        q = [Vector((x + r0 * math.cos(a0), y + r0 * math.sin(a0), z0)), Vector((x + r0 * math.cos(a1), y + r0 * math.sin(a1), z0)),
             Vector((x + r1 * math.cos(a1), y + r1 * math.sin(a1), z0 + h)), Vector((x + r1 * math.cos(a0), y + r1 * math.sin(a0), z0 + h))]
        face('trunk', q, uvs=[(k / seg * 2, 0), ((k + 1) / seg * 2, 0), ((k + 1) / seg * 2, h / 1.6), (k / seg * 2, h / 1.6)],
             want=Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)))


def date_palm(x, y, z0, h, n=40, L=3.8):
    """A date palm: its trunk, a dense crown of long arching fronds, each a curved
    rachis with its pinnate leaflets in a V on both sides (dark green, 3D)."""
    trunk_at(x, y, z0, h, 0.34, 0.30)
    top = Vector((x, y, z0 + h))
    for k in range(n):
        az = (k * 2.39996) % (2 * math.pi)
        el = RNG.uniform(-0.55, 1.0) if k > 5 else RNG.uniform(1.0, 1.4)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        Lk = L * RNG.uniform(0.8, 1.1)
        droop = 0.9 * (0.4 + 0.6 * max(0.0, math.cos(el)))
        P = lambda f: top + d * Lk * f + Vector((0, 0, -droop * f * f * Lk))
        bar('petiole', P(0), P(0.5), 0.03, 5); bar('petiole', P(0.5), P(1.0), 0.02, 5)
        side = d.cross(UP); side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        for m in range(26):
            f = 0.12 + 0.86 * m / 26
            c = P(f); tdir = (P(min(1, f + 0.02)) - P(max(0, f - 0.02))).normalized()
            up_ = side.cross(tdir).normalized()
            Ll = 0.62 * (1 - 0.6 * f) + 0.1
            for sgn in (-1, 1):
                ldir = (side * sgn * 0.85 + up_ * 0.35 + tdir * 0.25).normalized()
                w = ldir.cross(tdir).normalized() * 0.022
                key = 'leaflet_dark' if (m + k) % 3 else 'leaflet'
                face(key, [c - w, c + w, c + ldir * Ll + w * 0.3, c + ldir * Ll - w * 0.3], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def fan_crown_at(x, y, z0, h, n, size):
    trunk_at(x, y, z0, h, 0.16, 0.13)
    top = Vector((x, y, z0 + h))
    for k in range(n):
        az = 2 * math.pi * k / n + RNG.uniform(-0.15, 0.15)
        el = RNG.uniform(-0.5, 1.2)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        pl = RNG.uniform(0.6, 1.0) * size
        end = top + d * pl
        bar('petiole', top, end, 0.02, 5)
        fan_leaf(end, d, RNG.uniform(0.6, 0.95) * size, RNG.random() < 0.75, 34)


# the date palm, tall, behind; the fan palms (Chamaerops) in clumps over the hedge
date_palm(-8.5, 7.5, PH, 9.0)
for x, y_, h, s in ((-2.6, 3.0, 2.2, 1.3), (-4.2, 2.6, 1.6, 1.2), (-6.0, 4.5, 2.8, 1.4), (-9.5, 4.0, 2.0, 1.3), (-12.5, 5.5, 2.4, 1.3),
                     (-15.0, 4.2, 1.8, 1.2), (-17.5, 6.0, 2.2, 1.2), (-3.4, 6.5, 3.4, 1.5), (-7.0, 7.0, 3.2, 1.4), (-1.6, 4.8, 1.4, 1.1)):
    fan_crown_at(x, y_, PH, h, 22, s)

# --- Bollards and the bin (on the sidewalk before the planter) ------------------------------------------------------------------
def bollard(x, y_):
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        for z0, z1, key in ((0, 0.72, 'black'), (0.72, 0.78, 'band'), (0.78, 0.9, 'black')):
            face(key, [Vector((x + 0.08 * math.cos(a0), y_ + 0.08 * math.sin(a0), z0)), Vector((x + 0.08 * math.cos(a1), y_ + 0.08 * math.sin(a1), z0)),
                       Vector((x + 0.08 * math.cos(a1), y_ + 0.08 * math.sin(a1), z1)), Vector((x + 0.08 * math.cos(a0), y_ + 0.08 * math.sin(a0), z1))],
                 want=Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)))
for x in np.arange(-24.0, -3.0, 1.9): bollard(x, -2.6)
bollard(3.4, -6.5); bollard(10.5, -7.6)
# the bin: a slatted black drum
BX, BY = -7.6, -2.0
for k in range(16):
    a = 2 * math.pi * k / 16
    bar('black', Vector((BX + 0.3 * math.cos(a), BY + 0.3 * math.sin(a), 0.05)), Vector((BX + 0.33 * math.cos(a), BY + 0.33 * math.sin(a), 0.95)), 0.022, 4)
for z in (0.08, 0.5, 0.93):
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        r_ = 0.3 + 0.03 * z
        bar('black', Vector((BX + r_ * math.cos(a0), BY + r_ * math.sin(a0), z)), Vector((BX + r_ * math.cos(a1), BY + r_ * math.sin(a1), z)), 0.015, 4)

# --- The street (for the render only) ---------------------------------------------------------------------------------------------
STREET_KEYS = ('asphalt', 'walk', 'curb', 'zebra')
if STREET:
    MATS['asphalt'] = mat('anf_asphalt', (0.20, 0.20, 0.21), 0.85, tex=load(os.path.abspath('assets/textures/road/asphalt.jpg')))
    MATS['walk'] = mat('anf_walk', (0.22, 0.22, 0.23), 0.85, tex=load(os.path.abspath('assets/textures/road/asphalt.jpg')))
    MATS['curb'] = mat('anf_curb', (0.75, 0.72, 0.66), 0.85)
    MATS['zebra'] = mat('anf_zebra', (0.9, 0.9, 0.88), 0.7)
    face('asphalt', [Vector((-40, -30, -0.15)), Vector((45, -30, -0.15)), Vector((45, -4.2, -0.15)), Vector((-40, -4.2, -0.15))], want=UP, tile=8)
    face('walk', [Vector((-40, -4.2, 0)), Vector((45, -4.2, 0)), Vector((45, 0.0, 0)), Vector((-40, 0.0, 0))], want=UP, tile=8)
    box('curb', -40, 45, -4.35, -4.15, -0.15, 0.02)
    for k in range(7):
        x0 = 1.0 + k * 1.1
        face('zebra', [Vector((x0, -11, -0.14)), Vector((x0 + 0.55, -11, -0.14)), Vector((x0 + 0.55, -5, -0.14)), Vector((x0, -5, -0.14))], want=UP)

# --- Export --------------------------------------------------------------------------------------------------------------------
for key, bm in meshes.items():
    me = bpy.data.meshes.new('anf_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('anf_' + key, me))
street = [o for o in coll.objects if o.name.split('anf_')[-1] in STREET_KEYS]
for o in coll.objects: o.select_set(o not in street)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH' and o not in street), 'faces')

if RENDER:
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    # (solved by least squares from 8 points of the picture: the wall's ends, the logo, the stair's corners, the low wall)
    CAM = json.loads(os.environ.get('ANF_CAM', '{"loc": [6.6131, -18.7297, 2.9715], "euler": [1.6737, -0.0125, 0.0933], "lens": 19.655}'))
    cam.data.lens = CAM.get('lens', 18)
    cam.location = CAM.get('loc', (2.0, -19.0, 2.6))
    target = Vector(CAM.get('target', (6.0, 4.0, 4.6)))
    if 'euler' in CAM: cam.rotation_euler = CAM['euler']            # (solved from points of the picture: tools: solve.py)
    else: cam.rotation_euler = (target - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.shift_y = CAM.get('shift_y', 0.0)
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 3.6; sun.data.angle = 0.03
    sun.data.color = (1.0, 0.86, 0.68)
    # (late afternoon, low, from the left and a little behind the viewer)
    sun.rotation_euler = Vector((0.95, 0.15, -0.38)).to_track_quat('-Z', 'Y').to_euler()     # (from the left, low)
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bgn = world.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1); bgn.inputs['Strength'].default_value = 0.6
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 893
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = -0.35
    sc.render.film_transparent = True              # (on white afterwards, as the picture)
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
