"""The neighbourhood mosque of the user's picture tools/reality/sources/models8/mosquee_quartier.jpeg
(textures cut out of it by tools/prep_mosquee_quartier_tex.py), at real size, in 3D:
  - the ochre porch: its front and two sides as walls 0.9 m thick with real
    openings (two great horseshoe arches, a small lobed arch over each pair of
    columns, one arch per side), the arches' scalloped frames standing proud,
    six grey stone columns with ochre capitals and their impost blocks, three
    more at the back corners; the back wall with its two wooden doors set in
    horseshoe reveals, its zellige dado and its lattice (sebka) panels; the
    stepped corbel cornice all round, the green tiled hip roof (tile ribs,
    hip caps, eaves), the wide entrance steps;
  - the white hall behind it, its front turned 18 degrees away from the porch's
    (as the street bends): three bays, each a white fin and an ochre recess
    with a tall arched lattice window and the stepped notch at its top, the
    bays stepping down; the small minaret behind the porch (white shaft with
    recessed panels, cornice, stepped merlons, lantern with its arched windows,
    merlons, dome, finial balls);
  - the right wing: white, its small side porch (two arches, columns, cornice,
    green tile roof, carved doors, zellige dado), the dome with its crescent,
    the telecom mast (lattice, antenna panels, dish), the narrow window and
    the lower end block;
  - the raised terrace along the front: ochre block retaining wall, coping,
    black wrought-iron railing with its geometric panels, the small stair, the
    side stair, the stone planters with their shrubs; a street lamp;
  - the hall's hidden sides and back in plain white with arched windows.
Textures: the porch's and the side porch's fronts are the picture itself,
mapped linearly (x, z -> its pixels, PORCH / SIDE); the rest seamless crops
of its materials, each with a normal map.
Model axes (Blender): x along the porch's front (left to right as seen in the
picture), y away from it (the front faces -y), z up; meters; the origin on the
ground under the porch's front-left corner.

    blender -b --python tools/build_mosquee_quartier.py -- <out.glb> [--refs refs.json] [--render sheet.png --camera cam.json]

--refs: writes the model's reference points (for tools: the camera solve);
--render: the picture, its viewpoint (camera from cam.json), a 50/50 blend,
an aerial 3/4 view and two close-ups of the porch, in a 3 x 2 sheet (Cycles).
"""
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
opt = lambda k: args[args.index(k) + 1] if k in args else None
RENDER, CAMERA, REFS = opt('--render'), opt('--camera'), opt('--refs')
TEX = os.path.abspath('assets/models8/mosquee_quartier')
PBR = os.path.abspath('assets/textures/pbr')
PICTURE = os.path.abspath('tools/reality/sources/models8/mosquee_quartier.jpeg')
CROPS = json.load(open(os.path.join(TEX, 'crops.json')))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
MATS, meshes = {}, {}
XF = Matrix.Identity(4)
UP = Vector((0, 0, 1))


def srgb(c):
    return tuple(((v / 255) / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, color=(1, 1, 1), rough=0.85, metal=0.0, tex=None, normal=None, nstrength=1.0, folder=TEX, alpha=None):
    m = bpy.data.materials.new('mqq_' + name); m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.2
    if tex:
        img = bpy.data.images.load(os.path.join(TEX, tex + '.jpg')); img.pack()
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if normal:
        img = bpy.data.images.load(os.path.join(folder, normal + '.jpg')); img.colorspace_settings.name = 'Non-Color'; img.pack()
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstrength
        nt.links.new(t.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    MATS[name] = m


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, want, uv='planar', tile=2.0):
    """A face (points in the current frame, placed by XF), turned to face `want` (in that
    frame); uv: 'planar' (meters / tile, by its facing, in the frame), a function of a
    frame point, or a list."""
    pts = [Vector(p) for p in pts]
    bm = bm_of(key)
    vs = [bm.verts.new(XF @ p) for p in pts]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    f.normal_update()
    w = XF.to_3x3() @ Vector(want)
    if f.normal.dot(w) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    n = (XF.to_3x3().inverted() @ f.normal).normalized()
    for l in f.loops:
        c = pts[vs.index(l.vert)]
        if callable(uv):
            l[lay].uv = uv(c)
        elif uv == 'planar':
            if abs(n.z) > 0.7: t = (c.x, c.y)
            elif abs(n.x) > abs(n.y): t = (c.y * (1 if n.x > 0 else -1), c.z)
            else: t = (c.x * (-1 if n.y > 0 else 1), c.z)
            l[lay].uv = (t[0] / tile, t[1] / tile)
        else:
            l[lay].uv = uv[vs.index(l.vert)]
    return f


def box(key, x0, x1, y0, y1, z0, z1, top=True, bottom=False, tile=2.0, front=None, sides=(1, 1, 1, 1)):
    """A box (front -y face: key `front` with uv function, if given)."""
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        if not sides[i]: continue
        a, b = P[i], P[(i + 1) % 4]
        q = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]
        if i == 0 and front: face(front[0], q, (0, -1, 0), front[1])
        else: face(key, q, Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, c.z)) - c, tile=tile)
    if top: face(key, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), tile=tile)
    if bottom: face(key, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1), tile=tile)


def cyl(key, x, y, z0, z1, r, seg=16, uvw=1.0):
    for i in range(seg):
        a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p = [(x + r * math.cos(a), y + r * math.sin(a)), (x + r * math.cos(b), y + r * math.sin(b))]
        face(key, [(p[0][0], p[0][1], z0), (p[1][0], p[1][1], z0), (p[1][0], p[1][1], z1), (p[0][0], p[0][1], z1)],
             (math.cos((a + b) / 2), math.sin((a + b) / 2), 0),
             [(i / seg * uvw, z0 / 2), ((i + 1) / seg * uvw, z0 / 2), ((i + 1) / seg * uvw, z1 / 2), (i / seg * uvw, z1 / 2)])


def sphere(key, c, r, seg=16, rings=10, sz=1.0):
    bm = bm_of(key)
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in res['verts']:
        v.co.z *= sz
        v.co = XF @ (v.co + Vector(c))


def bar(key, a, b, w, d=None):
    """A square bar from a to b (frame points), w thick (d: its other side)."""
    a, b = Vector(a), Vector(b)
    ax = (b - a); L = ax.length
    if L < 1e-6: return
    ax.normalize()
    s = ax.cross(UP)
    if s.length < 1e-4: s = Vector((1, 0, 0))
    s.normalize(); u = s.cross(ax).normalized()
    hw, hd = w / 2, (d or w) / 2
    corners = [s * hw + u * hd, -s * hw + u * hd, -s * hw - u * hd, s * hw - u * hd]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        face(key, [a + p, a + q, b + q, b + p], (p + q))
    face(key, [b + c for c in corners], ax)
    face(key, [a + c for c in reversed(corners)], -ax)


# --- Horseshoe and lobed arches --------------------------------------------------------------------
TH = math.radians(24.0)
NR, NT = 8, 12


def arch(xc, zj, w):
    """The arch's curve from its right jamb top to its left one, in 3 runs, its centre, radius."""
    R = 0.56 * w
    zc = zj + R * math.sin(TH)
    P = lambda a: (xc + R * math.cos(a), zc + R * math.sin(a))
    lin = lambda a, b, n: [a + (b - a) * i / n for i in range(n + 1)]
    q = math.pi / 4
    return ([P(a) for a in lin(-TH, q, NR)], [P(a) for a in lin(q, 3 * q, NT)], [P(a) for a in lin(3 * q, math.pi + TH, NR)]), zc, R


