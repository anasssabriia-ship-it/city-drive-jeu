"""Villa Haris, after the user's picture tools/reality/sources/models6/villa_haris.jpeg
(textures: tools/prep_villa_haris_tex.py; camera and the left face's angle:
tools/solve_villa_haris_camera.py -> tools/villa_haris_cam.json), at real size:
  - the main front (15.2 m, 8.6 m to its cornice): four stone piers, three big
    segmental arches (imposts 6.1 m, crowns 7.3 m) with their archivolts and
    keystones; in them the frosted glazing, the lit bronze arabesque panels,
    the iron frieze, the dark glazing; at ground level the iron gate, the
    arched entrance with its steps and iron canopy, the glass doors; lower
    stone pilasters in front of the piers;
  - the left face (the picture's corner is obtuse, ~148 deg): a projecting
    bay with one arch (its glazing and frieze high up), quoins, and the long
    plain ochre wall beyond it;
  - the cornice round the top, the roof terrace: glass balustrade, folded
    parasols, the tension sail on its posts, a small roof block;
  - the hanging signs on scroll brackets (« Villa Haris », a blank one);
  - in front of the left face: the tall white wall, its iron fence panels,
    white piers, the recessed panel with the electrical box; the duct on the
    wall; the white wall stub at the right end.
Model coordinates: x along the main front (from its left corner), y back from
it, z up; ground at z = 0.

    blender -b --python tools/build_villa_haris.py -- <out.glb> [--render shot.png]
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models6/villa_haris')
CAM = json.load(open('tools/villa_haris_cam.json'))
UP = Vector((0, 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
HT, LB = CAM['HT'], CAM['LB']
AA = CAM['a']


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True, blend=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.2
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    if blend is not None:
        b.inputs['Alpha'].default_value = blend; m.blend_method = 'BLEND'
    return m


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    at = dict(zip(vs, uvs))
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    for l in f.loops: l[lay].uv = at[l.vert]
    return f


class Frame:
    """A face's frame: P(s, d, z) = O + U s + N d + z (N: into the building)."""
    def __init__(self, O, U, N):
        self.O, self.U, self.N = Vector(O), Vector(U).normalized(), Vector(N).normalized()

    def P(self, s, d, z):
        return self.O + self.U * s + self.N * d + Vector((0, 0, z))


FB = Frame((0, 0, 0), (1, 0, 0), (0, 1, 0))
FA = Frame((0, 0, 0), (-math.cos(AA), math.sin(AA), 0), (math.sin(AA), math.cos(AA), 0))
# (FA: s from the corner to the left along the left face; its N points into the building)

TILES = {'stucco': (3.5, 3.5), 'stone': (0.9, 2.7), 'trim': (1.2, 1.2), 'white': (2.0, 2.0), 'wall_in': (2.0, 2.0)}


def lface(F, key, loc, want_local=None, uvs=None):
    """A face from local (s, d, z) points, its UVs from local coordinates."""
    pts = [F.P(*p) for p in loc]
    if uvs is None:
        tu, tv = TILES.get(key, (1.0, 1.0))
        ss = [p[0] for p in loc]; ds = [p[1] for p in loc]; zs = [p[2] for p in loc]
        span = lambda v: max(v) - min(v)
        if span(zs) < 1e-6: uvs = [(p[0] / tu, p[1] / tv) for p in loc]
        elif span(ds) >= span(ss): uvs = [(p[1] / tu, p[2] / tv) for p in loc]
        else: uvs = [(p[0] / tu, p[2] / tv) for p in loc]
    want = None
    if want_local is not None:
        w = Vector(want_local); want = F.U * w.x + F.N * w.y + Vector((0, 0, w.z))
    return face(key, pts, uvs, want)


def lbox(F, key, s0, s1, d0, d1, z0, z1, skip=()):
    c = Vector(((s0 + s1) / 2, (d0 + d1) / 2, (z0 + z1) / 2))
    v = [(s, d, z) for z in (z0, z1) for d in (d0, d1) for s in (s0, s1)]
    names = ('bottom', 'top', 'front', 'back', 'left', 'right')
    for nm, f in zip(names, ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))):
        if nm in skip: continue
        q = [v[i] for i in f]
        m = Vector(tuple(sum(p[k] for p in q) / 4 for k in range(3))) - c
        lface(F, key, q, (m.x, m.y, m.z))


