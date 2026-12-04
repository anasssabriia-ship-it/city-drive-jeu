"""The Hassan II Mosque, hybrid (2026-10-30): the AI-generated model's mass (Hi3D-like
OBJ + its 2048 px textures, base.obj) for the halls, courts, wings and their colours,
and, remodeled as clean geometry from tools/build_mosquee_hassan2.py, the parts the
AI made soft or wrong:
  - the whole minaret (its foot block with the two portals, the four bands with their
    recessed carved panels and windows, the zellige gallery on stepped corbels, the
    stepped merlons, the lantern, the ribbed dome, the gold balls), 210 m to its finial;
    the AI's own minaret (too short for the hall, turned 37 deg off the hall) removed;
  - the two green roofs of the prayer hall: the outer truncated hip ring round the flat
    roof and the raised central hip roof, with tile ribs, hip and ridge caps, deep eaves
    on corbels; the AI's soft roof surfaces removed.
The AI mass: vertices merged, cut where the remodeled parts go, small loose islands
dropped, decimated to TARGET_TRIS, scaled so the prayer hall is 200 m long (the real
size: S m per OBJ unit), the court's floor at z = 0.
Study: comparaisons/mosquee_hassan2_ia_20261030/ETUDE.md.
Model axes (Blender): x along the front, the front faces -y, z up; meters; the origin
at the centre of the minaret's foot, the ground at z = 0 (as the old model).

    blender -b -t 4 --python tools/build_mosquee_hassan2_ia.py -- <ai_dir with base.obj> <out.glb>
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
SRC, out = args[0], args[1]
TEX = os.path.abspath('assets/models8/mosquee_hassan2')
TARGET_TRIS = int(os.environ.get('MQ_TARGET_TRIS', 170000))

# --- The AI model's frame (OBJ, Y up; placed: X = x, Y = -z, Z = y) -----------------------
S = 138.0                       # m per OBJ unit: the prayer hall (x -0.95..0.50) 200 m long
MIN_C = (-0.1424, 0.4468)       # the AI minaret's axis (x, z), turned MIN_A deg
MIN_A = math.radians(37.0)
Y_COURT = 0.0575                # the court's floor (OBJ y) -> z = 0
mx = lambda x: (x - MIN_C[0]) * S
my = lambda z: (MIN_C[1] - z) * S
mzz = lambda y: (y - Y_COURT) * S
# the hall's roofs in the AI model (OBJ units, measured on its green faces)
RING = dict(x0=-0.8107, x1=0.3873, z0=-0.2823, z1=0.1762, y0=0.330, y1=0.393, ix0=-0.700, ix1=0.300, iz0=-0.200, iz1=0.100, flat=0.372)
INNER = dict(x0=-0.4916, x1=0.0725, z0=-0.1697, z1=0.0548, y0=0.398, y1=0.468)

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
MATS = {}
meshes = {}
XF = Matrix.Identity(4)

# --- The old model's picture frame (its minaret foot's portals are cut from the picture) ------------
K = 0.0995
PXC, PYB = 1245, 1368
PROJ = (140, 900, 2460, 1372)
fx = lambda px: (px - PXC) * K
fz = lambda py: (PYB - py) * K
TH = math.radians(26.8)
NR, NT = 9, 14

def srgb(c):
    return tuple(((v / 255) / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, color=(1, 1, 1), rough=0.85, metal=0.0, tex=None, normal=None, nstrength=1.0):
    if name in MATS: return name
    m = bpy.data.materials.new('mq_' + name); m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.15
    if tex:
        img = bpy.data.images.load(os.path.join(TEX, tex + '.jpg')); img.pack()
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if normal:
        img = bpy.data.images.load(os.path.join(TEX, normal + '.jpg')); img.colorspace_settings.name = 'Non-Color'; img.pack()
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstrength
        nt.links.new(t.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    MATS[name] = m
    return name


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, want, uv='planar', tile=3.0):
    """A face (model points, placed by XF), turned to face `want`; uv: 'planar' (world
    meters / tile, by its facing), 'proj' (the picture, by x, z) or a list."""
    bm = bm_of(key)
    vs = [bm.verts.new(XF @ Vector(p)) for p in pts]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    f.normal_update()
    w = XF.to_3x3() @ Vector(want)
    if f.normal.dot(w) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops:
        c = l.vert.co
        if uv == 'proj':
            px, py = PXC + c.x / K, PYB - c.z / K
            l[lay].uv = ((px - PROJ[0]) / (PROJ[2] - PROJ[0]), 1 - (py - PROJ[1]) / (PROJ[3] - PROJ[1]))
        elif uv == 'planar':
            n = f.normal
            if abs(n.z) > 0.7: t = (c.x, c.y)
            elif abs(n.x) > abs(n.y): t = (c.y, c.z)
            else: t = (c.x, c.z)
            l[lay].uv = (t[0] / tile, t[1] / tile)
        else:
            l[lay].uv = uv[vs.index(l.vert)]
    return f


def rect(key, x0, x1, z0, z1, y, want=(0, -1, 0), uv='proj'):
    if x1 - x0 < 1e-4 or z1 - z0 < 1e-4: return
    face(key, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], want, uv)


def box(key, x0, x1, y0, y1, z0, z1, front=None, top=True, bottom=False, back=True, nofront=False):
    """A box; its front (-y) face `front` (a key, projected) or `key` planar (nofront: none,
    a wall with openings stands there)."""
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        if (i == 2 and not back) or (i == 0 and nofront): continue
        a, b = P[i], P[(i + 1) % 4]
        q = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]
        if i == 0 and front: face(front, q, (0, -1, 0), 'proj')
        else: face(key, q, Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, c.z)) - c)
    if top: face(key, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))
    if bottom: face(key, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1))


# --- Horseshoe arches ---------------------------------------------------------------------------------
TH = math.radians(26.8)       # (the circle's ends below its centre: the horseshoe)
NR, NT = 9, 14                # segments per side / over the top


def arch(xc, zj, w):
    """The arch's curve from its right jamb top to its left one, in 3 runs
    (right side, top, left side) sharing their ends; and its centre height."""
    R = 0.56 * w
    zc = zj + R * math.sin(TH)
    P = lambda a: (xc + R * math.cos(a), zc + R * math.sin(a) + 0.10 * w * math.sin(a) ** 12)
    lin = lambda a, b, n: [a + (b - a) * i / n for i in range(n + 1)]
    q = math.pi / 4
    return ([P(a) for a in lin(-TH, q, NR)], [P(a) for a in lin(q, 3 * q, NT)], [P(a) for a in lin(3 * q, math.pi + TH, NR)]), zc, R


def opening(key, y, xc, w, top, zb, xs0, xs1, z0, z1, depth, back=None, rear=None, side='stone', margin_top=0.8, floor=True):
    """A horseshoe opening in a wall at plane y (facing -y), the strip xs0..xs1 x z0..z1
    around it: its front face pieces, its intrados `depth` deep, its back (a key: closed,
    projected or planar; None: open) and, rear = key, the wall's other face at y + depth."""
    zj = top - 0.912 * w
    (ar, at, al), zc, R = arch(xc, zj, w)
    zf = min(z1, top + margin_top)
    for k, (yy, want, uv) in enumerate(((y, (0, -1, 0), 'proj'), (y + depth, (0, 1, 0), 'planar'))):
        kk = key if k == 0 else rear
        if kk is None: continue
        uv = 'proj' if kk == key and k == 0 else 'planar'
        rect(kk, xs0, xc - w / 2, zb, zj, yy, want, uv)
        rect(kk, xc + w / 2, xs1, zb, zj, yy, want, uv)
        if zb > z0: rect(kk, xs0, xs1, z0, zb, yy, want, uv)
        if z1 > zf: rect(kk, xs0, xs1, zf, z1, yy, want, uv)
        # the fan between the curve and the strip's sides and top
        per = ([(xs1, zj + (zf - zj) * i / NR) for i in range(NR + 1)],
               [(xs1 + (xs0 - xs1) * i / NT, zf) for i in range(NT + 1)],
               [(xs0, zf + (zj - zf) * i / NR) for i in range(NR + 1)])
        for run, prun in zip((ar, at, al), per):
            for i in range(len(run) - 1):
                a, b, c, d = run[i], run[i + 1], prun[i + 1], prun[i]
                face(kk, [(a[0], yy, a[1]), (b[0], yy, b[1]), (c[0], yy, c[1]), (d[0], yy, d[1])], want, uv)
    # the intrados (the arch's soffit and its jambs), facing in
    curve = [(xc + w / 2, zb)] + ar + at[1:] + al[1:] + [(xc - w / 2, zb)]
    for p, q in zip(curve, curve[1:]):
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        want = (xc - m[0], 0, (zc - m[1]) if m[1] > zj else 0)
        face(side, [(p[0], y, p[1]), (q[0], y, q[1]), (q[0], y + depth, q[1]), (p[0], y + depth, p[1])], want)
    if floor and zb > 0.05:
        face(side, [(xc - w / 2, y, zb), (xc + w / 2, y, zb), (xc + w / 2, y + depth, zb), (xc - w / 2, y + depth, zb)], (0, 0, 1))
    if back:
        face(back, [(p[0], y + depth, p[1]) for p in curve], (0, -1, 0), 'proj' if back == key else 'planar')
    return zc, R