def opening(key, y, xc, w, top, zb, xs0, xs1, z0, z1, depth, uv, back=None, rear=None, side='ochre', zf=None):
    """A horseshoe opening in a wall at plane y (facing -y): the strip xs0..xs1 x z0..z1
    around it (its face pieces, uv), its intrados `depth` deep, its back (key: closed) and
    the wall's other face (rear) at y + depth."""
    R = 0.56 * w
    zj = top - R * (1 + math.sin(TH))
    (ar, at, al), zc, R = arch(xc, zj, w)
    zf = min(z1, top + 0.3) if zf is None else zf
    for k, (yy, want) in enumerate(((y, (0, -1, 0)), (y + depth, (0, 1, 0)))):
        kk, u_ = (key, uv) if k == 0 else (rear, 'planar')
        if kk is None: continue
        rect(kk, xs0, xc - w / 2, zb, zj, yy, want, u_)
        rect(kk, xc + w / 2, xs1, zb, zj, yy, want, u_)
        if zb > z0: rect(kk, xs0, xs1, z0, zb, yy, want, u_)
        if z1 > zf: rect(kk, xs0, xs1, zf, z1, yy, want, u_)
        per = ([(xs1, zj + (zf - zj) * i / NR) for i in range(NR + 1)],
               [(xs1 + (xs0 - xs1) * i / NT, zf) for i in range(NT + 1)],
               [(xs0, zf + (zj - zf) * i / NR) for i in range(NR + 1)])
        for run, prun in zip((ar, at, al), per):
            for i in range(len(run) - 1):
                a, b, c, d = run[i], run[i + 1], prun[i + 1], prun[i]
                face(kk, [(a[0], yy, a[1]), (b[0], yy, b[1]), (c[0], yy, c[1]), (d[0], yy, d[1])], want, u_)
    curve = [(xc + w / 2, zb)] + ar + at[1:] + al[1:] + [(xc - w / 2, zb)]
    for p, q in zip(curve, curve[1:]):
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        want = (xc - m[0], 0, (zc - m[1]) if m[1] > zj else 0)
        face(side, [(p[0], y, p[1]), (q[0], y, q[1]), (q[0], y + depth, q[1]), (p[0], y + depth, p[1])], want, tile=1.0)
    if zb > z0 + 0.05 and back is None:
        face(side, [(xc - w / 2, y, zb), (xc + w / 2, y, zb), (xc + w / 2, y + depth, zb), (xc - w / 2, y + depth, zb)], (0, 0, 1))
    if back:
        bk, buv = back
        face(bk, [(p[0], y + depth, p[1]) for p in curve], (0, -1, 0), buv)
    return curve, zc, R


def rect(key, x0, x1, z0, z1, y, want=(0, -1, 0), uv='planar'):
    if x1 - x0 < 1e-4 or z1 - z0 < 1e-4: return
    face(key, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], want, uv)


def wall(key, y, x0, x1, z0, z1, openings=(), uv='planar', rear=None, side='ochre', depth=0.9):
    """A wall's face at plane y (facing -y), x0..x1, z0..z1, with its openings (dicts: xc, w,
    top, zb, back, margin) cut in; rear: its other face at y + depth."""
    x = x0
    for o in sorted(openings, key=lambda o: o['xc']):
        R = 0.56 * o['w']
        m = o.get('margin', 0.25)
        xs0, xs1 = max(x, o['xc'] - R - m), min(x1, o['xc'] + R + m)
        rect(key, x, xs0, z0, z1, y, (0, -1, 0), uv)
        if rear: rect(rear, x, xs0, z0, z1, y + depth, (0, 1, 0))
        opening(key, y, o['xc'], o['w'], o['top'], o.get('zb', z0), xs0, xs1, z0, z1, depth, uv,
                back=o.get('back'), rear=rear, side=side)
        x = xs1
    rect(key, x, x1, z0, z1, y, (0, -1, 0), uv)
    if rear: rect(rear, x, x1, z0, z1, y + depth, (0, 1, 0))


def soffit(x0, x1, ops, z, depth, key='ochre'):
    """The wall's underside at z, under its solid parts only (not under the openings)."""
    cuts = sorted((o['xc'] - o['w'] / 2, o['xc'] + o['w'] / 2) for o in ops if o.get('zb', 0) <= z + 1e-6)
    x = x0
    for c0, c1 in cuts + [(x1, x1)]:
        if c0 - x > 1e-3:
            face(key, [(x, 0, z), (c0, 0, z), (c0, depth, z), (x, depth, z)], (0, 0, -1))
        x = max(x, c1)


def scallops(key, curve, y, proud, size=0.16, every=2):
    """The lobed (scalloped) edge of an arch: small blocks along its curve, standing proud."""
    for i in range(1, len(curve) - 2, every):
        (x0, z0), (x1, z1) = curve[i], curve[i + 1]
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        box(key, mx - size / 2, mx + size / 2, y - proud, y + 0.05, mz - size / 2, mz + size / 2, tile=1.0)


def frame_ring(key, xc, zc, r0, r1, a0, a1, y, proud, uv, n=24):
    """An arch frame in relief: the ring r0..r1 round (xc, zc), proud of the wall at y."""
    pts = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    P = lambda r, a: (xc + r * math.cos(a), zc + r * math.sin(a))
    yf = y - proud
    for a, b in zip(pts, pts[1:]):
        i0, i1, o0, o1 = P(r0, a), P(r0, b), P(r1, a), P(r1, b)
        face(key, [(i0[0], yf, i0[1]), (o0[0], yf, o0[1]), (o1[0], yf, o1[1]), (i1[0], yf, i1[1])], (0, -1, 0), uv)
        for (p, q), s in (((o0, o1), 1), ((i0, i1), -1)):
            mm = ((p[0] + q[0]) / 2 - xc, (p[1] + q[1]) / 2 - zc)
            face('ochre', [(p[0], y, p[1]), (q[0], y, q[1]), (q[0], yf, q[1]), (p[0], yf, p[1])], (mm[0] * s, 0, mm[1] * s), tile=1.0)


# --- Corbelled cornice and tiled hip roof -------------------------------------------------------------
def cornice(x0, x1, y0, y1, z0, z1, out_=0.9, every=0.45):
    """Stepped corbels all round the box x0..x1 x y0..y1, between z0 and z1, and the beam over them."""
    h = (z1 - z0)
    for (ax, ay, bx, by, nx, ny) in ((x0, y0, x1, y0, 0, -1), (x1, y0, x1, y1, 1, 0), (x1, y1, x0, y1, 0, 1), (x0, y1, x0, y0, -1, 0)):
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        n = int(L / every)
        for i in range(n):
            s = (i + 0.5) * L / n
            cx, cy = ax + ux * s, ay + uy * s
            for k, (o, za, zb) in enumerate(((0.3, 0.0, 0.33), (0.58, 0.28, 0.62), (out_, 0.58, 0.82))):
                hw = 0.11 + 0.02 * k
                p = [(cx - ux * hw, cy - uy * hw), (cx + ux * hw, cy + uy * hw)]
                q = [(p[1][0] + nx * o, p[1][1] + ny * o), (p[0][0] + nx * o, p[0][1] + ny * o)]
                quad = p + q
                zA, zB = z0 + za * h, z0 + zb * h
                for j in range(4):
                    a, b = quad[j], quad[(j + 1) % 4]
                    face('ochre', [(a[0], a[1], zA), (b[0], b[1], zA), (b[0], b[1], zB), (a[0], a[1], zB)],
                         ((a[0] + b[0]) / 2 - cx - nx * o / 2, (a[1] + b[1]) / 2 - cy - ny * o / 2, 0), tile=0.6)
                face('ochre', [(x_, y_, zA) for x_, y_ in quad], (0, 0, -1), tile=0.6)
    # the beam over the corbels, the frieze band behind them
    o = out_ + 0.1
    box('ochre_d', x0 - o, x1 + o, y0 - o, y1 + o, z0 + 0.82 * h, z1, bottom=True, tile=1.0)


