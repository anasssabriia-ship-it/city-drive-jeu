"""The entrance of the Cabestan (Ocean View, since 1920), after the user's
picture tools/reality/sources/cabestan/entrance.jpeg (textures and plant
cards: tools/prep_cabestan_tex.py), at real size:
  - the corten steel gate: two posts and a beam (6.6 m x 3.8 m), the slanted
    engraved plate inside it (the picture's, straightened);
  - the « 100 » sign: a « 1 » and an infinity sign in bronze, on a plate;
  - the crowd barrier, its black cover printed OCEAN VIEW / CABESTAN /
    SINCE 1920, its steel feet;
  - two black planters, a clipped hedge over them;
  - the plants: fan palms (the game's Washingtonia, assets/plants/palm_la.glb),
    bamboo, a banana tree, the ivy wall, the hedge on the left: foliage
    masses with the picture's leaves, its plants cut out as cards on them.
Model coordinates: x along the street (left to right as seen from it), y
back from the curb (Blender), z up; the curb's edge at y = 0.

    blender -b --python tools/build_cabestan.py -- <out.glb> [--render shot.png] [--street]

--render: a picture from the user's viewpoint (Cycles); --street: the road,
curb and sidewalk drawn too (for the render: the game has its own).
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
STREET = '--street' in args or RENDER is not None
TEX = os.path.abspath('assets/cabestan')
RNG = np.random.default_rng(3)
UP = Vector((0, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
# where the pieces built go (tools/build_cabestan_strip.py lays them along the streets)
XF = Matrix.Identity(4)
X = lambda p: XF @ Vector(p)
BUSH_DENSITY = 3.4      # leaf clumps per clump area of a foliage mass's surface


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


# --- Materials ---------------------------------------------------------------------------------
# (the gate's steel: the picture's corten made dark bronze, the user's wish; GATE=corten keeps it)
G_ = os.environ.get('GATE', 'dark')
corten = load(os.path.join(TEX, 'corten.jpg' if G_ == 'corten' else 'gate_dark.jpg'))
MATS['corten'] = mat('cab_corten', (1, 1, 1), 0.7, 0.0, tex=corten)
MATS['panel'] = mat('cab_panel', (1, 1, 1), 0.7, 0.0, tex=load(os.path.join(TEX, 'panel.jpg' if G_ == 'corten' else 'panel_dark.jpg')))
MATS['trunk'] = mat('cab_trunk', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'trunk.jpg')))
MATS['bronze'] = mat('cab_bronze', (0.62, 0.42, 0.22), 0.38, 0.85)
MATS['banner'] = mat('cab_banner', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'banner.jpg')))
MATS['black'] = mat('cab_black', (0.05, 0.05, 0.05), 0.75)
MATS['steel'] = mat('cab_steel', (0.80, 0.81, 0.82), 0.3, 0.9)
MATS['hedge'] = mat('cab_hedge', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'hedge.jpg')))
MATS['ivy'] = mat('cab_ivy', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'ivy.jpg')))
MATS['soil'] = mat('cab_soil', (0.22, 0.17, 0.12), 0.95)
MATS['core'] = mat('cab_core', (0.06, 0.12, 0.05), 0.95)
MATS['bamboo'] = mat('cab_bamboo', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'bamboo.jpg')))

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



# --- The corten gate -------------------------------------------------------------------------------
GX0, GX1, GY, GD, GH, BEAM, POST = 6.0, 12.6, 4.0, 0.42, 4.4, 0.62, 0.4
box('corten', GX0, GX0 + POST, GY, GY + GD, 0, GH - BEAM, tile=1.6)            # left post
box('corten', GX1 - POST, GX1, GY, GY + GD, 0, GH - BEAM, tile=1.6)            # right post
box('corten', GX0 - 0.15, GX1 + 0.15, GY, GY + GD, GH - BEAM, GH, tile=1.6)    # the beam
# the engraved plate: slanted (its top leaning back, its left side forward), as in the picture
PX0, PX1, PZ0, PZ1 = GX0 + POST + 0.12, GX1 - POST - 0.12, 0.15, GH - BEAM - 0.15
lean = lambda x, z: GY + 0.05 + (z - PZ0) * 0.08 + (x - PX0) * 0.03
q = [Vector((PX0, lean(PX0, PZ0), PZ0)), Vector((PX1, lean(PX1, PZ0), PZ0)), Vector((PX1, lean(PX1, PZ1), PZ1)), Vector((PX0, lean(PX0, PZ1), PZ1))]
face('panel', q, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=Vector((0, -1, 0)))
face('corten', [p + Vector((0, 0.03, 0)) for p in q][::-1], tile=1.6, want=Vector((0, 1, 0)))
# a second, narrower plate behind it at the right, turned (the picture's right edge)
box('corten', PX1 - 0.9, PX1, GY + 0.25, GY + 0.28, PZ0, PZ1 - 0.2, tile=1.6, rot=0.35)

# --- The « 100 » sign: a « 1 » and an infinity sign, bronze, on a plate ------------------------------
SX, SY, SH, SD = 0.45, 2.95, 1.32, 0.17
box('bronze', SX, SX + 2.45, SY - 0.12, SY + SD + 0.14, 0, 0.11, tile=0.5)
Z0 = 0.11
one = [(SX + 0.33, Z0), (SX + 0.53, Z0), (SX + 0.53, Z0 + SH), (SX + 0.36, Z0 + SH), (SX + 0.17, Z0 + SH - 0.2), (SX + 0.21, Z0 + SH - 0.27), (SX + 0.33, Z0 + SH - 0.17)]
extrude('bronze', one, SY, SD)
# infinity: Bernoulli's lemniscate stretched to tall loops
CX, CZ, A_, KH = SX + 1.55, Z0 + SH / 2, 0.86, 2.35
pts = []
for t in np.linspace(0, 2 * math.pi, 140, endpoint=False):
    d = 1 + math.sin(t) ** 2
    pts.append((CX + A_ * math.cos(t) / d, CZ + KH * A_ * math.sin(t) * math.cos(t) / d))
zs = [p[1] for p in pts]; k = (SH - 0.12) / (max(zs) - min(zs))
pts = [(x, CZ + (z - CZ) * k) for x, z in pts]
ribbon('bronze', pts, 0.12, SY, SD)

# --- The crowd barrier ----------------------------------------------------------------------------------
BX0, BX1, BY, BROT = 4.25, 6.55, 2.35, -0.08
about = ((BX0 + BX1) / 2, BY, 0)
box('banner', BX0, BX1, BY - 0.03, BY + 0.03, 0.17, 1.12, rot=BROT, about=about)
MATS['banner'].node_tree.nodes['Image Texture'].extension = 'EXTEND'
R = Matrix.Rotation(BROT, 4, 'Z'); C = Vector(about)
P = lambda x, y, z: C + R @ (Vector((x, y, z)) - Vector((C.x, C.y, 0)))
for xe in (BX0 + 0.03, BX1 - 0.03):
    bar('steel', P(xe, BY, 0.05), P(xe, BY, 1.13), 0.022)
    # the flat foot: a bent tube across, on the ground
    for yy in (-0.32, 0.32):
        bar('steel', P(xe, BY, 0.05), P(xe, BY + yy, 0.03), 0.02)
    bar('steel', P(xe, BY - 0.32, 0.03), P(xe, BY + 0.32, 0.03), 0.02)
bar('steel', P(BX0 + 0.03, BY, 1.13), P(BX1 - 0.03, BY, 1.13), 0.022)
bar('steel', P(BX0 + 0.03, BY, 0.17), P(BX1 - 0.03, BY, 0.17), 0.018)
# its cover's UVs: the picture's front on the street side only
bmB = bm_of('banner'); lay = bmB.loops.layers.uv.verify()
for f in bmB.faces:
    f.normal_update(); n = R.inverted() @ f.normal
    for l in f.loops:
        p = R.inverted() @ (l.vert.co - C) + C
        if n.y < -0.5: l[lay].uv = ((p.x - BX0) / (BX1 - BX0), (p.z - 0.17) / 0.95)
        elif n.y > 0.5: l[lay].uv = ((BX1 - p.x) / (BX1 - BX0), (p.z - 0.17) / 0.95)
        else: l[lay].uv = (0.03, 0.5)

# --- The planters and their hedge -------------------------------------------------------------------------
for x0, x1 in ((6.1, 8.35), (8.45, 10.75)):
    box('black', x0, x1, 2.75, 3.6, 0, 0.95, tile=1.0)
    box('soil', x0 + 0.05, x1 - 0.05, 2.8, 3.55, 0.9, 0.92)
bush('hedge', 5.8, 11.0, 2.62, 3.7, 0.9, 1.5, r=(0.25, 0.4), tile=1.4)
bush('hedge', 10.6, 12.0, 2.8, 3.9, 0.0, 1.3, r=(0.3, 0.5), tile=1.4)

# --- The plants --------------------------------------------------------------------------------------------
# the hedge on the left and the ivy wall on the right: foliage masses
bush('ivy', -4.6, 0.25, 2.8, 4.6, 0, 3.4, r=(0.45, 0.8), tile=1.3)
bush('ivy', -3.5, 2.5, 4.4, 5.8, 1.0, 5.2, r=(0.5, 0.9), tile=1.3)                   # behind the palms
bush('ivy', 11.4, 15.2, 2.65, 4.9, 0, 6.8, r=(0.5, 0.9), tile=1.3)
bush('bamboo', 3.2, 6.3, 3.6, 5.2, 1.4, 6.6, r=(0.45, 0.8), tile=1.3, crown=True)     # the bamboo's leaves
bush('ivy', 6.5, 11.8, 4.7, 6.4, 3.2, 5.0, r=(0.5, 0.85), tile=1.3)                  # behind the gate
trunk(0.35, 3.75, 3.5)
trunk(2.85, 3.85, 3.8)
fan_crown(0.35, 3.75, 3.5, 26, 1.3)
fan_crown(2.85, 3.85, 3.8, 28, 1.4)
trunk(13.6, 5.2, 6.4, 0.22, 0.18)
fan_crown(13.6, 5.2, 6.4, 26, 1.6)                                          # (over the ivy, the picture's top right)
# the bamboo: its culms, their leaves in clumps up high
for k in range(34):
    x, y = RNG.uniform(3.4, 6.0), RNG.uniform(3.45, 4.6)
    h = RNG.uniform(4.6, 6.6)
    lean = Vector((RNG.uniform(-0.25, 0.25), RNG.uniform(-0.2, 0.1), 0))
    bar('culm', Vector((x, y, 0)), Vector((x, y, h)) + lean, RNG.uniform(0.014, 0.024), 6)
# traveller's palms behind the gate, above its beam
ravenala(8.6, 5.2, 0.0, 4.6, 11, 0.1)
ravenala(10.4, 5.6, 0.0, 4.0, 9, -0.2)
ravenala(7.2, 5.8, 0.0, 3.6, 8, 0.4)

# --- The street (for the render only) ------------------------------------------------------------------
if STREET:
    MATS['asphalt'] = mat('cab_asphalt', (1, 1, 1), 0.85, tex=load(os.path.abspath('assets/textures/road/asphalt.jpg')))
    MATS['pave'] = mat('cab_pave', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'sidewalk.jpg')))
    MATS['curb'] = mat('cab_curb', (0.75, 0.75, 0.73), 0.85, tex=load(os.path.abspath('assets/textures/sidewalk/curb_grey.jpg')))
    MATS['grass'] = mat('cab_grass', (1, 1, 1), 0.95, tex=load(os.path.abspath('assets/textures/road/grass.jpg')))
    MATS['line'] = mat('cab_line', (0.92, 0.92, 0.9), 0.7)
    face('asphalt', [Vector((-12, -7, 0)), Vector((22, -7, 0)), Vector((22, 0, 0)), Vector((-12, 0, 0))], tile=8.0, want=UP)
    face('line', [Vector((-12, -0.55, 0.005)), Vector((22, -0.55, 0.005)), Vector((22, -0.4, 0.005)), Vector((-12, -0.4, 0.005))], want=UP)
    box('curb', -12, 22, 0, 0.18, 0, 0.15, tile=1.0)
    face('pave', [Vector((-12, 0.18, 0.15)), Vector((22, 0.18, 0.15)), Vector((22, 2.62, 0.15)), Vector((-12, 2.62, 0.15))], tile=3.0, want=UP)
    face('grass', [Vector((-12, 2.62, 0.16)), Vector((22, 2.62, 0.16)), Vector((22, 7, 0.16)), Vector((-12, 7, 0.16))], tile=4.0, want=UP)

# --- Objects ------------------------------------------------------------------------------------------------
for key, bm in meshes.items():
    me = bpy.data.meshes.new('cab_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('cab_' + key, me))
street_objs = [o for o in coll.objects if o.name.split('cab_')[-1] in ('asphalt', 'line', 'curb', 'pave', 'grass')]
for o in coll.objects: o.select_set(o not in street_objs)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH' and o not in street_objs), 'faces')

# --- Its collision stand-in (<out>.collision.glb, src/city.js): boxes for the solid parts and the
# foliage masses (the leaf cards would make a cage of thin walls)
COLL = [(GX0, GX0 + POST, GY, GY + GD, 0, GH), (GX1 - POST, GX1, GY, GY + GD, 0, GH), (PX0, PX1, GY, GY + 0.35, 0, GH - BEAM),
        (SX, SX + 2.45, SY - 0.12, SY + SD + 0.14, 0, SH + 0.11), (BX0, BX1, BY - 0.35, BY + 0.35, 0, 1.13),
        (6.1, 10.75, 2.75, 3.6, 0, 1.6), (-4.6, 0.25, 2.8, 4.6, 0, 3.4), (11.4, 15.2, 2.65, 4.9, 0, 6.8),
        (3.2, 6.3, 3.6, 5.2, 0, 6.6), (0.15, 0.55, 3.55, 3.95, 0, 3.5), (2.65, 3.05, 3.65, 4.05, 0, 3.8), (-3.5, 2.5, 4.4, 5.8, 0, 5.2)]
for o in coll.objects: o.select_set(False)
cbm = bmesh.new()
for x0, x1, y0, y1, z0, z1 in COLL:
    r = bmesh.ops.create_cube(cbm, size=1.0)
    bmesh.ops.scale(cbm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=r['verts'])
    bmesh.ops.translate(cbm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=r['verts'])
cme = bpy.data.meshes.new('cab_collision'); cbm.to_mesh(cme); cbm.free()
cob = bpy.data.objects.new('cab_collision', cme); coll.objects.link(cob); cob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.splitext(out)[0] + '.collision.glb', export_format='GLB', use_selection=True)
bpy.data.objects.remove(cob)

# --- The render, from the user's viewpoint ---------------------------------------------------------------------
if RENDER:
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    cam.data.lens = 22
    cam.location = (10.6, -2.9, 1.45)
    target = Vector((4.4, 3.1, 2.55))
    if os.environ.get('CAB_CLOSE'):                                 # (a close look at the fan palms)
        cam.data.lens = 35; cam.location = (4.5, -2.5, 2.4); target = Vector((1.6, 3.6, 3.9))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 3.2; sun.data.angle = 0.05
    # (the picture's light: from the front left, high: shadows behind the planters' hedge)
    sun.rotation_euler = Vector((0.45, 1.0, -1.25)).to_track_quat('-Z', 'Y').to_euler()
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bgn = world.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (0.92, 0.94, 0.97, 1); bgn.inputs['Strength'].default_value = 1.0
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 160; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1195
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