def wall(key, y, x0, x1, z0, z1, openings=(), rear=None, side='stone'):
    """A wall's face at plane y (facing -y) from x0 to x1, z0 to z1, its openings
    (dicts: xc, w, top, zb=z0, depth, back, margin) cut in."""
    x = x0
    for o in sorted(openings, key=lambda o: o['xc']):
        R = 0.56 * o['w']
        m = o.get('margin', 0.6)
        xs0, xs1 = max(x, o['xc'] - R - m), min(x1, o['xc'] + R + m)
        rect(key, x, xs0, z0, z1, y)
        if rear: rect(rear, x, xs0, z0, z1, y + o['depth'], (0, 1, 0), 'planar')
        opening(key, y, o['xc'], o['w'], o['top'], o.get('zb', z0), xs0, xs1, z0, z1, o['depth'],
                back=o.get('back'), rear=rear, side=side)
        x = xs1
    rect(key, x, x1, z0, z1, y)
    if rear: rect(rear, x, x1, z0, z1, y + max([o['depth'] for o in openings] or [0.5]), (0, 1, 0), 'planar')


def ring(key, y, xc, zc, r0, r1, a0, a1, proud, side='stone', n=28):
    """An arch frame in relief: the ring r0..r1 round (xc, zc) from angle a0 to a1, `proud` m out."""
    pts = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    P = lambda r, a: (xc + r * math.cos(a), zc + r * math.sin(a))
    yf = y - proud
    for a, b in zip(pts, pts[1:]):
        i0, i1, o0, o1 = P(r0, a), P(r0, b), P(r1, a), P(r1, b)
        face(key, [(i0[0], yf, i0[1]), (o0[0], yf, o0[1]), (o1[0], yf, o1[1]), (i1[0], yf, i1[1])], (0, -1, 0), 'proj')
        for (p, q), s in (((o0, o1), 1), ((i0, i1), -1)):
            mm = ((p[0] + q[0]) / 2 - xc, (p[1] + q[1]) / 2 - zc)
            face(side, [(p[0], y, p[1]), (q[0], y, q[1]), (q[0], yf, q[1]), (p[0], yf, p[1])], (mm[0] * s, 0, mm[1] * s))
    for a in (a0, a1):
        i, o = P(r0, a), P(r1, a)
        face(side, [(i[0], y, i[1]), (o[0], y, o[1]), (o[0], yf, o[1]), (i[0], yf, i[1])], (0, 0, -1))