def hip_roof(x0, x1, y0, y1, z0, rise, over=0.9, spacing=0.32):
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
    centre = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z0))
    for e0, e1, t1, t0 in faces:
        along = (e1 - e0); L = along.length; along.normalize()
        poly = [e0, e1, t1] + ([t0] if (t0 - t1).length > 1e-6 else [])
        n = (e1 - e0).cross(t1 - e0).normalized()
        if n.z < 0: n = -n
        upd = n.cross(along)
        if upd.z < 0: upd = -upd
        T = (t1 - e0).dot(upd)
        s0, s1 = (t0 - e0).dot(along), (t1 - e0).dot(along)
        face('roof', [tuple(p) for p in poly], tuple(n), [(((p - e0).dot(along)) / 4.0, ((p - e0).dot(upd)) / 1.0) for p in poly])
        # the tile rows: a round-ish rib (two slopes) every `spacing` m up the slope
        s = spacing / 2
        while s < L:
            tmax = T if s0 <= s <= s1 else (T * s / max(s0, 1e-6) if s < s0 else T * (L - s) / max(L - s1, 1e-6))
            if tmax > 0.15:
                b0 = e0 + along * s
                pa, pb = b0 - along * 0.13, b0 + along * 0.13
                top0, top1 = b0 + n * 0.09, b0 + n * 0.09 + upd * tmax
                face('roof', [tuple(pa), tuple(top0), tuple(top1), tuple(pa + upd * tmax)], tuple(n - along), [(0, 0), (0.06, 0), (0.06, tmax), (0, tmax)])
                face('roof', [tuple(top0), tuple(pb), tuple(pb + upd * tmax), tuple(top1)], tuple(n + along), [(0, 0), (0.06, 0), (0.06, tmax), (0, tmax)])
            s += spacing
        out_ = Vector((along.y, -along.x, 0))
        if out_.dot(e0 - centre) < 0: out_ = -out_
        dn = Vector((0, 0, -0.22))
        face('eave', [tuple(e0 + dn), tuple(e1 + dn), tuple(e1), tuple(e0)], tuple(out_))
        face('eave', [tuple(e0 + dn), tuple(e1 + dn), tuple(e1 + dn - out_ * over), tuple(e0 + dn - out_ * over)], (0, 0, -1))
    for a, b in ((A, r0), (B, r1), (C, r1), (D, r0), (r0, r1)):
        if (b - a).length < 1e-3: continue
        d_ = (b - a).normalized(); sv = d_.cross(UP)
        if sv.length < 1e-3: sv = Vector((1, 0, 0))
        sv = sv.normalized() * 0.16
        uv_ = Vector((0, 0, 0.14))
        face('ridge', [tuple(a - sv), tuple(b - sv), tuple(b + uv_), tuple(a + uv_)], tuple(-sv + uv_))
        face('ridge', [tuple(a + uv_), tuple(b + uv_), tuple(b + sv), tuple(a + sv)], tuple(sv + uv_))


def merlon(key, cx, cy, z, size, ux, uy, t=0.12):
    """A stepped merlon (three tiers) on (cx, cy), its face along (ux, uy)."""
    nx, ny = -uy, ux
    z0 = z
    for w, h in ((1.0, 0.45), (0.62, 0.35), (0.28, 0.3)):
        z1 = z0 + h * size
        hw = w * size / 2
        p = [(cx - ux * hw - nx * t, cy - uy * hw - ny * t), (cx + ux * hw - nx * t, cy + uy * hw - ny * t),
             (cx + ux * hw + nx * t, cy + uy * hw + ny * t), (cx - ux * hw + nx * t, cy - uy * hw + ny * t)]
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]
            face(key, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), tile=1.0)
        face(key, [(q[0], q[1], z1) for q in p], (0, 0, 1), tile=1.0)
        z0 = z1


def merlons(key, cx, cy, half, z, size, n):
    for side in range(4):
        ang = side * math.pi / 2
        ux, uy = math.cos(ang), math.sin(ang)
        nx, ny = uy, -ux
        for i in range(n):
            s = -half + (i + 0.5) * 2 * half / n
            merlon(key, cx + ux * s + nx * (half - 0.12), cy + uy * s + ny * (half - 0.12), z, size, ux, uy)


def dome(key, c, r, seg=24, rings=8, sz=1.0):
    for j in range(rings):
        a0, a1 = math.pi / 2 * j / rings, math.pi / 2 * (j + 1) / rings
        for i in range(seg):
            b0, b1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            P = lambda a, b: (c[0] + r * math.cos(a) * math.cos(b), c[1] + r * math.cos(a) * math.sin(b), c[2] + r * sz * math.sin(a))
            pts = [P(a0, b0), P(a0, b1), P(a1, b1), P(a1, b0)]
            if j == rings - 1: pts = pts[:3]
            face(key, pts, (math.cos(a0) * math.cos(b0 + 0.1), math.cos(a0) * math.sin(b0 + 0.1), math.sin(a0) + 0.01), tile=1.5)


def shrub(c, r, seed, n=7):
    import random
    rnd = random.Random(seed)
    for k in range(n):
        off = (rnd.uniform(-r * 0.6, r * 0.6), rnd.uniform(-r * 0.5, r * 0.5), rnd.uniform(0, r * 0.5))
        rr = r * rnd.uniform(0.45, 0.7)
        sphere('shrub' if k % 3 else 'shrub2', (c[0] + off[0], c[1] + off[1], c[2] + off[2] + rr * 0.6), rr, seg=10, rings=7, sz=0.85)


# --- Materials ---------------------------------------------------------------------------------------
mat('porch', tex='porch_front', normal='porch_front_n', nstrength=0.7, rough=0.8)
mat('sideporch', tex='side_porch', normal='side_porch_n', nstrength=0.7, rough=0.8)
mat('ochre', tex='ochre', normal='stucco_n', nstrength=0.5)
mat('ochre_d', srgb((176, 132, 74)), rough=0.85, normal='concrete034_n', folder=PBR, nstrength=0.3)
mat('stucco', tex='stucco', normal='stucco_n', nstrength=0.9)
mat('sebka', tex='sebka', normal='sebka_n', nstrength=0.9)
mat('zellige', tex='zellige', normal='zellige_n', nstrength=0.4, rough=0.25)
mat('frieze', tex='frieze', normal='frieze_n', nstrength=0.4, rough=0.3)
mat('white', tex='white', normal='concrete034_n', folder=PBR, nstrength=0.35, rough=0.9)
mat('white_d', srgb((196, 192, 186)), rough=0.9)
mat('stone', tex='stone', normal='stone_n', nstrength=0.8)
mat('coping', srgb((214, 184, 130)), rough=0.85)
mat('marble', srgb((168, 166, 160)), rough=0.5, normal='concrete034_n', folder=PBR, nstrength=0.25)
mat('column', srgb((150, 152, 154)), rough=0.45)
mat('capital', srgb((206, 160, 90)), rough=0.7, normal='stucco_n', nstrength=1.0)
mat('roof', tex='roof', normal='roof_n', nstrength=0.8, rough=0.35)
mat('ridge', srgb((30, 82, 52)), rough=0.35)
mat('eave', srgb((92, 62, 36)), rough=0.7)
mat('door', tex='door', normal='door_n', nstrength=0.8, rough=0.6)
mat('sdoor', tex='sdoor', normal='sdoor_n', nstrength=0.8, rough=0.6)
mat('lattice', tex='lattice', normal='lattice_n', nstrength=0.8, rough=0.6)
mat('dark', srgb((26, 20, 16)), rough=0.9)
mat('iron', srgb((18, 18, 18)), rough=0.45, metal=0.7)
mat('steel', srgb((120, 124, 128)), rough=0.4, metal=0.8)
mat('panel', srgb((200, 200, 196)), rough=0.5)
mat('gold', srgb((190, 160, 90)), rough=0.35, metal=0.8)
mat('dome', srgb((236, 236, 240)), rough=0.6)
mat('shrub', srgb((40, 64, 26)), rough=0.9)
mat('shrub2', srgb((58, 86, 34)), rough=0.9)
mat('lamp', srgb((255, 220, 150)), rough=0.3)

