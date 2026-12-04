"""Frozen analytic helpers from tools/build_mosquee_hassan2.py.
Only function definitions are reused; the old scene and measurements are not run.
The build injects its own reference frame, materials, BMesh store and face writer.
Source SHA256: 1685adb762f5909681c081d84d1f29ddff5fdec5068f96c40089a2a954fb599d
"""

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

def plain_side(length, x_from):
    """A side wall in the local frame (its face at y = 0, facing -y, from x_from over length)."""
    ops = []
    x = x_from + 4.0
    k = 0
    while x + 4.0 < x_from + length:
        big = k % 4 == 2
        ops.append(dict(xc=x + (3.5 if big else 2.4), w=6.5 if big else 4.4, top=20.0 if big else 12.5, zb=0.0, depth=1.2,
                        back='stone_d', margin=0.6))
        x += 9.0 if big else 6.6
        k += 1
    wall('stone', 0.0, x_from, x_from + length, 0, WALL_H, ops)
    for o in ops:
        if o['w'] > 6:
            zj = o['top'] - 0.912 * o['w']
            ring('stone', 0.0, o['xc'], zj + 0.56 * o['w'] * math.sin(TH), 0.56 * o['w'] + 0.6, 0.56 * o['w'] + 1.8, -0.2, math.pi + 0.2, 0.4)
    box('stone', x_from - 0.4, x_from + length + 0.4, -1.2, 0.0, WALL_H - 1.2, WALL_H, back=False, bottom=True)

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