def column(x, y, z1, r=0.32, seg=14):
    """A slender column: its green tiled base, the shaft, a capital block."""
    box('green', x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0, 1.4, back=True)
    bm_key = 'column'
    for i in range(seg):
        a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p = [(x + r * math.cos(a), y + r * math.sin(a)), (x + r * math.cos(b), y + r * math.sin(b))]
        face(bm_key, [(p[0][0], p[0][1], 1.4), (p[1][0], p[1][1], 1.4), (p[1][0], p[1][1], z1 - 0.6), (p[0][0], p[0][1], z1 - 0.6)],
             (math.cos((a + b) / 2), math.sin((a + b) / 2), 0), [(i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, 1), (i / seg, 1)])
    box('stone', x - 0.55, x + 0.55, y - 0.55, y + 0.55, z1 - 0.6, z1)


def arcade(x0, x1, n, y, thick, z1, top, wfrac, back_y, cols=True):
    """An open arcade: n horseshoe arches between x0 and x1 in a wall `thick` deep at y,
    the gallery behind it to back_y (its ceiling), columns before its piers."""
    bay = (x1 - x0) / n
    w = wfrac * bay
    R = 0.56 * w
    ops = [dict(xc=x0 + (i + 0.5) * bay, w=w, top=top, zb=0, depth=thick, back=None, margin=bay / 2 - R) for i in range(n)]
    wall('front', y, x0, x1, 0, z1, ops, rear='stone')
    face('stone_d', [(x0, y + thick, top + 0.9), (x1, y + thick, top + 0.9), (x1, back_y, top + 0.9), (x0, back_y, top + 0.9)], (0, 0, -1))
    face('stone', [(x0, y, z1), (x1, y, z1), (x1, back_y, z1), (x0, back_y, z1)], (0, 0, 1))
    if cols:
        zj = top - 0.912 * w
        for i in range(n + 1):
            column(x0 + i * bay, y - 0.45, zj)


def pilaster(x0, x1, z0, z1, y, proud):
    box('stone', x0, x1, y - proud, y, z0, z1, front='front', back=False)


def merlon(key, cx, cy, z, size, ux, uy):
    """A stepped merlon (three tiers) on (cx, cy), its face along (ux, uy)."""
    t = size * 0.18
    nx, ny = -uy, ux
    z0 = z
    for w, h in ((1.0, 0.45), (0.66, 0.35), (0.33, 0.3)):
        z1 = z0 + h * size
        hw = w * size / 2
        p = [(cx - ux * hw - nx * t, cy - uy * hw - ny * t), (cx + ux * hw - nx * t, cy + uy * hw - ny * t),
             (cx + ux * hw + nx * t, cy + uy * hw + ny * t), (cx - ux * hw + nx * t, cy - uy * hw + ny * t)]
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]
            face(key, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0))
        face(key, [(q[0], q[1], z1) for q in p], (0, 0, 1))
        z0 = z1


def merlons(key, half, z, size, gap):
    n = max(2, int(round(2 * half / gap)))
    for side in range(4):
        ang = side * math.pi / 2
        ux, uy = math.cos(ang), math.sin(ang)
        nx, ny = uy, -ux
        for i in range(n):
            s = -half + (i + 0.5) * 2 * half / n
            merlon(key, ux * s + nx * (half - size * 0.18), uy * s + ny * (half - size * 0.18), z, size, ux, uy)


def sphere(key, c, r, seg=16, ring_=10):
    bm = bm_of(key)
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring_, radius=r)
    for v in res['verts']: v.co = XF @ (v.co + Vector(c))


def dome(key, c, r, seg=32, rings=10):
    for j in range(rings):
        a0, a1 = math.pi / 2 * j / rings, math.pi / 2 * (j + 1) / rings
        for i in range(seg):
            b0, b1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            rib = lambda b: 1.0 if (int(b / (2 * math.pi) * seg + 0.5) % 2 == 0) else 0.96
            P = lambda a, b: (c[0] + r * math.cos(a) * math.cos(b) * rib(b), c[1] + r * math.cos(a) * math.sin(b) * rib(b), c[2] + r * math.sin(a))
            pts = [P(a0, b0), P(a0, b1), P(a1, b1), P(a1, b0)]
            if j == rings - 1: pts = pts[:3]
            face(key, pts, (math.cos(a0) * math.cos(b0 + 0.1), math.cos(a0) * math.sin(b0 + 0.1), math.sin(a0) + 0.01))