# --- The porch -------------------------------------------------------------------------------------
FLOOR = 0.9                      # the porch's and the terrace's floor over the street
K = 16.0 / 1045                  # m per picture px on the porch's front
PX0, PYF = 245, 1225             # the porch's front-left edge, its floor line (picture px)
PB = CROPS['porch_front']


def porch_uv(dx=0.0):
    """The picture on a face of the porch's front plane: x, z -> its pixels (x shifted by dx m)."""
    def f(p):
        px, py = PX0 + (p.x + dx) / K, PYF - (p.z - FLOOR) / K
        return ((px - PB[0]) / (PB[2] - PB[0]), 1 - (py - PB[1]) / (PB[3] - PB[1]))
    return f


Z = lambda py: FLOOR + (PYF - py) * K      # a picture row on the porch's front -> z
W_P, D_P, T_P = 16.0, 5.6, 0.9                # the porch's width, depth (to the hall), wall thickness
Z_IMP = Z(1000)                               # the columns' tops (imposts)
Z_SMALL = Z(850)                              # the small lobed arches' tops
Z_BIG = Z(648)                                # the great arches' tops
Z_WT = Z(555)                                 # the walls' top (the frieze's top)
Z_EAVE = Z(498)
Z_RIDGE = Z(392)
xp = lambda cx: (cx + 150 - PX0) * K          # crop px of the porch view (grid crop at 150) -> x
BIG = [(xp(377), 3.5), (xp(787), 3.6)]          # great arches: centre, width
SMALL = [(xp(175), 1.25), (xp(577), 1.4), (xp(1010), 1.35)]
COLS = [xp(c) for c in (125, 250, 510, 650, 940, 1085)]

# floor slab and the steps
box('marble', -1.6, W_P + 0.6, -0.4, D_P, 0, FLOOR, tile=1.2)
NS = 5
for i in range(NS):
    z1 = FLOOR * (NS - i) / NS
    box('marble', -1.6, W_P + 0.6, -0.4 - 0.42 * (i + 1), -0.4 - 0.42 * i, 0, z1, tile=1.2, sides=(1, 1, 0, 1))

# the front wall (plane y = 0) from the imposts up, its openings
ops = [dict(xc=x, w=w, top=Z_BIG, zb=Z_IMP, margin=0.12) for x, w in BIG] + \
      [dict(xc=x, w=w, top=Z_SMALL, zb=Z_IMP, margin=0.1) for x, w in SMALL]
wall('porch', 0.0, 0.0, W_P, Z_IMP, Z_WT, ops, uv=porch_uv(), rear='ochre', depth=T_P)
soffit(0.0, W_P, ops, Z_IMP, T_P)
for x, w in BIG:                      # the great arches' scalloped frames
    R = 0.56 * w
    zj = Z_BIG - R * (1 + math.sin(TH))
    curve, zc, R = arch(x, zj, w)[0], zj + R * math.sin(TH), R
    run = [(x + w / 2, Z_IMP)] + curve[0] + curve[1][1:] + curve[2][1:] + [(x - w / 2, Z_IMP)]
    scallops('capital', run, 0.0, 0.12, size=0.2)
    frame_ring('porch', x, zc, R + 0.05, R + 0.5, -TH, math.pi + TH, 0.0, 0.1, porch_uv())