def tex_quad(F, key, s0, s1, d, z0, z1):
    """A picture texture on an upright quad, facing out (toward -d)."""
    lface(F, key, [(s0, d, z0), (s1, d, z0), (s1, d, z1), (s0, d, z1)], (0, -1, 0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def arc_pts(c, span, spring, crown, n=64):
    """A segmental arch's intrados: (s, z) points from left to right."""
    h = crown - spring; R = (span * span / 4 + h * h) / (2 * h); zc = crown - R
    a0 = math.asin(span / 2 / R)
    return [(c + R * math.sin(-a0 + 2 * a0 * i / n), zc + R * math.cos(-a0 + 2 * a0 * i / n)) for i in range(n + 1)], R, zc


def rusticated(F, s0, s1, z0, z1, course=0.42, gap=0.035):
    """A stone pier of courses: a core, each course a block a little proud of it."""
    lbox(F, 'stone', s0 + 0.03, s1 - 0.03, 0.0, 0.6, z0, z1, skip=('back',))
    for k, z in enumerate(np.arange(z0, z1 - 0.05, course)):
        zt = min(z + course - gap, z1)
        inset = 0.0 if k % 2 == 0 else 0.04
        if k % 2 == 0:
            cbox(F, 'stone', s0 + inset, s1 - inset, -0.06, 0.0, z + gap / 2, zt)
        else:
            m_ = s0 + (s1 - s0) * (0.38 if k % 4 == 1 else 0.62)
            cbox(F, 'stone', s0 + inset, m_ - gap / 2, -0.06, 0.0, z + gap / 2, zt)
            cbox(F, 'stone', m_ + gap / 2, s1 - inset, -0.06, 0.0, z + gap / 2, zt)


def cbox(F, key, s0, s1, d0, d1, z0, z1, ch=0.025):
    """A block with chamfered front edges (rusticated stone): front, four chamfers, four sides."""
    a, b, c_, e = s0 + ch, s1 - ch, z0 + ch, z1 - ch
    lface(F, key, [(a, d0, c_), (b, d0, c_), (b, d0, e), (a, d0, e)], (0, -1, 0))
    for q, w in (([(s0, d0 + ch, z0), (s1, d0 + ch, z0), (b, d0, c_), (a, d0, c_)], (0, -1, -1)),
                 ([(a, d0, e), (b, d0, e), (s1, d0 + ch, z1), (s0, d0 + ch, z1)], (0, -1, 1)),
                 ([(s0, d0 + ch, z0), (a, d0, c_), (a, d0, e), (s0, d0 + ch, z1)], (-1, -1, 0)),
                 ([(b, d0, c_), (s1, d0 + ch, z0), (s1, d0 + ch, z1), (b, d0, e)], (1, -1, 0))):
        lface(F, key, q, w)
    for q, w in (([(s0, d1, z0), (s1, d1, z0), (s1, d0 + ch, z0), (s0, d0 + ch, z0)], (0, 0, -1)),
                 ([(s0, d0 + ch, z1), (s1, d0 + ch, z1), (s1, d1, z1), (s0, d1, z1)], (0, 0, 1)),
                 ([(s0, d1, z0), (s0, d0 + ch, z0), (s0, d0 + ch, z1), (s0, d1, z1)], (-1, 0, 0)),
                 ([(s1, d0 + ch, z0), (s1, d1, z0), (s1, d1, z1), (s1, d0 + ch, z1)], (1, 0, 0))):
        lface(F, key, q, w)


def capital(F, s0, s1, z):
    """A stepped impost capital: astragal, neck, echinus steps, abacus."""
    for o, za, zb in ((0.03, z - 0.32, z - 0.27), (0.0, z - 0.27, z - 0.2), (0.06, z - 0.2, z - 0.14), (0.11, z - 0.14, z - 0.08),
                      (0.16, z - 0.08, z - 0.02), (0.21, z - 0.02, z + 0.08), (0.17, z + 0.08, z + 0.13)):
        lbox(F, 'trim', s0 - o, s1 + o, -0.06 - o, 0.6, za, zb, skip=('back',))


def voussoirs(F, pts, c, zc, depth=0.24, proud=0.04, gap=0.012):
    """The archivolt as voussoirs (one per two arc steps), a fillet outside them."""
    for i in range(0, len(pts) - 2, 2):
        (sa, za), (sb, zb) = pts[i], pts[i + 2]
        na = Vector((sa - c, 0, za - zc)).normalized(); nb = Vector((sb - c, 0, zb - zc)).normalized()
        ta = Vector((sb - sa, 0, zb - za)).normalized()
        A0, B0 = Vector((sa, -proud, za)) + ta * gap, Vector((sb, -proud, zb)) - ta * gap
        A1, B1 = A0 + na * depth, B0 + nb * depth
        lface(F, 'trim', [A0, B0, B1, A1], (0, -1, 0))
        lface(F, 'trim', [A1, B1, B1 + Vector((0, proud, 0)), A1 + Vector((0, proud, 0))], (na.x, 0, na.z))
        lface(F, 'trim', [A0, A1, A1 + Vector((0, proud, 0)), A0 + Vector((0, proud, 0))], (-ta.x, 0, -ta.z))
        lface(F, 'trim', [B1, B0, B0 + Vector((0, proud, 0)), B1 + Vector((0, proud, 0))], (ta.x, 0, ta.z))
        lface(F, 'trim', [A0, B0, B0 + Vector((0, proud, 0)), A0 + Vector((0, proud, 0))], (-na.x, 0, -na.z))
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        na = Vector((sa - c, 0, za - zc)).normalized(); nb = Vector((sb - c, 0, zb - zc)).normalized()
        A0, B0 = Vector((sa, -0.05, za)) + na * depth, Vector((sb, -0.05, zb)) + nb * depth
        lface(F, 'trim', [A0, B0, B0 + nb * 0.08, A0 + na * 0.08], (0, -1, 0))


def rod(key, a, b, r=0.02, seg=10):
    a, b = Vector(a), Vector(b)
    ax = (b - a); L = ax.length
    if L < 1e-6: return
    ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    ring = lambda c_: [c_ + (side * math.cos(2 * math.pi * i / seg) + up * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r0, r1 = ring(a), ring(b)
    for i in range(seg):
        j = (i + 1) % seg
        face(key, [r0[i], r0[j], r1[j], r1[i]], [(0, 0)] * 4, want=(r0[i] + r0[j]) / 2 - a)


def fence_panel(F, sa, sb, d, z0, z1):
    """The low wall's iron panel: a frame, uprights at its ends, a circle and an X (the picture's)."""
    P = lambda s_, z_: F.P(s_, d, z_)
    for z_ in (z0 + 0.05, z1 - 0.05):
        rod('iron', P(sa, z_), P(sb, z_), 0.025)
    for s_ in (sa, sa + 0.1, sb - 0.1, sb):
        rod('iron', P(s_, z0), P(s_, z1), 0.025)
    cs, cz, r = (sa + sb) / 2, (z0 + z1) / 2, (z1 - z0) * 0.3
    for k in range(48):
        a0, a1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
        rod('iron', P(cs + r * math.cos(a0), cz + r * math.sin(a0)), P(cs + r * math.cos(a1), cz + r * math.sin(a1)), 0.018, 6)
    for (s1_, z1_), (s2_, z2_) in (((sa + 0.1, z0 + 0.05), (sb - 0.1, z1 - 0.05)), ((sa + 0.1, z1 - 0.05), (sb - 0.1, z0 + 0.05))):
        rod('iron', P(s1_, z1_), P(s2_, z2_), 0.02)
    rod('iron', P(cs, z0), P(cs, z1), 0.022)
    rod('iron', P(sa + 0.1, cz), P(sb - 0.1, cz), 0.02)


def scroll_grille(F, s0, s1, d, z0, z1, pitch=0.24):
    """A wrought-iron grille: a frame, upright bars, rows of C-scrolls between them."""
    P = lambda s_, z_: F.P(s_, d, z_)
    for z_ in (z0 + 0.04, z1 - 0.04, (z0 + z1) / 2):
        rod('iron', P(s0, z_), P(s1, z_), 0.03)
    n = max(2, int((s1 - s0) / pitch))
    for k in range(n + 1):
        s_ = s0 + (s1 - s0) * k / n
        rod('iron', P(s_, z0), P(s_, z1), 0.02, 8)
    rows = max(2, int((z1 - z0) / 0.45))
    for k in range(n):
        cs = s0 + (s1 - s0) * (k + 0.5) / n; r = (s1 - s0) / n * 0.42
        for j in range(rows):
            cz = z0 + (z1 - z0) * (j + 0.5) / rows
            for h in (-1, 1):
                pts = [P(cs + h * r * 0.6 * math.cos(math.pi * t / 12), cz + h * r * 1.1 * math.sin(math.pi * t / 12) + h * r * 0.4)
                       for t in range(13)]
                for p_, q_ in zip(pts, pts[1:]):
                    rod('iron', p_, q_, 0.012, 6)


def mullions(F, s0, s1, d, z0, z1, n=3):
    """Window frames in a glazed opening: vertical bars and a transom."""
    for k in range(1, n):
        s_ = s0 + (s1 - s0) * k / n
        lbox(F, 'iron', s_ - 0.03, s_ + 0.03, d - 0.05, d, z0, z1, skip=('back',))
    lbox(F, 'iron', s0, s1, d - 0.05, d, z0 + 0.0, z0 + 0.06, skip=('back',))


# --- Materials ---------------------------------------------------------------------------------------
for k, fn in (('stucco', 'stucco.jpg'), ('stone', 'stone.jpg'), ('glass_dark', 'glass_dark.jpg'), ('frieze', 'frieze.jpg'),
              ('bronze', 'bronze.jpg'), ('pale', 'pale.jpg'), ('gate', 'gate.jpg'), ('doors', 'doors.jpg'), ('sign', 'sign.jpg')):
    MATS[k] = mat('vh_' + k, (1, 1, 1), 0.85 if k in ('stucco', 'stone') else 0.4, tex=load(os.path.join(TEX, fn)))
MATS['trim'] = mat('vh_trim', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'trim.jpg')))
MATS['fence'] = mat('vh_fence', (1, 1, 1), 0.5, 0.5, tex=load(os.path.join(TEX, 'fence.png')), alpha=True, cull=False)
MATS['white'] = mat('vh_white', (0.50, 0.51, 0.54), 0.85)
MATS['wall_in'] = mat('vh_wall_in', (0.07, 0.06, 0.05), 0.9)
MATS['iron'] = mat('vh_iron', (0.06, 0.05, 0.045), 0.5, 0.6, cull=False)
MATS['glassrail'] = mat('vh_glassrail', (0.62, 0.70, 0.70), 0.05, blend=0.35, cull=False)
MATS['cloth'] = mat('vh_cloth', (0.86, 0.85, 0.82), 0.9, cull=False)
MATS['sail'] = mat('vh_sail', (0.92, 0.89, 0.82), 0.9, cull=False, blend=0.7)
_b = MATS['sail'].node_tree.nodes['Principled BSDF']
_b.inputs['Emission Color'].default_value = (0.86, 0.83, 0.76, 1); _b.inputs['Emission Strength'].default_value = 0.45
MATS['fringe'] = mat('vh_fringe', (1, 1, 1), 0.5, 0.5, tex=load(os.path.join(TEX, 'fringe.png')), alpha=True, cull=False)
MATS['metal'] = mat('vh_metal', (0.55, 0.56, 0.57), 0.3, 0.9)
MATS['box'] = mat('vh_box', (0.62, 0.62, 0.60), 0.6)
MATS['duct'] = mat('vh_duct', (0.17, 0.16, 0.14), 0.6)

IMP, CROWN, CORN0 = 6.1, 7.3, 7.7          # imposts, arch crowns, cornice bottom
# --- The main front: piers, arches and what is in them -----------------------------------------------------
PIERS = [(0.0, 1.3), (4.9, 5.9), (9.5, 10.5), (14.1, LB)]
BAYS = [(1.3, 4.9, 'gate'), (5.9, 9.5, 'entry'), (10.5, 14.1, 'doors')]
for s0, s1 in PIERS:
    rusticated(FB, s0, s1, 3.45, IMP - 0.32)
    lbox(FB, 'stone', s0, s1, -0.05, 0.6, 0, 3.45, skip=('back',))
    capital(FB, s0, s1, IMP)
    # lower pilaster in front, its cap
    w_ = min(0.75, (s1 - s0) * 0.7); m_ = (s0 + s1) / 2
    rusticated(Frame(FB.P(0, -0.25, 0), FB.U, FB.N), m_ - w_ / 2, m_ + w_ / 2, 0, 3.0, course=0.38)
    capital(Frame(FB.P(0, -0.25, 0), FB.U, FB.N), m_ - w_ / 2, m_ + w_ / 2, 3.32)

for s0, s1, kind in BAYS:
    span = s1 - s0; c = (s0 + s1) / 2
    pts, R, zc = arc_pts(c, span, IMP, CROWN)
    # the spandrels over the arch, up to the cornice (wall face at d = 0)
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        lface(FB, 'stucco', [(sa, 0, za), (sb, 0, zb), (sb, 0, CORN0), (sa, 0, CORN0)], (0, -1, 0))
    # the archivolt (a moulded band round the arch) and its keystone
    voussoirs(FB, pts, c, zc)
    lbox(FB, 'trim', c - 0.22, c + 0.22, -0.18, 0.0, CROWN - 0.05, CROWN + 0.42)
    # the soffit of the arch (0 .. 0.45 deep)
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        lface(FB, 'stucco', [(sa, 0, za), (sb, 0, zb), (sb, 0.45, zb), (sa, 0.45, za)], (0, 0, -1))
    # in the opening (set back 0.45): what the picture shows, bottom to top
    D = 0.45

    def band(key, z0, z1, d=D):
        tex_quad(FB, key, s0, s1, d, z0, z1)

    if kind == 'entry':
        # ground floor: a wall with the arched doorway, its steps; the canopy; the loggia above
        dw0, dw1, spring = c - 1.0, c + 1.0, 2.3
        door = [(dw0, 0)] + [(c - math.cos(math.pi * i / 12), spring + math.sin(math.pi * i / 12)) for i in range(13)] + [(dw1, 0)]
        lface(FB, 'stucco', [(s0, D, 0), (dw0, D, 0), (dw0, D, spring), (s0, D, spring)], (0, -1, 0))
        lface(FB, 'stucco', [(dw1, D, 0), (s1, D, 0), (s1, D, spring), (dw1, D, spring)], (0, -1, 0))
        for (sa, za), (sb, zb) in zip(door[1:-1], door[2:-1] + [door[-2]]):
            if sa == sb: continue
            lface(FB, 'stucco', [(sa, D, za), (sb, D, zb), (sb, D, 3.9), (sa, D, 3.9)], (0, -1, 0))
        lface(FB, 'stucco', [(s0, D, spring), (dw0, D, spring), (dw0, D, 3.9), (s0, D, 3.9)], (0, -1, 0))
        lface(FB, 'stucco', [(dw1, D, spring), (s1, D, spring), (s1, D, 3.9), (dw1, D, 3.9)], (0, -1, 0))
        # its reveal and the dark hall inside
        for (sa, za), (sb, zb) in zip(door[:-1], door[1:]):
            lface(FB, 'stone', [(sa, D, za), (sb, D, zb), (sb, D + 1.6, zb), (sa, D + 1.6, za)], (c - (sa + sb) / 2, 0, 0))
        lface(FB, 'wall_in', [(dw0, D + 1.6, 0), (dw1, D + 1.6, 0), (dw1, D + 1.6, spring + 1.0), (dw0, D + 1.6, spring + 1.0)], (0, -1, 0))
        for k in range(3):                                                   # the steps, out to the pavement
            lbox(FB, 'trim', dw0 - 0.3 + 0.1 * k, dw1 + 0.3 - 0.1 * k, D + 0.6 - 0.35 * (3 - k), D + 1.6, 0, 0.16 * (k + 1))
        # the iron canopy over it, on brackets
        lbox(FB, 'iron', c - 1.7, c + 1.7, -1.5, D, 3.42, 3.5)
        tex_quad(FB, 'bronze', c - 1.7, c + 1.7, -1.5, 3.15, 3.5)
        for sb_ in (c - 1.5, c + 1.5):
            p0_, p1_ = FB.P(sb_, D, 2.5), FB.P(sb_, -1.4, 3.42)
            dv = (p1_ - p0_).normalized(); sd = UP.cross(dv).normalized()
            face('iron', [p0_ - sd * 0.03, p1_ - sd * 0.03, p1_ + sd * 0.03, p0_ + sd * 0.03], [(0, 0)] * 4)
        tex_quad(FB, 'fringe', c - 1.7, c + 1.7, -1.52, 2.95, 3.42)
        lface(FB, 'fringe', [(c - 1.7, -1.5, 2.95), (c - 1.7, D, 2.95), (c - 1.7, D, 3.42), (c - 1.7, -1.5, 3.42)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        lface(FB, 'fringe', [(c + 1.7, D, 2.95), (c + 1.7, -1.5, 2.95), (c + 1.7, -1.5, 3.42), (c + 1.7, D, 3.42)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # the loggia: its frieze, a glass balustrade, the dark room behind
        band('bronze', 3.9, 4.6)
        lface(FB, 'wall_in', [(s0, D + 1.2, 4.6), (s1, D + 1.2, 4.6), (s1, D + 1.2, CROWN), (s0, D + 1.2, CROWN)], (0, -1, 0))
        lface(FB, 'stucco', [(s0, D, 4.6), (s0, D + 1.2, 4.6), (s0, D + 1.2, CROWN), (s0, D, CROWN)], (1, 0, 0))
        lface(FB, 'stucco', [(s1, D + 1.2, 4.6), (s1, D, 4.6), (s1, D, CROWN), (s1, D + 1.2, CROWN)], (-1, 0, 0))
        lface(FB, 'stucco', [(s0, D, 4.6), (s1, D, 4.6), (s1, D + 1.2, 4.6), (s0, D + 1.2, 4.6)], (0, 0, 1))
        tex_quad(FB, 'glassrail', s0, s1, D - 0.05, 4.6, 5.25)
        lbox(FB, 'iron', s0, s1, D - 0.08, D - 0.02, 5.25, 5.3)
    else:
        if kind == 'gate':
            band('pale', 2.85, 3.9)
            lbox(FB, 'iron', s0, s1, D - 0.3, D - 0.2, 2.85, 2.95)
            tex_quad(FB, 'gate', s0 + 0.05, s1 - 0.05, D - 0.25, 0, 2.85)
            scroll_grille(FB, s0 + 0.05, s1 - 0.05, D - 0.28, 0.05, 2.8)
            lface(FB, 'wall_in', [(s0, D + 0.5, 0), (s1, D + 0.5, 0), (s1, D + 0.5, 2.85), (s0, D + 0.5, 2.85)], (0, -1, 0))
        else:
            band('pale', 0, 3.9)
            dd0, dd1 = c - 0.55, c + 0.95
            tex_quad(FB, 'doors', dd0, dd1, D - 0.04, 0, 2.6)
        band('bronze', 3.9, 5.0)
        band('frieze', 5.0, 5.6)
    # the dark glazing up to the arch (fan under the arc)
    zg = 5.6 if kind != 'entry' else CROWN
    if kind != 'entry':
        mullions(FB, s0, s1, D - 0.01, zg, CROWN - 0.3)
        lface(FB, 'glass_dark', [(s0, D, zg), (s1, D, zg), (s1, D, IMP), (s0, D, IMP)], (0, -1, 0),
              uvs=[(0, 0), (1, 0), (1, 0.6), (0, 0.6)])
        for (sa, za), (sb, zb) in zip(pts, pts[1:]):
            v = lambda z: 0.6 + 0.4 * (z - IMP) / (CROWN - IMP)
            ua, ub = (sa - s0) / span, (sb - s0) / span
            lface(FB, 'glass_dark', [(sa, D, IMP), (sb, D, IMP), (sb, D, zb), (sa, D, za)], (0, -1, 0),
                  uvs=[(ua, 0.6), (ub, 0.6), (ub, v(zb)), (ua, v(za))])
    else:
        for (sa, za), (sb, zb) in zip(pts, pts[1:]):
            lface(FB, 'wall_in', [(sa, D, IMP), (sb, D, IMP), (sb, D, zb), (sa, D, za)], (0, -1, 0))
        lface(FB, 'wall_in', [(s0, D, 5.3), (s1, D, 5.3), (s1, D, IMP), (s0, D, IMP)], (0, -1, 0))
    # the bay's sides (the piers' inner faces cover them); the floor band at the bottom of the opening
    lbox(FB, 'trim', s0, s1, -0.02, D, 3.85, 3.92) if kind != 'entry' else None

# the wall over the piers between the impost caps and the cornice (the piers' tops)
for s0, s1 in PIERS:
    lface(FB, 'stucco', [(s0, 0, IMP + 0.12), (s1, 0, IMP + 0.12), (s1, 0, CORN0), (s0, 0, CORN0)], (0, -1, 0))
# the end's return (the right end face, back)
lface(FB, 'stucco', [(LB, 0, 0), (LB, 9, 0), (LB, 9, HT), (LB, 0, HT)], (1, 0, 0))

# --- The cornice round the top (main front, the left bay, the plain wall) ---------------------------------------
TIERS = [(0.03, CORN0, CORN0 + 0.12), (0.06, CORN0 + 0.12, CORN0 + 0.16), (0.03, CORN0 + 0.16, CORN0 + 0.3),
         (0.08, CORN0 + 0.3, CORN0 + 0.35), (0.12, CORN0 + 0.35, CORN0 + 0.4), (0.17, CORN0 + 0.4, CORN0 + 0.45),
         (0.22, CORN0 + 0.45, CORN0 + 0.5), (0.27, CORN0 + 0.5, CORN0 + 0.55), (0.31, CORN0 + 0.55, CORN0 + 0.68),
         (0.34, CORN0 + 0.68, CORN0 + 0.73), (0.29, CORN0 + 0.73, CORN0 + 0.8), (0.24, CORN0 + 0.8, HT)]
for o, z0, z1 in TIERS:
    lbox(FB, 'trim', 0, LB + o, -o, 0.6, z0, z1, skip=('back',))
for o, z0, z1 in TIERS:
    lbox(FA, 'trim', 0, 4.8 + o, -o, 0.6, z0, z1, skip=('back',))
for F, L_ in ((FB, LB), (FA, 4.8)):
    for s in np.arange(0.1, L_ - 0.1, 0.24):
        lbox(F, 'trim', s, s + 0.12, -0.27, -0.1, CORN0 + 0.42, CORN0 + 0.53, skip=('back',))

# --- The left face: its projecting bay with one arch, quoins, the plain wall beyond -------------------------------
APIERS = [(0.0, 0.9), (3.9, 4.8)]
for s0, s1 in APIERS:
    rusticated(FA, s0, s1, 0, IMP - 0.32)
    capital(FA, s0, s1, IMP)
sa_, sb_ = 0.9, 3.9
c = (sa_ + sb_) / 2
pts, R, zc = arc_pts(c, sb_ - sa_, IMP, CROWN)
for (s1_, z1_), (s2_, z2_) in zip(pts, pts[1:]):
    lface(FA, 'stucco', [(s1_, 0, z1_), (s2_, 0, z2_), (s2_, 0, CORN0), (s1_, 0, CORN0)], (0, -1, 0))
    lface(FA, 'stucco', [(s1_, 0, z1_), (s2_, 0, z2_), (s2_, 0.45, z2_), (s1_, 0.45, z1_)], (0, 0, -1))
voussoirs(FA, pts, c, zc)
lbox(FA, 'trim', c - 0.22, c + 0.22, -0.18, 0.0, CROWN - 0.05, CROWN + 0.42)
# in it: stucco up to the frieze, the frieze, the dark glazing
lface(FA, 'stucco', [(sa_, 0.45, 0), (sb_, 0.45, 0), (sb_, 0.45, 4.9), (sa_, 0.45, 4.9)], (0, -1, 0))
lface(FA, 'stucco', [(sa_, 0, 0), (sb_, 0, 0), (sb_, 0, 4.85), (sa_, 0, 4.85)], (0, -1, 0))
lbox(FA, 'trim', sa_, sb_, -0.15, 0.45, 4.78, 4.9)                                     # (the sill)
tex_quad(FA, 'frieze', sa_, sb_, 0.45, 4.9, 5.65)
mullions(FA, sa_, sb_, 0.44, 5.65, CROWN - 0.3)
lface(FA, 'glass_dark', [(sa_, 0.45, 5.65), (sb_, 0.45, 5.65), (sb_, 0.45, IMP), (sa_, 0.45, IMP)], (0, -1, 0), uvs=[(0, 0), (1, 0), (1, 0.4), (0, 0.4)])
for (s1_, z1_), (s2_, z2_) in zip(pts, pts[1:]):
    v = lambda z: 0.4 + 0.6 * (z - IMP) / (CROWN - IMP)
    u1, u2 = (s1_ - sa_) / 3.0, (s2_ - sa_) / 3.0
    lface(FA, 'glass_dark', [(s1_, 0.45, IMP), (s2_, 0.45, IMP), (s2_, 0.45, z2_), (s1_, 0.45, z1_)], (0, -1, 0), uvs=[(u1, 0.4), (u2, 0.4), (u2, v(z2_)), (u1, v(z1_))])
for s0, s1 in APIERS:
    lface(FA, 'stucco', [(s0, 0, IMP + 0.12), (s1, 0, IMP + 0.12), (s1, 0, CORN0), (s0, 0, CORN0)], (0, -1, 0))
# quoins on the bay's edges, alternating long and short
for i, z in enumerate(np.arange(IMP + 0.25, CORN0 - 0.1, 0.32)):
    w = 0.55 if i % 2 == 0 else 0.35
    lbox(FA, 'trim', 4.8 - w, 4.8 + 0.02, -0.06, 0.1, z, z + 0.26)
    lbox(FA, 'trim', -0.02, w * 0.6, -0.06, 0.1, z, z + 0.26)
# the side of the bay (it projects 0.3 m) and the plain wall beyond
lface(FA, 'stucco', [(4.8, 0, 0), (4.8, 0.3, 0), (4.8, 0.3, HT), (4.8, 0, HT)], (1, 0, 0))
lface(FA, 'stucco', [(4.8, 0.3, 0), (16.0, 0.3, 0), (16.0, 0.3, HT - 0.25), (4.8, 0.3, HT - 0.25)], (0, -1, 0))
lbox(FA, 'trim', 4.8, 16.0, 0.12, 0.6, HT - 0.25, HT, skip=('back',))
lbox(FA, 'trim', 4.8, 16.0, 0.2, 0.6, HT - 0.45, HT - 0.25, skip=('back',))
# the ventilation duct on the plain wall, over the white wall
lbox(FA, 'duct', 4.0, 5.6, -0.7, 0.3, 2.8, 3.4)
lbox(FA, 'duct', 4.9, 5.6, -0.7, 0.3, 3.4, 4.0)
lbox(FA, 'duct', 5.6, 6.6, -0.5, 0.0, 2.8, 3.1)

# --- The roof: slab, glass balustrade, parasols, the tension sail, a roof block -------------------------------------
foot = [FB.P(0, 0, HT), FB.P(LB, 0, HT), FB.P(LB, 9, HT), FA.P(16, 9, HT), FA.P(16, 0.3, HT)]
face('stucco', [Vector(p) for p in foot], [(p[0] / 3.5, p[1] / 3.5) for p in foot], want=(0, 0, 1))
for F, s0, s1 in ((FB, 0, LB), (FA, 0, 16.0)):
    tex_quad(F, 'glassrail', s0, s1, 0.3, HT, HT + 1.1)
    lbox(F, 'metal', s0, s1, 0.27, 0.33, HT + 1.1, HT + 1.14)
    for s in np.arange(s0 + 0.2, s1, 1.6):
        lbox(F, 'metal', s - 0.025, s + 0.025, 0.28, 0.32, HT, HT + 1.1)
lbox(FB, 'stucco', 5.2, 7.4, 3.0, 5.5, HT, HT + 1.4)


def parasol(F, s, d):
    base = F.P(s, d, HT)
    me_ = bmesh.new()
    bmesh.ops.create_cone(me_, cap_ends=True, segments=24, radius1=0.05, radius2=0.24, depth=1.1)
    bmesh.ops.translate(me_, vec=base + Vector((0, 0, 0.9 + 0.55)), verts=me_.verts)
    me2 = bmesh.new()
    bmesh.ops.create_cone(me2, cap_ends=True, segments=24, radius1=0.24, radius2=0.02, depth=0.5)
    bmesh.ops.translate(me2, vec=base + Vector((0, 0, 2.0 + 0.25)), verts=me2.verts)
    dst = bm_of('cloth'); lay = dst.loops.layers.uv.verify()
    for b_ in (me_, me2):
        vm = {v: dst.verts.new(v.co) for v in b_.verts}
        for f_ in b_.faces:
            nf = dst.faces.new([vm[v] for v in f_.verts])
            for l in nf.loops: l[lay].uv = (0, 0)
        b_.free()
    lbox(F, 'metal', s - 0.025, s + 0.025, d - 0.025, d + 0.025, HT, HT + 2.55)


for s in (0.6, 4.1, 7.9, 11.4):
    parasol(FB, s, 2.2)
parasol(FA, 3.2, 1.6)
# the tension sail over the left of the terrace: four posts, a sagging sail
SP = [FA.P(-4.5, 0.9, 0), FA.P(12.0, 0.9, 0), FA.P(12.0, 7.5, 0), FA.P(-4.5, 7.5, 0)]
SZ = [HT + 1.9, HT + 2.2, HT + 3.3, HT + 3.0]
SP.append(FA.P(5.5, 0.9, 0)); SZ.append(HT + 2.9)
for p, z in zip(SP, SZ):
    lbox(Frame(p, (1, 0, 0), (0, 1, 0)), 'metal', -0.05, 0.05, -0.05, 0.05, HT, z + 0.15)
N_ = 24
grid = [[None] * (N_ + 1) for _ in range(N_ + 1)]
for i in range(N_ + 1):
    for j in range(N_ + 1):
        u, v = i / N_, j / N_
        p = SP[0] * (1 - u) * (1 - v) + SP[1] * u * (1 - v) + SP[2] * u * v + SP[3] * (1 - u) * v
        z = SZ[0] * (1 - u) * (1 - v) + SZ[1] * u * (1 - v) + SZ[2] * u * v + SZ[3] * (1 - u) * v
        z += 0.9 * math.exp(-((u - 0.44) ** 2) / 0.02 - (v ** 2) / 0.05)          # (pulled up by the middle post)
        z -= 0.35 * math.sin(math.pi * u) * math.sin(math.pi * v)
        grid[i][j] = Vector((p.x, p.y, z))
for i in range(N_):
    for j in range(N_):
        face('sail', [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]],
             [(i / N_, j / N_), ((i + 1) / N_, j / N_), ((i + 1) / N_, (j + 1) / N_), (i / N_, (j + 1) / N_)])

# --- Ray from the picture onto a plane (to place what the picture shows where it shows it) ------------------------
Cc = Vector(CAM['C']); Rm = Matrix(CAM['R']); FPX = CAM['f_mm'] * 2400 / 36


def ray(u, v):
    dc = Vector(((u - 1200) / FPX, -(v - 896) / FPX, -1.0))
    return (Rm @ dc).normalized()


def hit(u, v, n, p0):
    d = ray(u, v); n = Vector(n); t = n.dot(Vector(p0) - Cc) / n.dot(d)
    return Cc + d * t


def scroll_bracket(top_a, top_b):
    """An iron bracket from the wall point top_a out to top_b, a curl under it."""
    dst = 'iron'
    lbox(Frame(top_a, (top_b - top_a).normalized(), Vector((0, 0, 1)).cross((top_b - top_a).normalized())), dst,
         0, (top_b - top_a).length, -0.015, 0.015, -0.02, 0.02)
    L = (top_b - top_a).length; dirv = (top_b - top_a).normalized(); side = UP.cross(dirv).normalized()
    pts_ = [top_a + dirv * (L * 0.35 * (1 - math.cos(t))) - UP * (0.35 * math.sin(t)) for t in np.linspace(0, math.pi, 10)]
    for a_, b_ in zip(pts_, pts_[1:]):
        face(dst, [a_ - side * 0.012, b_ - side * 0.012, b_ + side * 0.012, a_ + side * 0.012], [(0, 0)] * 4)


# « Villa Haris »: on a plane across the corner (perpendicular to the main front), where the picture shows it
q = [hit(u, v, (1, 0, 0), (0, 0, 0)) for u, v in ((1062, 799), (1213, 800), (1213, 716), (1062, 711))]
face('sign', q, [(0, 0), (1, 0), (1, 1), (0, 1)])
face('sign', [p + Vector((0.03, 0, 0)) for p in q[::-1]], [(1, 0), (0, 0), (0, 1), (1, 1)])
ta = hit(1000, 660, (1, 0, 0), (0, 0, 0)); tb = hit(1213, 668, (1, 0, 0), (0, 0, 0))
scroll_bracket(Vector((0, 0, ta.z)), tb)
for k in (0.15, 0.85):
    pa = q[3] + (q[2] - q[3]) * k
    face('iron', [pa + Vector((0, 0, 0.0)), pa + Vector((0, 0, tb.z - pa.z)), pa + Vector((0, 0.02, tb.z - pa.z)), pa + Vector((0, 0.02, 0))], [(0, 0)] * 4)
# the blank sign at the right end
q2 = [hit(u, v, (1, 0, 0), (LB, 0, 0)) for u, v in ((2005, 990), (2104, 992), (2104, 937), (2005, 935))]
MATS['sign2'] = mat('vh_sign2', (0.12, 0.10, 0.09), 0.6)
face('sign2', q2, [(0, 0)] * 4); face('sign2', q2[::-1], [(0, 0)] * 4)
tb2 = hit(2100, 905, (1, 0, 0), (LB, 0, 0))
scroll_bracket(Vector((LB, 0, tb2.z)), tb2)

# --- In front of the left face: the tall white wall, its fence panels, piers, the recessed panel, the box -----------------
WD = -1.5                                         # (its face: 1.5 m in front of the left face)
FW = Frame(FA.P(0, WD, 0), FA.U, FA.N)


def s_of(u):
    p = hit(u, 1330, FA.N, FA.P(0, WD, 0))
    return (p - FW.O).dot(FW.U)


xs_img = [0, 265, 300, 640, 670, 1010, 1140]
S = [s_of(u) for u in xs_img]                    # (s decreases to the right of the picture)
S[-1] = min(S[-1], -0.4)
s_far = max(S[0], 9.0)
TOPZ, BANDZ = 2.8, 1.9
lbox(FW, 'white', S[-1], s_far, -0.35, 0, BANDZ, TOPZ)                      # the upper band
lbox(FW, 'white', S[-1], S[-2], -0.35, 0, 0, BANDZ)                          # the block at its right end
for a_, b_ in ((S[2], S[1]), (S[4], S[3])):                                  # the white piers
    lbox(FW, 'white', a_, b_, -0.35, 0, 0, BANDZ)
lbox(FW, 'white', S[3], S[2], -0.2, 0, 0, BANDZ)                             # the recessed panel
lbox(FW, 'white', S[3] + 0.08, S[2] - 0.08, -0.3, -0.2, 0, 0.2)
for a_, b_ in ((S[1], S[0]), (S[5], S[4])):                                  # the fence openings: plinth, panel
    lbox(FW, 'white', a_, b_, -0.3, 0, 0, 0.32)
    fence_panel(FW, a_, b_, -0.2, 0.32, BANDZ)
lbox(FW, 'white', S[0], s_far, -0.35, 0, 0, BANDZ)
# the electrical box in the recessed panel, its cable
bx = s_of(482)
lbox(FW, 'box', bx - 0.4, bx + 0.4, -0.6, -0.22, 0.35, 1.25)
# the white wall stub at the right end of the main front
lbox(FB, 'white', LB + 0.5, LB + 1.4, 0.8, 1.1, 0, 2.3)

# --- Export --------------------------------------------------------------------------------------------------------
objs = []
for key, bm in meshes.items():
    me = bpy.data.meshes.new('vh_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    ob = bpy.data.objects.new('vh_' + key, me); coll.objects.link(ob); objs.append(ob)
for o in coll.objects: o.select_set(o in objs)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in objs), 'faces')

# --- The render from the picture's camera (a street drawn for it) -----------------------------------------------------
if RENDER:
    sm = mat('vh_side', (0.50, 0.48, 0.45), 0.9); rd = mat('vh_road', (0.40, 0.34, 0.26), 0.9)
    def plane(m, pts, z):
        me = bpy.data.meshes.new('p'); me.from_pydata([(x, y, z) for x, y in pts], [], [tuple(range(len(pts)))])
        me.materials.append(m); ob = bpy.data.objects.new('p', me); coll.objects.link(ob)
    plane(sm, [(-30, -4.0), (30, -4.0), (30, 12), (-30, 12)], -0.002)
    plane(rd, [(-30, -40), (30, -40), (30, -4.0), (-30, -4.0)], -0.15)
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    M = Rm.to_4x4(); M.translation = Cc
    cam.matrix_world = M; cam.data.lens = CAM['f_mm']; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.clip_end = 500
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = float(os.environ.get('VH_SUN', 4.2)); sun.data.angle = 0.03; sun.data.color = (1.0, 0.84, 0.64)
    sd = Vector(tuple(float(v) for v in os.environ.get('VH_SUNDIR', '0.35,0.8,-0.3').split(',')))
    sun.rotation_euler = (-sd).to_track_quat('Z', 'Y').to_euler()
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.85, 0.82, 0.78, 1); bg.inputs['Strength'].default_value = 0.7
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1195
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('VH_EXP', -0.6))
    sc.render.film_transparent = True
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