# --- Roofs: tile ridges, hip caps, deep eaves on corbels -----------------------------------------------
def hip_roof(x0, x1, y0, y1, z0, rise, over=1.8, spacing=0.9):
    x0 -= over; x1 += over; y0 -= over; y1 += over
    w, d = x1 - x0, y1 - y0
    h = min(w, d) / 2
    A, B, C, D = Vector((x0, y0, z0)), Vector((x1, y0, z0)), Vector((x1, y1, z0)), Vector((x0, y1, z0))
    if w >= d:
        r0, r1 = Vector((x0 + h, (y0 + y1) / 2, z0 + rise)), Vector((x1 - h, (y0 + y1) / 2, z0 + rise))
        faces = [(A, B, r1, r0), (B, C, r1, r1), (C, D, r0, r1), (D, A, r0, r0)]
    else:
        r0, r1 = Vector(((x0 + x1) / 2, y0 + h, z0 + rise)), Vector(((x0 + x1) / 2, y1 - h, z0 + rise))
        faces = [(A, B, r0, r0), (B, C, r1, r0), (C, D, r1, r1), (D, A, r0, r1)]
    for e0, e1, t1, t0 in faces:       # eave e0 -> e1, its top end over e1: t1, over e0: t0
        along = (e1 - e0); L = along.length; along.normalize()
        poly = [e0, e1, t1] + ([t0] if (t0 - t1).length > 1e-6 else [])
        n = (e1 - e0).cross(t1 - e0).normalized()
        if n.z < 0: n = -n
        upd = n.cross(along)
        if upd.z < 0: upd = -upd
        T = (t1 - e0).dot(upd)
        s0, s1 = (t0 - e0).dot(along), (t1 - e0).dot(along)
        uvs = [(((p - e0).dot(along)) / 3.0, ((p - e0).dot(upd)) / 2.0) for p in poly]
        face('roof', [tuple(p) for p in poly], tuple(n), uvs)
        # ribs: a low ridge of tiles every `spacing` m up the slope
        s = spacing / 2
        while s < L:
            tmax = T if s0 <= s <= s1 else (T * s / s0 if s < s0 else T * (L - s) / (L - s1))
            if tmax > 0.4:
                b0 = e0 + along * s
                pa, pb = b0 - along * 0.2, b0 + along * 0.2
                top0, top1 = b0 + n * 0.12, b0 + n * 0.12 + upd * tmax
                face('roof', [tuple(pa), tuple(top0), tuple(top1), tuple(pa + upd * tmax)], tuple(n - along), [(0, 0), (0.1, 0), (0.1, tmax / 2), (0, tmax / 2)])
                face('roof', [tuple(top0), tuple(pb), tuple(pb + upd * tmax), tuple(top1)], tuple(n + along), [(0, 0), (0.1, 0), (0.1, tmax / 2), (0, tmax / 2)])
            s += spacing
        # the eave's fascia, its soffit, corbels under it
        dn = Vector((0, 0, -1.4))
        out_ = Vector((along.y, -along.x, 0))
        if out_.dot(e0 - Vector(((x0 + x1) / 2, (y0 + y1) / 2, z0))) < 0: out_ = -out_
        face('eave', [tuple(e0 + dn), tuple(e1 + dn), tuple(e1), tuple(e0)], tuple(out_))
        inn = -out_ * over
        face('eave', [tuple(e0 + dn), tuple(e1 + dn), tuple(e1 + dn + inn), tuple(e0 + dn + inn)], (0, 0, -1))
        k = 1.0
        while k < L - 1.0:
            c = e0 + along * k + dn
            for (p, q, wnt) in (((-0.15, 0.15), (0, -over), None),):
                pass
            q0, q1 = c - along * 0.15, c + along * 0.15
            face('eave', [tuple(q0), tuple(q1), tuple(q1 + inn + Vector((0, 0, -0.7))), tuple(q0 + inn + Vector((0, 0, -0.7)))], tuple(out_ + Vector((0, 0, -1))))
            face('eave', [tuple(q0), tuple(q0 + inn + Vector((0, 0, -0.7))), tuple(q0 + inn)], tuple(-along))
            face('eave', [tuple(q1), tuple(q1 + inn), tuple(q1 + inn + Vector((0, 0, -0.7)))], tuple(along))
            k += 1.6
    # hip and ridge caps
    for a, b in ((A, r0), (B, r1), (C, r1), (D, r0), (r0, r1)):
        if (b - a).length < 1e-3: continue
        d_ = (b - a).normalized(); sidev = d_.cross(Vector((0, 0, 1)))
        if sidev.length < 1e-3: sidev = Vector((1, 0, 0))
        sidev = sidev.normalized() * 0.35
        upv = Vector((0, 0, 0.3))
        face('ridge', [tuple(a - sidev), tuple(b - sidev), tuple(b + upv), tuple(a + upv)], tuple(-sidev + upv))
        face('ridge', [tuple(a + upv), tuple(b + upv), tuple(b + sidev), tuple(a + sidev)], tuple(sidev + upv))