# the side walls (one arch each), their faces mapped onto the front's first / last arch
for side in (0, 1):
    global_x = 0.0 if side == 0 else W_P
    # frame: local x along the side (front -> back for the right side), local -y outward
    XF = Matrix.Translation((global_x, 0, 0)) @ (Matrix.Rotation(math.pi / 2, 4, 'Z') if side else Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    if side == 0:
        XF = Matrix.Translation((0, D_P, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
    ac = D_P / 2
    ref = BIG[0][0] if side == 0 else BIG[1][0]
    wall('porch', 0.0, 0.0, D_P, Z_IMP, Z_WT, [dict(xc=ac, w=3.2, top=Z_BIG - 0.2, zb=Z_IMP, margin=0.15)],
         uv=porch_uv(ref - ac), rear='ochre', depth=T_P)
    soffit(0.0, D_P, [dict(xc=ac, w=3.2, zb=Z_IMP)], Z_IMP, T_P)
    XF = Matrix.Identity(4)

# the columns: grey shafts, ochre capitals, impost blocks
def column(x, y, z0=FLOOR, z1=Z_IMP, r=0.3):
    box('marble', x - r - 0.08, x + r + 0.08, y - r - 0.08, y + r + 0.08, z0, z0 + 0.22, tile=1.0)
    cyl('column', x, y, z0 + 0.22, z1 - 0.95, r)
    cyl('capital', x, y, z1 - 0.95, z1 - 0.55, r + 0.04)
    box('capital', x - r - 0.12, x + r + 0.12, y - r - 0.12, y + r + 0.12, z1 - 0.55, z1, tile=0.6)


for x in COLS:
    column(x, T_P / 2)
for x in (COLS[0], COLS[-1]):
    column(x, D_P - 0.6)
for y in (D_P / 2 - 1.75, D_P / 2 + 1.75):
    column(0.45, y); column(W_P - 0.45, y)

# the back wall (the hall's face behind the porch): doors in horseshoe reveals, dado, sebka
DOORS = [(BIG[0][0], 2.1), (BIG[1][0], 2.1)]
wall('sebka', D_P, 0.0, W_P, FLOOR, Z_WT - 0.2,
     [dict(xc=x, w=w, top=FLOOR + 4.4, zb=FLOOR, margin=0.35, back=('door', lambda p, x=x, w=w: ((p.x - (x - w / 2)) / w, (p.z - FLOOR) / 4.4))) for x, w in DOORS],
     depth=0.7, side='ochre')
for x0, x1 in ((0.0, DOORS[0][0] - 1.4), (DOORS[0][0] + 1.4, DOORS[1][0] - 1.4), (DOORS[1][0] + 1.4, W_P)):
    box('zellige', x0, x1, D_P - 0.05, D_P, FLOOR, FLOOR + 1.9, tile=1.0)
    box('ochre_d', x0, x1, D_P - 0.08, D_P, FLOOR + 1.9, FLOOR + 2.05, tile=1.0)
for x, w in DOORS:               # the doors' carved frames
    R = 0.56 * w
    zj = FLOOR + 4.4 - R * (1 + math.sin(TH))
    frame_ring('stucco', x, zj + R * math.sin(TH), R + 0.05, R + 0.55, -TH, math.pi + TH, D_P, 0.08,
               lambda p: (p.x / 1.2, p.z / 1.2))
# the porch's ceiling (dark wood)
face('eave', [(0, 0, Z_WT - 0.2), (W_P, 0, Z_WT - 0.2), (W_P, D_P, Z_WT - 0.2), (0, D_P, Z_WT - 0.2)], (0, 0, -1), tile=1.0)
# the frieze and the cornice's top band on the sides and back
for (a, b) in (((0, 0), (0, D_P)), ((W_P, 0), (W_P, D_P))):
    pass
cornice(0.0, W_P, 0.0, D_P, Z_WT, Z_EAVE)
hip_roof(0.0, W_P, 0.0, D_P, Z_EAVE, Z_RIDGE - Z_EAVE, over=0.8)

# --- The hall behind the porch, the minaret --------------------------------------------------------------
H_HALL = 12.0
HALL = (-3.0, W_P, D_P, D_P + 22.0)
box('white', HALL[0], HALL[1], HALL[2], HALL[3], 0, H_HALL, tile=3.0, sides=(0, 0, 1, 1))   # (its front: the porch's back wall)
box('white_d', HALL[0], 0.0, HALL[2] - 0.4, HALL[2], 0, H_HALL, tile=3.0, sides=(1, 0, 0, 1))
box('white', HALL[0] - 0.2, HALL[1], HALL[2] - 0.2, HALL[3] + 0.2, H_HALL, H_HALL + 0.5, tile=3.0)
# its hidden sides: arched windows (dark lattice) every 4.5 m
def side_windows(x0, y0, x1, y1, z0, h, step=4.5, w=1.0):
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = uy, -ux
    k = step / 2
    while k < L - 1:
        cx, cy = x0 + ux * k + nx * 0.03, y0 + uy * k + ny * 0.03
        p = [(cx - ux * w / 2, cy - uy * w / 2), (cx + ux * w / 2, cy + uy * w / 2)]
        pts = [(p[0][0], p[0][1], z0), (p[1][0], p[1][1], z0), (p[1][0], p[1][1], z0 + h)]
        n = 6
        for i in range(n + 1):
            a = math.pi * i / n
            pts.append((cx + ux * w / 2 * math.cos(a), cy + uy * w / 2 * math.cos(a), z0 + h + w / 2 * math.sin(a)))
        pts.append((p[0][0], p[0][1], z0 + h))
        face('lattice', pts[:3] + pts[3:], (nx, ny, 0), lambda q, cx=cx, cy=cy: (((q.x - cx) * ux + (q.y - cy) * uy) / w + 0.5, (q.z - z0) / (h + w / 2)))
        k += step


side_windows(HALL[0], HALL[3], HALL[0], HALL[2], 2.0, 6.5)
side_windows(HALL[1], HALL[3], HALL[0], HALL[3], 2.0, 6.5)

# the minaret
MX, MY, MH = 11.0, D_P + 6.0, 18.7
box('white', MX - 1.9, MX + 1.9, MY - 1.9, MY + 1.9, H_HALL, MH, tile=2.0)
for (nx, ny) in ((0, -1), (1, 0), (0, 1), (-1, 0)):        # recessed panels on its four faces
    ux, uy = -ny, nx
    c = (MX + nx * 1.9, MY + ny * 1.9)
    for (z0, z1, hw) in ((H_HALL + 0.8, MH - 2.2, 1.35),):
        q0 = (c[0] - ux * hw, c[1] - uy * hw); q1 = (c[0] + ux * hw, c[1] + uy * hw)
        d = 0.14
        face('white_d', [(q0[0] - nx * d, q0[1] - ny * d, z0), (q1[0] - nx * d, q1[1] - ny * d, z0),
                         (q1[0] - nx * d, q1[1] - ny * d, z1), (q0[0] - nx * d, q0[1] - ny * d, z1)], (nx, ny, 0))
        for (a, b, wnt) in ((q0, q1, (0, 0, 1)),):
            pass
        # its frame: four thin borders standing out
        for (pa, pb) in (((q0, z0), (q1, z0 + 0.12)), ((q0, z1 - 0.12), (q1, z1))):
            (p0, za), (p1, zb) = pa, pb
            face('white', [(p0[0] + nx * 0.02, p0[1] + ny * 0.02, za), (p1[0] + nx * 0.02, p1[1] + ny * 0.02, za),
                           (p1[0] + nx * 0.02, p1[1] + ny * 0.02, zb), (p0[0] + nx * 0.02, p0[1] + ny * 0.02, zb)], (nx, ny, 0))
box('white', MX - 2.15, MX + 2.15, MY - 2.15, MY + 2.15, MH, MH + 0.45, bottom=True, tile=2.0)
merlons('white', MX, MY, 2.1, MH + 0.45, 0.85, 5)
LH = MH + 0.45
LT = 2.0
box('white', MX - 1.25, MX + 1.25, MY - 1.25, MY + 1.25, LH, LH + LT, tile=2.0)
XFm = Matrix.Identity(4)
for k, ang in enumerate((0, math.pi / 2, math.pi, -math.pi / 2)):     # the lantern's arched windows
    XF = Matrix.Translation((MX, MY, 0)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((0, -1.26, 0))
    pts = [(-0.35, 0, LH + 0.6), (0.35, 0, LH + 0.6), (0.35, 0, LH + 1.7)] + \
          [(0.35 * math.cos(math.pi * i / 8), 0, LH + 1.7 + 0.4 * math.sin(math.pi * i / 8)) for i in range(1, 8)] + [(-0.35, 0, LH + 1.7)]
    face('dark', pts, (0, -1, 0))
    XF = Matrix.Identity(4)
LT3 = LH + LT + 0.3
box('white', MX - 1.45, MX + 1.45, MY - 1.45, MY + 1.45, LH + LT, LT3, bottom=True, tile=2.0)
merlons('white', MX, MY, 1.4, LT3, 0.6, 3)
dome('dome', (MX, MY, LT3), 1.0, sz=1.05)
cyl('gold', MX, MY, LT3 + 1.0, LT3 + 2.3, 0.05, seg=8)
for z, r in ((LT3 + 1.2, 0.22), (LT3 + 1.6, 0.16), (LT3 + 1.95, 0.11)):
    sphere('gold', (MX, MY, z), r, seg=12, rings=8)

# --- The hall's front and the right wing: their own frame, turned away 18 degrees --------------------------
THETA = math.radians(18.0)
RF = Matrix.Translation((W_P + 0.5, 3.0, 0)) @ Matrix.Rotation(THETA, 4, 'Z')
XF = RF

BAY = 4.9
BAYS = [13.3, 12.5, 12.2]
for i, Hb in enumerate(BAYS):
    u0 = i * BAY
    # white strip, ochre recess (its window, its stepped notch), white fin
    box('white', u0, u0 + 1.15, -0.15, 0.9, 0, Hb, tile=3.0)
    fin1 = u0 + BAY - (0.9 if i == len(BAYS) - 1 else 0.0)     # (the last fin stops at the side porch)
    box('white', u0 + 2.6, fin1, -0.75, 0.9, 0, Hb, tile=3.0)
    box('white_d', u0 + 1.15, u0 + 2.6, 0.6, 1.2, 0, Hb - 0.2, tile=3.0)
    ox0, ox1, yo = u0 + 1.15, u0 + 2.6, 0.25
    zt = Hb - 0.35
    notch = [(ox0, zt), (ox0 + 0.32, zt), (ox0 + 0.32, zt - 0.35), (ox0 + 0.62, zt - 0.35), (ox0 + 0.62, zt - 0.7),
             (ox1 - 0.62, zt - 0.7), (ox1 - 0.62, zt - 0.35), (ox1 - 0.32, zt - 0.35), (ox1 - 0.32, zt), (ox1, zt)]
    wz0, wz1, wx0, wx1 = FLOOR + 0.6, FLOOR + 0.6 + 8.2, u0 + 1.37, u0 + 2.38
    rect('ochre', ox0, ox1, 0, wz0, yo)
    rect('ochre', ox0, wx0, wz0, wz1 + 0.5, yo); rect('ochre', wx1, ox1, wz0, wz1 + 0.5, yo)
    face('ochre', [(ox0, yo, wz1 + 0.5), (ox1, yo, wz1 + 0.5)] + [(x, yo, z) for x, z in reversed(notch)], (0, -1, 0))
    # (the arch over the window: the panel between it and the band above)
    cx, rr = (wx0 + wx1) / 2, (wx1 - wx0) / 2
    arc = [(cx + rr * math.cos(math.pi * k / 8), wz1 + rr * math.sin(math.pi * k / 8)) for k in range(9)]
    face('ochre', [(wx1, yo, wz1), (wx1, yo, wz1 + 0.5)] + [(wx0, yo, wz1 + 0.5), (wx0, yo, wz1)] + [(x, yo, z) for x, z in reversed(arc)][1:-1], (0, -1, 0))
    for x_, z_ in zip(notch, notch[1:]):
        pass
    face('ochre', [(x, yo, z) for x, z in notch] + [(ox1, 0.6, zt), (ox0, 0.6, zt)][::-1][::-1], (0, 0, 1))
    # the window: recessed 0.3 m, its lattice, its reveals
    win = [(wx0, wz0), (wx1, wz0)] + arc + [(wx0, wz0)]
    face('lattice', [(x, yo + 0.3, z) for x, z in win[:-1]], (0, -1, 0), lambda p, wx0=wx0: ((p.x - wx0) / 1.0, (p.z - wz0) / (wz1 + rr - wz0)))
    for (a, b) in zip(win, win[1:]):
        face('ochre_d', [(a[0], yo, a[1]), (b[0], yo, b[1]), (b[0], yo + 0.3, b[1]), (a[0], yo + 0.3, a[1])], (cx - (a[0] + b[0]) / 2, 0, (wz1 - (a[1] + b[1]) / 2) if a[1] > wz1 else 0), tile=1.0)
    # the fin's and strip's tops, a thin coping
    box('white', u0 - 0.05, u0 + 1.2, -0.2, 0.95, Hb, Hb + 0.12, bottom=True, tile=2.0)
    box('white', u0 + 2.55, fin1 + 0.05, -0.8, 0.95, Hb, Hb + 0.12, bottom=True, tile=2.0)
U_HALL = len(BAYS) * BAY
# the hall's body behind its bays (to the porch's hall), flat roofed
box('white', -2.0, U_HALL, 1.2, 22.0, 0, 10.8, tile=3.0, sides=(0, 1, 1, 0))
box('white', -2.0, U_HALL, 1.2, 22.0, 10.8, 11.2, tile=3.0)
side_windows(U_HALL + 14.0, 22.0, -2.0, 22.0, 2.0, 5.0)

# the right wing
U_W0, U_W1, V_W, H_W = U_HALL, U_HALL + 16.0, 0.6, 11.0
box('white', U_W0, U_W1, V_W, 20.0, 0, H_W, tile=3.0, sides=(1, 1, 1, 0))
box('white', U_W0 - 0.1, U_W1 + 0.1, V_W - 0.1, 20.1, H_W, H_W + 0.3, bottom=True, tile=3.0)
side_windows(U_W1, V_W, U_W1, 20.0, 2.0, 4.0)
# the narrow window strip at its right end, the lower end block
box('ochre', U_W1 - 1.0, U_W1 - 0.3, V_W - 0.2, V_W, 0, H_W - 0.3, tile=1.0)
face('lattice', [(U_W1 - 0.85, V_W - 0.23, FLOOR + 1.0), (U_W1 - 0.45, V_W - 0.23, FLOOR + 1.0), (U_W1 - 0.45, V_W - 0.23, FLOOR + 7.2), (U_W1 - 0.85, V_W - 0.23, FLOOR + 7.2)], (0, -1, 0),
     lambda p: ((p.x - U_W1 + 0.85) / 0.4, (p.z - FLOOR - 1.0) / 6.2))
box('white', U_W1, U_W1 + 3.5, V_W + 0.6, 12.0, 0, 6.0, tile=3.0)
side_windows(U_W1 + 3.5, V_W + 0.6, U_W1 + 3.5, 12.0, 1.8, 2.5, step=3.5)
# the dome and its crescent
DC = (U_W0 + 14.0, 3.6)
cyl('white', DC[0], DC[1], H_W + 0.3, H_W + 0.9, 2.3, seg=32)
dome('dome', (DC[0], DC[1], H_W + 0.9), 2.2, seg=32, rings=10)
cyl('gold', DC[0], DC[1], H_W + 3.3, H_W + 4.6, 0.05, seg=8)
for z, r in ((H_W + 3.55, 0.17), (H_W + 3.95, 0.13)):
    sphere('gold', (DC[0], DC[1], z), r, seg=12, rings=8)
for k in range(14):          # the crescent: a C of small bars facing the street
    a0, a1 = math.radians(40 + 20 * k), math.radians(40 + 20 * (k + 1))
    if a1 > math.radians(320): break
    r_ = 0.32
    P = lambda a: (DC[0] + r_ * math.cos(a) * 0.0 + r_ * math.sin(a) * 0, DC[1], H_W + 4.75 + r_ * math.cos(a))
    p0 = (DC[0] + r_ * math.sin(a0), DC[1], H_W + 4.75 + r_ * math.cos(a0))
    p1 = (DC[0] + r_ * math.sin(a1), DC[1], H_W + 4.75 + r_ * math.cos(a1))
    bar('gold', p0, p1, 0.08, 0.04)

# the telecom mast: a lattice of three legs, braces, antenna panels, a dish, a whip
MC = (U_W0 + 10.5, 4.5)
z0m, z1m = H_W + 0.3, H_W + 7.3
legs = [(MC[0] + 0.32 * math.cos(a), MC[1] + 0.32 * math.sin(a)) for a in (math.pi / 2, math.pi / 2 + 2.09, math.pi / 2 + 4.19)]
for x, y in legs:
    bar('steel', (x, y, z0m), (x, y, z1m), 0.06)
zz = z0m
while zz < z1m - 0.3:
    for i in range(3):
        a, b = legs[i], legs[(i + 1) % 3]
        bar('steel', (a[0], a[1], zz), (b[0], b[1], zz + 0.55), 0.025)
    zz += 0.55
for i in range(3):
    ang = math.pi / 2 + 2.09 * i
    cx, cy = MC[0] + 0.55 * math.cos(ang), MC[1] + 0.55 * math.sin(ang)
    XF = RF @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(ang + math.pi / 2, 4, 'Z')
    box('panel', -0.16, 0.16, -0.07, 0.07, z1m - 1.6, z1m - 0.1, bottom=True, tile=1.0)
    XF = RF
XF = RF @ Matrix.Translation((MC[0], MC[1] - 0.5, z0m + 2.6)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
cyl('panel', 0, 0, -0.08, 0.0, 0.42, seg=20)
face('panel', [(0.42 * math.cos(2 * math.pi * k / 20), 0.42 * math.sin(2 * math.pi * k / 20), 0.0) for k in range(20)], (0, 0, 1))
face('panel', [(0.42 * math.cos(2 * math.pi * k / 20), 0.42 * math.sin(2 * math.pi * k / 20), -0.08) for k in range(20)], (0, 0, -1))
XF = RF
bar('steel', (MC[0], MC[1], z1m), (MC[0], MC[1], z1m + 2.0), 0.04)

# the side porch: its own front plane (picture crop 'side_porch' mapped linearly)
SPX0, SPX1, SPYB = 2050, 2390, 1145          # its front face's ends, its floor line (picture px)
SW = 7.8
K2 = SW / (SPX1 - SPX0)       # (across: its face is foreshortened in the picture)
KZ2 = 6.1 / (SPX1 - SPX0)    # (up)
SB = CROPS['side_porch']
U_SP, V_SP0, V_SP1 = U_W0 - 0.9, -3.2, V_W


def side_uv(dx=0.0):
    def f(p):
        px, py = SPX0 + (p.x - U_SP + dx) / K2, SPYB - (p.z - FLOOR) / KZ2
        return ((px - SB[0]) / (SB[2] - SB[0]), 1 - (py - SB[1]) / (SB[3] - SB[1]))
    return f


Zs = lambda cy: FLOOR + (945 - cy) * KZ2           # crop row of the right view (grid crop at y 200) -> z
us = lambda cx: U_SP + (cx + 1250 - SPX0) * K2    # crop column -> u
S_IMP, S_TOP, S_WT, S_EAVE, S_RIDGE = Zs(828), Zs(622), Zs(562), Zs(530), Zs(486)
SBIG = [(us(895), 1.65), (us(1078), 1.45)]
SSMALL = [(us(992), 0.62)]
SCOLS = [us(c) for c in (820, 940, 1010, 1120)]
T_S = 0.6
XF = RF @ Matrix.Translation((0, V_SP0, 0))
wall('sideporch', 0.0, U_SP, U_SP + SW, S_IMP, S_WT,
     [dict(xc=x, w=w, top=S_TOP, zb=S_IMP, margin=0.08) for x, w in SBIG] + [dict(xc=x, w=w, top=Zs(735), zb=S_IMP, margin=0.08) for x, w in SSMALL],
     uv=side_uv(), rear='ochre', depth=T_S)
soffit(U_SP, U_SP + SW, [dict(xc=x, w=w, zb=S_IMP) for x, w in SBIG + SSMALL], S_IMP, T_S)
for x, w in SBIG:
    R = 0.56 * w; zj = S_TOP - R * (1 + math.sin(TH))
    ar, at, al = arch(x, zj, w)[0]
    scallops('capital', [(x + w / 2, S_IMP)] + ar + at[1:] + al[1:] + [(x - w / 2, S_IMP)], 0.0, 0.08, size=0.13)
XF = RF
for x in SCOLS:
    column(x, V_SP0 + T_S / 2, FLOOR, S_IMP, r=0.2)
column(U_SP + 0.3, V_W - 0.5, FLOOR, S_IMP, r=0.2)
# its sides: one arch each, the side face mapped on its first arch
for side in (0, 1):
    if side == 0: XF = RF @ Matrix.Translation((U_SP, V_W, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
    else: XF = RF @ Matrix.Translation((U_SP + SW, V_SP0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    L = V_W - V_SP0
    wall('sideporch', 0.0, 0.0, L, S_IMP, S_WT, [dict(xc=L / 2, w=1.6, top=S_TOP, zb=S_IMP, margin=0.1)],
         uv=side_uv(SBIG[0][0] - U_SP - L / 2 + U_SP), rear='ochre', depth=T_S)
    soffit(0.0, L, [dict(xc=L / 2, w=1.6, zb=S_IMP)], S_IMP, T_S)
XF = RF
# its back: the wing's wall, a dado, two carved doors
box('zellige', U_SP, U_SP + SW, V_W - 0.05, V_W, FLOOR, FLOOR + 1.25, tile=1.0)
for x, w in ((SBIG[0][0], 1.05), (SBIG[1][0], 0.9)):
    face('sdoor', [(x - w / 2, V_W - 0.07, FLOOR), (x + w / 2, V_W - 0.07, FLOOR), (x + w / 2, V_W - 0.07, FLOOR + 3.0), (x - w / 2, V_W - 0.07, FLOOR + 3.0)], (0, -1, 0),
         lambda p, x=x, w=w: ((p.x - x + w / 2) / w, (p.z - FLOOR) / 3.0))
face('eave', [(U_SP, V_SP0, S_WT - 0.15), (U_SP + SW, V_SP0, S_WT - 0.15), (U_SP + SW, V_W, S_WT - 0.15), (U_SP, V_W, S_WT - 0.15)], (0, 0, -1), tile=1.0)
cornice(U_SP, U_SP + SW, V_SP0, V_W, S_WT, S_EAVE, out_=0.55, every=0.38)
hip_roof(U_SP, U_SP + SW, V_SP0, V_W, S_EAVE, S_RIDGE - S_EAVE, over=0.6)

# --- The terrace: retaining wall, coping, railing, stairs, planters, shrubs, a lamp ------------------------
V_T = -4.3                    # the terrace's front edge (the railing just behind it)
U_T0, U_T1 = -1.2, U_W1 + 0.5
box('stone', U_T0, U_T1, V_T, V_W, 0, FLOOR - 0.08, tile=1.6, sides=(1, 1, 0, 1))
face('marble', [(U_T0, V_T, FLOOR - 0.08), (U_T1, V_T, FLOOR - 0.08), (U_T1, V_W, FLOOR - 0.08), (U_T0, V_W, FLOOR - 0.08)], (0, 0, 1), tile=1.2)
box('coping', U_T0, U_T1, V_T - 0.06, V_T + 0.3, FLOOR - 0.08, FLOOR + 0.05, bottom=True, tile=1.0)
# (the terrace joins the porch's floor: a wedge on its left)
STAIR = (2.6, 4.4)


def railing(u0, u1, v, z, h=1.05, panel=0.5):
    """A wrought-iron railing along u at v from z: posts, rails, each panel a square frame
    with an octagon ring and a cross inside."""
    bar('iron', (u0, v, z + h), (u1, v, z + h), 0.07, 0.06)
    bar('iron', (u0, v, z + 0.12), (u1, v, z + 0.12), 0.05, 0.04)
    n = max(1, int(round((u1 - u0) / panel)))
    pw = (u1 - u0) / n
    for i in range(n + 1):
        x = u0 + i * pw
        big = i % 4 == 0
        bar('iron', (x, v, z), (x, v, z + h + (0.12 if big else 0)), 0.09 if big else 0.035)
        if big:
            box('iron', x - 0.08, x + 0.08, v - 0.08, v + 0.08, z + h + 0.12, z + h + 0.18, bottom=True, tile=1.0)
    for i in range(n):
        cx = u0 + (i + 0.5) * pw
        zc = z + 0.12 + (h - 0.12) / 2
        hs = min(pw, h - 0.12) / 2 - 0.05
        corners = [(cx - hs, zc - hs), (cx + hs, zc - hs), (cx + hs, zc + hs), (cx - hs, zc + hs)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            bar('iron', (a[0], v, a[1]), (b[0], v, b[1]), 0.022, 0.02)
        r = hs * 0.72
        oc = [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), zc + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
        for a, b in zip(oc, oc[1:] + oc[:1]):
            bar('iron', (a[0], v, a[1]), (b[0], v, b[1]), 0.02, 0.02)
        bar('iron', (cx - hs, v, zc), (cx + hs, v, zc), 0.016, 0.016)
        bar('iron', (cx, v, zc - hs), (cx, v, zc + hs), 0.016, 0.016)


RAIL_V = V_T + 0.15
railing(U_T0 + 0.1, STAIR[0], RAIL_V, FLOOR + 0.05)
railing(STAIR[1], U_T1 - 0.1, RAIL_V, FLOOR + 0.05)
# the small stair down to the street, its two cheek walls
for i in range(5):
    z1 = FLOOR * (5 - i) / 5
    box('marble', STAIR[0], STAIR[1], V_T - 0.33 * (i + 1), V_T - 0.33 * i + (0.3 if i == 0 else 0), 0, z1, tile=1.0, sides=(1, 0, 0, 0))
for x0 in (STAIR[0] - 0.3, STAIR[1]):
    box('stone', x0, x0 + 0.3, V_T - 1.7, V_T, 0, FLOOR + 0.1, tile=1.6)
# the side stair at the right end: along the terrace, down to the street, its railing
SS0 = U_T1
for i in range(6):
    z1 = FLOOR * (6 - i) / 6
    box('marble', SS0 + 0.32 * i, SS0 + 0.32 * (i + 1), V_T + 0.2, V_T + 1.6, 0, z1, tile=1.0, sides=(1, 1, 1, 0))
box('stone', SS0, SS0 + 2.2, V_T + 1.6, V_W + 0.6, 0, FLOOR + 0.25, tile=1.6)
for k in range(5):
    a = (SS0 + 0.32 * k, V_T + 0.25, FLOOR * (6 - k) / 6 + 0.05)
    b = (SS0 + 0.32 * (k + 1), V_T + 0.25, FLOOR * (5 - k) / 6 + 0.05)
    bar('iron', (a[0], a[1], a[2] + 1.0), (b[0], b[1], b[2] + 1.0), 0.06, 0.05)
    bar('iron', (a[0], a[1], a[2]), (a[0], a[1], a[2] + 1.0), 0.035)
# planters at the wall's foot (stepped big ones by the stair), their shrubs
PL = [(U_T0 + 0.1, STAIR[0] - 0.35, 1.7, True), (STAIR[1] + 0.35, STAIR[1] + 3.6, 1.7, True),
      (11.0, 12.9, 1.0, False), (16.6, 18.4, 1.0, False), (22.6, 24.0, 1.0, False)]
for k, (u0, u1, d, big) in enumerate(PL):
    box('stone', u0, u1, V_T - d, V_T, 0, 0.75 if big else 0.42, tile=1.6)
    box('coping', u0 - 0.04, u1 + 0.04, V_T - d - 0.04, V_T, (0.75 if big else 0.42), (0.75 if big else 0.42) + 0.07, bottom=True, tile=1.0)
    if big:
        box('stone', u0 + 0.3, u1 - 0.3, V_T - d * 0.5, V_T, 0.75, 1.25, tile=1.6)
    n = max(1, int((u1 - u0) / 1.1))
    for j in range(n):
        uc = u0 + (j + 0.5) * (u1 - u0) / n
        shrub((uc, V_T - d / 2, 0.82 if big else 0.49), 0.55 if big else 0.45, k * 10 + j)
for k, u in enumerate((4.0, 5.4, 9.6, 10.7, 14.7)):        # shrubs on the terrace by the bays
    shrub((u, -1.2, FLOOR), 0.6 if k % 2 else 0.75, 100 + k, n=9)
# the street lamp
LP = (14.4, V_T + 0.6)
cyl('steel', LP[0], LP[1], FLOOR, FLOOR + 8.2, 0.08, seg=10)
bar('steel', (LP[0], LP[1], FLOOR + 8.2), (LP[0] + 1.6, LP[1] - 0.5, FLOOR + 8.6), 0.07)
box('lamp', LP[0] + 1.35, LP[0] + 1.95, LP[1] - 0.75, LP[1] - 0.3, FLOOR + 8.35, FLOOR + 8.55, bottom=True, tile=1.0)
XF = Matrix.Identity(4)

# the strip of terrace between the porch and the turned frame (a wedge, same height)
pA = RF @ Vector((U_T0, V_T, 0)); pB = RF @ Vector((U_T0, V_W, 0))
face('marble', [(W_P, -0.4, FLOOR - 0.08), (pA.x, pA.y, FLOOR - 0.08), (pB.x, pB.y, FLOOR - 0.08), (W_P, D_P, FLOOR - 0.08)], (0, 0, 1), tile=1.2)
face('stone', [(W_P, -0.4, 0), (pA.x, pA.y, 0), (pA.x, pA.y, FLOOR - 0.08), (W_P, -0.4, FLOOR - 0.08)], (0, -1, 0), tile=1.6)

# --- Reference points (for the camera solve) ------------------------------------------------------------
G = lambda u, v, z: tuple(RF @ Vector((u, v, z)))
REF = {
    'porch_wall_top_l': (0.0, 0.0, Z_WT), 'porch_wall_top_r': (W_P, 0.0, Z_WT),
    'col_foot_l': (COLS[0], T_P / 2 - 0.3, FLOOR), 'col_foot_r': (COLS[-1], T_P / 2 - 0.3, FLOOR),
    'big_arch1_top': (BIG[0][0], 0.0, Z_BIG), 'big_arch2_top': (BIG[1][0], 0.0, Z_BIG),
    'eave_l': (-0.8, -0.8, Z_EAVE), 'eave_r': (W_P + 0.8, -0.8, Z_EAVE),
    'minaret_top': (MX, MY, LT3 + 2.3), 'minaret_shaft_tl': (MX - 1.9, MY - 1.9, MH),
    'bay1_top_l': G(0.0, -0.15, BAYS[0]), 'bay2_top_l': G(BAY, -0.15, BAYS[1]), 'bay3_top_r': G(3 * BAY - 0.9, -0.75, BAYS[2]),
    'win1_bot_l': G(1.37, 0.25, FLOOR + 0.6), 'side_porch_top_l': G(U_SP, V_SP0, S_WT), 'side_porch_foot_r': G(U_SP + SW, V_SP0, FLOOR),
    'dome_top': G(DC[0], DC[1], H_W + 3.1), 'mast_top': G(MC[0], MC[1], z1m + 2.0), 'wing_top_r': G(U_W1, V_W, H_W),
    'rail_top_bay1': G(1.5, RAIL_V, FLOOR + 1.1), 'terrace_foot_mid': G(14.0, V_T, 0.0),
}
if REFS: json.dump(REF, open(REFS, 'w'), indent=1)

# --- Objects, export ----------------------------------------------------------------------------------
root = bpy.data.objects.new('mosquee_quartier', None); coll.objects.link(root)
nf = 0
for key, bm in meshes.items():
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    me = bpy.data.meshes.new('mqq_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('mqq_' + key, me); coll.objects.link(o); o.parent = root
    nf += len(me.polygons)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written', out, nf, 'faces', os.path.getsize(out) // 1000, 'kB')

# --- Render sheet -------------------------------------------------------------------------------------------
if RENDER:
    import numpy as np
    sc = bpy.context.scene
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 0.85
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 3.6; sun.data.angle = 0.03
    sun.rotation_euler = Vector((0.55, 0.65, -0.75)).to_track_quat('-Z', 'Y').to_euler()
    meshes.clear()
    face('marble', [(-40, -40, -0.01), (70, -40, -0.01), (70, 50, -0.01), (-40, 50, -0.01)], (0, 0, 1), tile=4.0)
    bm = meshes.pop('marble'); me = bpy.data.meshes.new('ground'); bm.to_mesh(me); me.materials.append(MATS['marble'])
    coll.objects.link(bpy.data.objects.new('ground', me))
    lamp = bpy.data.objects.new('porchlight', bpy.data.lights.new('porchlight', 'AREA')); coll.objects.link(lamp)
    lamp.data.energy = 900; lamp.data.size = 10; lamp.data.color = (1.0, 0.85, 0.65)
    lamp.location = (W_P / 2, D_P / 2, Z_WT - 0.6)        # (the bounce under the porch's ceiling, as in the picture)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
    W, H = 1376, 768
    sc.render.resolution_x, sc.render.resolution_y = W, H
    c = json.load(open(CAMERA))
    shots = []
    # 1: the picture's viewpoint (solved camera: location, rotation matrix columns, focal in px of 2752)
    cam.location = c['loc']
    cam.rotation_euler = Matrix(c['rot']).to_euler()
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
    cam.data.lens = c['f'] / 2752 * 36.0
    views = [('pic', None)]
    views += [('aerial', ((-24, -42, 30), (14, 8, 4), 24)), ('close', ((19, -9.5, 2.2), (6, 2, 7.5), 20)), ('close2', ((2.5, -6.5, 1.8), (6.5, 4, 5.5), 18))]
    for name, v in views:
        if v:
            loc, tgt, lens = v
            cam.location = loc; cam.data.lens = lens
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        p = RENDER.replace('.png', f'_{name}.png'); sc.render.filepath = os.path.abspath(p)
        bpy.ops.render.render(write_still=True)
        shots.append(p)
    load = lambda p: np.array(bpy.data.images.load(os.path.abspath(p)).pixels[:], np.float32).reshape(H, W, 4)
    pic = bpy.data.images.load(PICTURE); pic.scale(W, H)
    P = np.array(pic.pixels[:], np.float32).reshape(H, W, 4)
    S = [load(p) for p in shots]
    blend = 0.5 * P + 0.5 * S[0]
    row0 = np.concatenate([P, S[0], blend], 1)
    row1 = np.concatenate([S[1], S[2], S[3]], 1)
    canvas = np.concatenate([row1, row0], 0)        # (rows bottom up)
    o = bpy.data.images.new('cmp', 3 * W, 2 * H); o.pixels.foreach_set(canvas.ravel())
    o.filepath_raw = os.path.abspath(RENDER); o.file_format = 'PNG'; o.save()
    for p in shots: os.remove(os.path.abspath(p))
    print('rendered', RENDER)