def recessed_face(key, half, z0, z1, corner, along, nrm, fu=0.11, fv=0.05, depth=0.45, windows=()):
    """One face of a square shaft: its frame flush, its carved panel `depth` m back,
    the reveals; windows (boxes in the face's UV) as dark openings with reveals."""
    W = 2 * half
    P0 = Vector((corner[0] * half, corner[1] * half, 0))
    U = Vector((along[0], along[1], 0)); N = Vector((nrm[0], nrm[1], 0))
    pt = lambda u, v, d=0.0: P0 + U * (u * W) + Vector((0, 0, z0 + v * (z1 - z0))) - N * d
    def q(u0, u1, v0, v1, d, k=key, wnt=None):
        face(k, [tuple(pt(u0, v0, d)), tuple(pt(u1, v0, d)), tuple(pt(u1, v1, d)), tuple(pt(u0, v1, d))], tuple(wnt or N),
             [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    a, b, c, d_ = fu, 1 - fu, fv, 1 - fv
    q(0, a, 0, 1, 0); q(b, 1, 0, 1, 0); q(a, b, 0, c, 0); q(a, b, d_, 1, 0)
    q(a, b, c, d_, depth)
    for (u0, v0, u1, v1, wnt) in ((a, c, a, d_, U), (b, c, b, d_, -U), (a, c, b, c, Vector((0, 0, 1))), (a, d_, b, d_, Vector((0, 0, -1)))):
        face('stone', [tuple(pt(u0, v0, 0)), tuple(pt(u1, v1, 0)), tuple(pt(u1, v1, depth)), tuple(pt(u0, v0, depth))], tuple(wnt))
    for (u0, u1, v0, v1) in windows:
        if (u1 - u0) * W < 0.4: continue
        inside = a <= u0 and u1 <= b and c <= v0 and v1 <= d_
        dd = depth if inside else 0.0
        # the dark opening a little before the face, its reveals standing out 0.5 m
        q(u0, u1, v0, v1, dd - 0.02, 'dark')
        for (x0_, y0_, x1_, y1_, wnt) in ((u0, v0, u0, v1, U), (u1, v0, u1, v1, -U), (u0, v0, u1, v0, Vector((0, 0, 1))), (u0, v1, u1, v1, Vector((0, 0, -1)))):
            face('stone', [tuple(pt(x0_, y0_, dd)), tuple(pt(x1_, y1_, dd)), tuple(pt(x1_, y1_, dd - 0.5)), tuple(pt(x0_, y0_, dd - 0.5))], tuple(wnt))
        # (the frame round the opening, on the face)
        e = 0.012
        for (x0_, x1_, y0_, y1_) in ((u0 - e, u0, v0, v1 + e), (u1, u1 + e, v0, v1 + e), (u0 - e, u1 + e, v1, v1 + e)):
            for dz in (dd - 0.5,):
                face('stone', [tuple(pt(x0_, y0_, dz)), tuple(pt(x1_, y0_, dz)), tuple(pt(x1_, y1_, dz)), tuple(pt(x0_, y1_, dz))], tuple(N))



def hip_ring(x0, x1, y0, y1, z0, rise, ix, iy, over=1.8, spacing=0.9, kerb=3.0):
    """A truncated hip roof (a sloped ring round a flat roof): eaves x0..x1 x y0..y1 at z0,
    its top edge inset ix, iy and `rise` higher; tile ribs, caps, eaves as hip_roof."""
    x0 -= over; x1 += over; y0 -= over; y1 += over
    zt = z0 + rise
    A, B, C, D = Vector((x0, y0, z0)), Vector((x1, y0, z0)), Vector((x1, y1, z0)), Vector((x0, y1, z0))
    TA, TB, TC, TD = (Vector((x0 + ix + over, y0 + iy + over, zt)), Vector((x1 - ix - over, y0 + iy + over, zt)),
                      Vector((x1 - ix - over, y1 - iy - over, zt)), Vector((x0 + ix + over, y1 - iy - over, zt)))
    cen = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z0))
    for e0, e1, t1, t0 in ((A, B, TB, TA), (B, C, TC, TB), (C, D, TD, TC), (D, A, TA, TD)):
        along = (e1 - e0); L = along.length; along.normalize()
        poly = [e0, e1, t1, t0]
        n = (e1 - e0).cross(t1 - e0).normalized()
        if n.z < 0: n = -n
        upd = n.cross(along)
        if upd.z < 0: upd = -upd
        T = (t1 - e0).dot(upd)
        s0, s1 = (t0 - e0).dot(along), (t1 - e0).dot(along)
        face('roof', [tuple(p) for p in poly], tuple(n), [(((p - e0).dot(along)) / 3.0, ((p - e0).dot(upd)) / 2.0) for p in poly])
        s = spacing / 2
        while s < L:
            tmax = T if s0 <= s <= s1 else (T * s / s0 if s < s0 else T * (L - s) / (L - s1))
            if tmax > 0.4:
                b0 = e0 + along * s
                pa, pb = b0 - along * 0.2, b0 + along * 0.2
                top0, top1 = b0 + n * 0.12, b0 + n * 0.12 + upd * tmax
                face('roof', [tuple(pa), tuple(top0), tuple(top1), tuple(pa + upd * tmax)], tuple(n - along), [(0, 0), (0.1, 0), (0.1, tmax / 2), (0, tmax / 2)])
                face('roof', [tuple(top0), tuple(pb), tuple(pb + upd * tmax), tuple(top1)], tuple(n + along), [(0, 0), (0.1, 0), (0.1, tmax / 2), (0, tmax / 2)])
            s += spacing
        dn = Vector((0, 0, -1.4))
        out_ = Vector((along.y, -along.x, 0))
        if out_.dot(e0 - cen) < 0: out_ = -out_
        face('eave', [tuple(e0 + dn), tuple(e1 + dn), tuple(e1), tuple(e0)], tuple(out_))
        inn = -out_ * over
        face('eave', [tuple(e0 + dn), tuple(e1 + dn), tuple(e1 + dn + inn), tuple(e0 + dn + inn)], (0, 0, -1))
        k = 1.0
        while k < L - 1.0:
            c = e0 + along * k + dn
            q0, q1 = c - along * 0.15, c + along * 0.15
            face('eave', [tuple(q0), tuple(q1), tuple(q1 + inn + Vector((0, 0, -0.7))), tuple(q0 + inn + Vector((0, 0, -0.7)))], tuple(out_ + Vector((0, 0, -1))))
            face('eave', [tuple(q0), tuple(q0 + inn + Vector((0, 0, -0.7))), tuple(q0 + inn)], tuple(-along))
            face('eave', [tuple(q1), tuple(q1 + inn), tuple(q1 + inn + Vector((0, 0, -0.7)))], tuple(along))
            k += 1.6
        # the top edge's curb (a stone kerb between the slope and the flat roof)
        face('stone', [tuple(t0 - Vector((0, 0, kerb))), tuple(t1 - Vector((0, 0, kerb))), tuple(t1 + Vector((0, 0, 0.6))), tuple(t0 + Vector((0, 0, 0.6)))], tuple(-out_))
        face('stone', [tuple(t0 + Vector((0, 0, 0.6))), tuple(t1 + Vector((0, 0, 0.6))), tuple(t1 + Vector((0, 0, 0.6)) - out_ * 0.6), tuple(t0 + Vector((0, 0, 0.6)) - out_ * 0.6)], (0, 0, 1))
    for a, b in ((A, TA), (B, TB), (C, TC), (D, TD)):
        d_ = (b - a).normalized(); sidev = d_.cross(Vector((0, 0, 1))).normalized() * 0.35
        upv = Vector((0, 0, 0.3))
        face('ridge', [tuple(a - sidev), tuple(b - sidev), tuple(b + upv), tuple(a + upv)], tuple(-sidev + upv))
        face('ridge', [tuple(a + upv), tuple(b + upv), tuple(b + sidev), tuple(a + sidev)], tuple(sidev + upv))


# --- Materials (the old model's) ----------------------------------------------------------------------
mat('front', tex='front', normal='front_n', nstrength=0.8, rough=0.8)
mat('stone', tex='stone', normal='stone_n', nstrength=0.6)
mat('stone_d', srgb((150, 118, 80)), rough=0.9)
mat('dark', srgb((40, 30, 22)), rough=0.9)
mat('roof', tex='roof_tiles', normal='roof_tiles_n', nstrength=1.0, rough=0.3)
mat('ridge', srgb((18, 96, 58)), rough=0.3)
mat('eave', srgb((70, 46, 30)), rough=0.7)
mat('green', srgb((26, 104, 70)), rough=0.35)
mat('gold', srgb((214, 168, 70)), rough=0.3, metal=0.9)
mat('dome', srgb((232, 222, 204)))
for n in ('min_L_base', 'min_R_base', 'min_L_lattice', 'min_R_lattice', 'min_L_arch', 'min_R_arch',
          'min_L_zellige', 'min_R_zellige', 'lan_L', 'lan_R'):
    mat(n, tex=n, normal=n + '_n', nstrength=0.9)
WINDOWS = json.load(open(os.path.join(TEX, 'windows.json')))

# =====================================================================================================
# 1. The AI mass
# =====================================================================================================
bpy.ops.wm.obj_import(filepath=os.path.join(SRC, 'base.obj'))
ai = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
ai.name = 'mq_ia'
me = ai.data
print('AI in:', len(me.polygons), 'faces', len(me.vertices), 'verts')
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.faces.ensure_lookup_table()
n0 = len(bm.faces)
ca, sa = math.cos(MIN_A), math.sin(MIN_A)


def cut(f):
    c = f.calc_center_median()
    x, y, z = c.x, c.y, c.z            # (the mesh keeps the OBJ's axes, the object turns it)
    # the minaret (a turned square round its axis, above the court)
    dx, dz = x - MIN_C[0], z - MIN_C[1]
    if y > Y_COURT + 0.0015 and abs(dx * ca + dz * sa) < 0.106 and abs(-dx * sa + dz * ca) < 0.106:
        return True
    # the raised central hip roof
    I = INNER
    if y > I['y0'] and I['x0'] - 0.008 < x < I['x1'] + 0.008 and I['z0'] - 0.008 < z < I['z1'] + 0.008:
        return True
    # the outer ring roof (the flat roof inside its top edge kept)
    R = RING
    if y > R['y0'] - 0.004 and R['x0'] - 0.012 < x < R['x1'] + 0.012 and R['z0'] - 0.012 < z < R['z1'] + 0.012:
        inside = R['ix0'] + 0.004 < x < R['ix1'] - 0.004 and R['iz0'] + 0.004 < z < R['iz1'] - 0.004
        if not inside:
            return True
    return False


dead = [f for f in bm.faces if cut(f)]
bmesh.ops.delete(bm, geom=dead, context='FACES')
print('cut (minaret, roofs):', len(dead), 'faces')
# small loose islands
bm.faces.ensure_lookup_table()
seen = set(); drop = []
for f in bm.faces:
    if f.index in seen: continue
    comp = [f]; seen.add(f.index); i = 0
    while i < len(comp):
        for v in comp[i].verts:
            for g in v.link_faces:
                if g.index not in seen:
                    seen.add(g.index); comp.append(g)
        i += 1
    if len(comp) < 400:
        pts = [v.co for g in comp for v in g.verts]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        if (hi - lo).length * S < 4.0 or len(comp) < 40:
            drop += comp
bmesh.ops.delete(bm, geom=drop, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('loose islands dropped:', len(drop), 'faces')
bm.to_mesh(me); bm.free()
# placed: the minaret's foot on the origin, the court at z = 0, meters
me.transform(Matrix(((S, 0, 0, -S * MIN_C[0]), (0, 0, -S, S * MIN_C[1]), (0, S, 0, -S * Y_COURT), (0, 0, 0, 1))))
ai.matrix_world = Matrix.Identity(4)
me.update()
# decimated
nf = len(me.polygons)
mod = ai.modifiers.new('dec', 'DECIMATE'); mod.ratio = min(1.0, TARGET_TRIS / nf); mod.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = ai
bpy.ops.object.modifier_apply(modifier='dec')
print('AI decimated:', nf, '->', len(ai.data.polygons))
# smooth normals split at the sharp edges (> 35 deg): the walls stay crisp, the vertex count low
ai.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
# its material: the AI's colour and normal maps (metallic ~0, roughness ~0.8: constants)
m = bpy.data.materials.new('mq_ia'); m.use_nodes = True
nt = m.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = 0.8
b.inputs['Specular IOR Level'].default_value = 0.2
t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(SRC, 'texture_diffuse.png'))
nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(os.path.join(SRC, 'texture_normal.png'))
t2.image.colorspace_settings.name = 'Non-Color'
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
nt.links.new(t2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
ai.data.materials.clear(); ai.data.materials.append(m)

# =====================================================================================================
# 2. The roofs, remodeled on the AI's own (same place, same heights)
# =====================================================================================================
R = RING
rx0, rx1, ry0, ry1 = mx(R['x0']), mx(R['x1']), my(R['z1']), my(R['z0'])
ix, iy = (mx(R['ix0']) - rx0 + rx1 - mx(R['ix1'])) / 2, (my(R['iz1']) - ry0 + ry1 - my(R['iz0'])) / 2
Z_RING0, Z_RING1 = mzz(R['y0']), mzz(R['y1'])
Z_FLAT = mzz(R['flat'])            # the AI's flat roof inside the ring (kept)
hip_ring(rx0, rx1, ry0, ry1, Z_RING0, Z_RING1 - Z_RING0, ix, iy, over=1.8, kerb=Z_RING1 - Z_FLAT + 0.8)
# (under the AI's flat roof, a stand-in where it has holes)
zf = Z_FLAT - 0.7
face('stone_d', [(rx0 + ix, ry0 + iy, zf), (rx1 - ix, ry0 + iy, zf), (rx1 - ix, ry1 - iy, zf), (rx0 + ix, ry1 - iy, zf)], (0, 0, 1))
I = INNER
ux0, ux1, uy0, uy1 = mx(I['x0']), mx(I['x1']), my(I['z1']), my(I['z0'])
Z_IN = Z_RING1 + 2.2
box('stone_d', ux0, ux1, uy0, uy1, Z_FLAT - 1.0, Z_IN)
hip_roof(ux0, ux1, uy0, uy1, Z_IN, mzz(I['y1']) - Z_IN, over=1.5)
print('roofs: ring', round(rx0, 1), round(rx1, 1), round(ry0, 1), round(ry1, 1), 'z', round(Z_RING0, 1), round(Z_RING1, 1),
      '/ inner', round(ux0, 1), round(ux1, 1), round(uy0, 1), round(uy1, 1), 'z', round(Z_IN, 1), round(mzz(I['y1']), 1))

# =====================================================================================================
# 3. The minaret (the old model's, at the origin, axis-aligned with the hall)
# =====================================================================================================
# a low plinth round its foot (covers the AI's cut)
box('stone', -21.0, 21.0, -21.0, 20.5, -0.6, 0.45, top=True)
FOOT_Y0, FOOT_Y1, FOOT_H = -18.0, 19.0, fz(1172)
FX0, FX1 = fx(1074), fx(1416)
foot_ops = [dict(xc=fx(1163), w=53 * K, top=fz(1232), zb=0.45, depth=2.0, back='front', margin=0.8),
            dict(xc=fx(1328), w=55 * K, top=fz(1232), zb=0.45, depth=2.0, back='front', margin=0.8)]
wall('front', FOOT_Y0, FX0, FX1, 0, FOOT_H, foot_ops)
for o in foot_ops:
    zj = o['top'] - 0.912 * o['w']
    ring('front', FOOT_Y0, o['xc'], zj + 0.56 * o['w'] * math.sin(TH), 0.56 * o['w'], 0.56 * o['w'] + 0.9, -TH, math.pi + TH, 0.35)
box('stone', FX0, FX1, FOOT_Y0, FOOT_Y1, 0, FOOT_H, top=True, back=True, nofront=True)
box('stone', FX0 - 0.4, FX1 + 0.4, FOOT_Y0 - 0.5, FOOT_Y1 + 0.5, FOOT_H, FOOT_H + 0.9, front='front', back=True, bottom=True)
box('green', FX0 - 0.05, FX1 + 0.05, FOOT_Y0 - 0.05, FOOT_Y1 + 0.05, FOOT_H - 2.0, FOOT_H - 1.3, top=False, back=True)
for (a, b_) in ((1074, 1100), (1225, 1265), (1390, 1416)):
    pilaster(fx(a), fx(b_), 0, FOOT_H - 2.2, FOOT_Y0, 0.4)

SP = 0.1674
mz = lambda py: FOOT_H + (1168 - py) * SP
M = 12.6
BANDS = [('base', FOOT_H, mz(998)), ('lattice', mz(998), mz(585)), ('arch', mz(585), mz(330))]
Z_GAL0, Z_GAL1 = mz(330), mz(237)
G = M + 0.9
LH = 7.4
Z_LAN = mz(132)
SIDES = [((-1, -1), (1, 0), (0, -1), 'L'), ((1, -1), (0, 1), (1, 0), 'R'), ((1, 1), (-1, 0), (0, 1), 'L'), ((-1, 1), (0, -1), (-1, 0), 'R')]
for band, z0, z1 in BANDS:
    for corner, along, nrm, sd in SIDES:
        k = f'min_{sd}_{band}'
        recessed_face(k, M, z0, z1, corner, along, nrm, fu=0.10 if band != 'base' else 0.08, fv=0.03,
                      depth=0.5 if band == 'lattice' else 0.35, windows=WINDOWS.get(k, []))
for i, (dz, gh) in enumerate(((0.0, 0.8), (0.8, 0.8), (1.6, 0.9))):
    hh = M + 0.3 * (i + 1)
    box('stone', -hh, hh, -hh, hh, Z_GAL0 - 2.5 + dz, Z_GAL0 - 2.5 + dz + gh, top=False, bottom=True)
for corner, along, nrm, sd in SIDES:
    recessed_face(f'min_{sd}_zellige', G, Z_GAL0, Z_GAL1, corner, along, nrm, fu=0.02, fv=0.02, depth=0.1)
face('stone', [(-G, -G, Z_GAL1), (G, -G, Z_GAL1), (G, G, Z_GAL1), (-G, G, Z_GAL1)], (0, 0, 1))
merlons('stone', G, Z_GAL1, 4.4, 2.6)
for corner, along, nrm, sd in SIDES:
    recessed_face(f'lan_{sd}', LH, Z_GAL1, Z_LAN, corner, along, nrm, fu=0.12, fv=0.08, depth=0.35,
                  windows=[(0.30, 0.42, 0.22, 0.62), (0.58, 0.70, 0.22, 0.62)])
face('stone', [(-LH, -LH, Z_LAN), (LH, -LH, Z_LAN), (LH, LH, Z_LAN), (-LH, LH, Z_LAN)], (0, 0, 1))
box('green', -LH - 0.2, LH + 0.2, -LH - 0.2, LH + 0.2, Z_LAN - 1.6, Z_LAN - 0.6, top=False)
merlons('stone', LH, Z_LAN, 2.2, 1.5)
dome('dome', (0, 0, Z_LAN), 5.0)
box('gold', -0.25, 0.25, -0.25, 0.25, Z_LAN + 4.8, 209.5)
for z, r in ((Z_LAN + 8.0, 1.6), (Z_LAN + 11.6, 1.3), (Z_LAN + 14.6, 0.95)):
    sphere('gold', (0, 0, z), r)

# --- Objects, export ---------------------------------------------------------------------------------
root = bpy.data.objects.new('mosquee_hassan2', None); coll.objects.link(root)
ai.parent = root
ntri = sum(len(p.vertices) - 2 for p in ai.data.polygons)
for key, bmk in meshes.items():
    bmesh.ops.remove_doubles(bmk, verts=bmk.verts, dist=1e-4)
    mk = bpy.data.meshes.new('mq_' + key); bmk.to_mesh(mk); bmk.free()
    mk.materials.append(bpy.data.materials['mq_' + key])
    o = bpy.data.objects.new('mq_' + key, mk); coll.objects.link(o); o.parent = root
    ntri += sum(len(p.vertices) - 2 for p in mk.polygons)
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in root.children:
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    print('  ', o.name, tuple(round(c, 1) for c in lo), tuple(round(c, 1) for c in hi))
# checks: no AI vertex left inside the remodeled minaret's shaft (no double surfaces, no z-fighting)
co = np.zeros(len(ai.data.vertices) * 3); ai.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
inside = (np.abs(co[:, 0]) < M + 1.0) & (np.abs(co[:, 1]) < M + 1.0) & (co[:, 2] > 1.0)
print('CHECK AI vertices inside the minaret:', int(inside.sum()), '/ AI above 152 m:', int((co[:, 2] > 152).sum()))
print('BOUNDS (Blender x, y, z)', tuple(round(c, 2) for c in lo), tuple(round(c, 2) for c in hi))
bpy.ops.object.select_all(action='SELECT')
kw = dict(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
try:
    bpy.ops.export_scene.gltf(**kw, export_image_quality=int(os.environ.get('MQ_JPEG_Q', 85)))
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
print('written', out, ntri, 'triangles', round(os.path.getsize(out) / 1e6, 2), 'MB')
if '--blend' in args:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[args.index('--blend') + 1]))
