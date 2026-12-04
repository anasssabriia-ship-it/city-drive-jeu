"""Kit « villa côtière » (Blender, bmesh) : pièces réutilisables pour les zones villa, d'après la planche de
l'utilisateur (tools/villa_cotiere/reference.png, 2026-11-07). Importé par build.py et plants.py.
Conventions : mètres, z vers le haut, z 0 = chaussée ; façade côté rue vers -y. Une pièce = un ou plusieurs objets,
un matériau par texture (assets/villa_cotiere/tex, textures.py)."""
import bpy, bmesh, math, random
from pathlib import Path
from mathutils import Vector, Matrix, noise

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / 'assets/villa_cotiere/tex'
_mats = {}
GRIME = None      # (matériau pied de mur, matériau coulures) : posé par build.py

# --------------------------------------------------------------------------------------------------- matériaux
def mat(name, tex=None, color=None, rough=0.85, alpha=False, emit=None, metal=0.0, gain=None, normal=None, orm=None,
        nstrength=1.0, blend=False):
    """Matériau glTF : couleur (image ou teinte), relief (normal GL), ORM (G rugosité, B métal), transparence
    découpée (alpha, -> MASK) ou fondue (blend, -> BLEND : salissures)."""
    key = name
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if color: b.inputs['Base Color'].default_value = (*color, 1)
    img = lambda f, data=False: _img(f, data)
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tex)
        L(t.outputs['Color'], b.inputs['Base Color'])
        if alpha or blend:
            if blend:
                L(t.outputs['Alpha'], b.inputs['Alpha'])
                try: m.surface_render_method = 'BLENDED'
                except Exception: m.blend_method = 'BLEND'
            else:
                r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
                L(t.outputs['Alpha'], r.inputs[0]); L(r.outputs[0], b.inputs['Alpha'])
                try: m.surface_render_method = 'DITHERED'
                except Exception: m.blend_method = 'CLIP'
            m.use_backface_culling = False
    if normal:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(normal, True)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstrength
        L(t.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    if orm:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(orm, True)
        sp = nt.nodes.new('ShaderNodeSeparateColor'); L(t.outputs['Color'], sp.inputs[0])
        L(sp.outputs[1], b.inputs['Roughness'])
        if metal: L(sp.outputs[2], b.inputs['Metallic'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.0
    _mats[key] = m
    return m

def _img(f, data=False):
    im = bpy.data.images.load(str(TEX / f), check_existing=True)
    if data: im.colorspace_settings.name = 'Non-Color'
    return im

def grime(M, m_base, m_streak, a, b, z_ground, z_top, base_h=0.45, streak_h=0.55, off=0.012, faces=('out',)):
    """Salissures d'un mur (a -> b, face rue à droite) : bande au pied, coulures sous le haut (chaperon, corniche)."""
    A, d, n, L = seg_frame(a, b)
    for side in faces:
        nn = n if side == 'out' else -n; t = off if side == 'out' else -off
        for m, z0, z1 in ((m_base, z_ground, z_ground + base_h), (m_streak, z_top - streak_h, z_top)):
            if m is None or z1 - z0 < 0.05: continue
            bm_ = M.bm(m); uv = bm_.loops.layers.uv.active
            P = lambda s, z: bm_.verts.new(A + d * s + nn * abs(t) + Vector((0, 0, z)))
            f = bm_.faces.new([P(0, z0), P(L, z0), P(L, z1), P(0, z1)]); f.normal_update()
            if f.normal.dot(nn) < 0: f.normal_flip()
            for l in f.loops:      # v = 0 au bas de la bande (= bas de l'image) ; u : tuile de 4 m
                c = l.vert.co
                l[uv].uv = ((c - A).dot(d) / 4.0, (c.z - z0) / (z1 - z0))

# --------------------------------------------------------------------------------------------------- maillages
class Mesh:
    """Accumulateur bmesh par matériau ; to_objects() crée un objet par matériau."""
    def __init__(self, name):
        self.name = name; self.parts = {}
    def bm(self, m):
        if m.name not in self.parts:
            b = bmesh.new(); b.loops.layers.uv.new('UVMap'); self.parts[m.name] = (m, b)
        return self.parts[m.name][1]
    def quad(self, m, pts, uvs=None, smooth=False):
        b = self.bm(m); uv = b.loops.layers.uv.active
        vs = [b.verts.new(p) for p in pts]
        f = b.faces.new(vs); f.smooth = smooth
        if uvs:
            for l, t in zip(f.loops, uvs): l[uv].uv = t
        return f
    def to_objects(self, coll=None):
        objs = []
        for mname, (m, b) in self.parts.items():
            me = bpy.data.meshes.new(f'{self.name}_{mname}'); b.to_mesh(me); b.free()
            me.materials.append(m)
            o = bpy.data.objects.new(f'{self.name}_{mname}', me)
            (coll or bpy.context.scene.collection).objects.link(o); objs.append(o)
        self.parts = {}
        return objs

def box_uv(b, scale=1.0, faces=None, off=(0, 0)):
    """UV « boîte » en mètres : chaque face projetée sur le plan de sa normale dominante (1 m = 1/scale de tuile)."""
    uv = b.loops.layers.uv.active
    for f in (faces or b.faces):
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 0: u, v = c.y * (1 if n.x > 0 else -1), c.z
            elif ax == 1: u, v = c.x * (-1 if n.y > 0 else 1), c.z
            else: u, v = c.x, c.y
            l[uv].uv = ((u + off[0]) / scale, (v + off[1]) / scale)

def add_box(M, m, x0, y0, z0, x1, y1, z1, scale=1.0, skip=()):
    """Boîte alignée (faces listées dans skip omises : 'bottom', 'top', '-x', '+x', '-y', '+y')."""
    b = M.bm(m); uv = b.loops.layers.uv.active
    P = lambda x, y, z: b.verts.new((x, y, z))
    faces = {
        'bottom': [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
        'top': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        '-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
        '+y': [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
        '-x': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
        '+x': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
    }
    made = []
    for k, pts in faces.items():
        if k in skip: continue
        made.append(b.faces.new([P(*p) for p in pts]))
    for f in made: f.normal_update()
    box_uv(b, scale, made)
    return made

def prism(M, m, outline, z0, z1, scale=1.0, cap_top=True, cap_bottom=False):
    """Prisme droit sur un contour (liste de (x, y) dans le sens trigonométrique)."""
    b = M.bm(m); n = len(outline); made = []
    lo = [b.verts.new((x, y, z0)) for x, y in outline]; hi = [b.verts.new((x, y, z1)) for x, y in outline]
    for i in range(n):
        j = (i + 1) % n; made.append(b.faces.new([lo[i], lo[j], hi[j], hi[i]]))
    if cap_top: made.append(b.faces.new(hi))
    if cap_bottom: made.append(b.faces.new(list(reversed(lo))))
    for f in made: f.normal_update()
    box_uv(b, scale, made)
    return made

# --------------------------------------------------------------------------------------------------- végétation
def lumpy(M, m, centre, radii, rng, sub=3, amp=0.12, freq=1.6, flat_bottom=True, scale=1.0, squash_top=0.0):
    """Masse végétale : icosphère déformée par du bruit (buisson rond, massif), UV boîte."""
    b = M.bm(m)
    tmp = bmesh.new(); bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=1.0)
    seed = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
    cx, cy, cz = centre; rx, ry, rz = radii
    for v in tmp.verts:
        d = v.co.normalized()
        n = noise.noise(d * freq + seed) * 0.7 + noise.noise(d * freq * 3.1 + seed) * 0.3
        k = 1 + amp * n
        z = d.z
        if squash_top and z > 0.5: z = 0.5 + (z - 0.5) * (1 - squash_top)
        v.co = Vector((cx + d.x * rx * k, cy + d.y * ry * k, cz + z * rz * k))
        if flat_bottom and v.co.z < cz - rz * 0.55: v.co.z = cz - rz * 0.55 + (v.co.z - (cz - rz * 0.55)) * 0.15
    me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free()
    vm = [b.verts.new(v.co) for v in me.vertices]
    made = []
    for p in me.polygons:
        f = b.faces.new([vm[i] for i in p.vertices]); f.smooth = True; made.append(f)
    bpy.data.meshes.remove(me)
    for f in made: f.normal_update()
    box_uv(b, scale, made)
    return made

def hedge(M, m, x0, y0, z0, x1, y1, z1, rng, cell=0.55, amp=0.06, round_top=0.18, scale=0.85, wave=0.0):
    """Haie taillée : boîte subdivisée, arêtes du haut arrondies, surface bosselée (bruit), UV boîte."""
    b = M.bm(m)
    # grille par face, pas réel ~cell dans chaque direction (pas de dessous), sommets des arêtes soudés ensuite
    tmp = bmesh.new()
    nx = max(2, round((x1 - x0) / cell)); ny = max(2, round((y1 - y0) / cell)); nz = max(2, round((z1 - z0) / cell))
    def grid(origin, du, dv, nu, nv):
        vs = [[tmp.verts.new(Vector(origin) + Vector(du) * (i / nu) + Vector(dv) * (j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                tmp.faces.new([vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]])
    # (coordonnées 0..1 de la boîte unité centrée : -0.5..0.5)
    h = -0.5
    grid((h, h, -h), (1, 0, 0), (0, 1, 0), nx, ny)                 # dessus
    grid((h, h, h), (0, 0, 1), (1, 0, 0), nz, nx)                  # -y
    grid((-h, -h, h), (0, 0, 1), (-1, 0, 0), nz, nx)               # +y
    grid((h, -h, h), (0, 0, 1), (0, -1, 0), nz, ny)                # -x
    grid((-h, h, h), (0, 0, 1), (0, 1, 0), nz, ny)                 # +x
    bmesh.ops.remove_doubles(tmp, verts=tmp.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
    seed = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    for v in tmp.verts:
        u = v.co + Vector((0.5, 0.5, 0.5))          # 0..1
        p = Vector((x0 + u.x * sx, y0 + u.y * sy, z0 + u.z * sz))
        # arrondi des arêtes du haut (profil quart de cercle de rayon round_top)
        r = round_top
        if r > 0:
            for ax, lo, hi in ((0, x0, x1), (1, y0, y1)):
                c = p[ax]; dc = min(c - lo, hi - c); sgn = 1 if c - lo < hi - c else -1
                if dc < 1e-4 and p.z > z1 - r:                        # face de côté, bande du haut : rentrée
                    t = (p.z - (z1 - r)) / r; p[ax] += sgn * r * (1 - math.sqrt(max(0, 1 - t * t)))
                elif dc < r and p.z > z1 - 1e-4:                      # dessus, près du bord : abaissé
                    t = (r - dc) / r; p.z -= r * (1 - math.sqrt(max(0, 1 - t * t)))
        n = noise.noise(p * 1.7 + seed) * 0.65 + noise.noise(p * 5.3 + seed) * 0.35
        d = Vector((0 if 0.001 < u.x < 0.999 else (1 if u.x > 0.5 else -1),
                    0 if 0.001 < u.y < 0.999 else (1 if u.y > 0.5 else -1),
                    1 if u.z > 0.999 else 0))
        if d.length == 0 and u.z > 0.5: d = Vector((0, 0, 1))
        if p.z > z0 + 0.02 and d.length: p += d.normalized() * amp * n
        if wave and p.z > z0 + 0.02:      # dessus ondulé (massifs libres, pas taillés)
            w = noise.noise(Vector((p.x * 0.9, p.y * 0.9, 0)) + seed) * 0.7 + noise.noise(Vector((p.x * 2.3, p.y * 2.3, 1)) + seed) * 0.3
            p.z = z0 + (p.z - z0) * (1 + wave * w)
        v.co = p
    me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free()
    vm = [b.verts.new(v.co) for v in me.vertices]; made = []
    for p in me.polygons:
        if all(me.vertices[i].co.z < z0 + 1e-4 for i in p.vertices): continue        # pas de dessous
        f = b.faces.new([vm[i] for i in p.vertices]); f.smooth = True; made.append(f)
    bpy.data.meshes.remove(me)
    for f in made: f.normal_update()
    box_uv(b, scale, made)
    return made

def ribbon(M, m, pts, side_vecs, ups, half_w, fold, u_range=(0.0, 1.0), v_range=(0.0, 1.0)):
    """Ruban plié en V le long d'une courbe (palme, rameau) : 3 sommets par section (bord, milieu, bord)."""
    b = M.bm(m); uv = b.loops.layers.uv.active
    n = len(pts); rows = []
    for i, (p, s, up) in enumerate(zip(pts, side_vecs, ups)):
        w = half_w[i] if isinstance(half_w, (list, tuple)) else half_w
        l = p - s * w * math.cos(fold) + up * w * math.sin(fold)
        r = p + s * w * math.cos(fold) + up * w * math.sin(fold)
        rows.append((b.verts.new(l), b.verts.new(p), b.verts.new(r)))
    made = []
    for i in range(n - 1):
        v0 = v_range[0] + (v_range[1] - v_range[0]) * i / (n - 1); v1 = v_range[0] + (v_range[1] - v_range[0]) * (i + 1) / (n - 1)
        us = (u_range[0], (u_range[0] + u_range[1]) / 2, u_range[1])
        for k in range(2):
            f = b.faces.new([rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]])
            for l, t in zip(f.loops, ((us[k], v0), (us[k + 1], v0), (us[k + 1], v1), (us[k], v1))): l[uv].uv = t
            f.smooth = True; made.append(f)
    return made

def tube(M, m, pts, radii, sides=10, u_rep=2.0, v_scale=1.0, cap=True):
    """Tube le long de points (tronc, mât) ; v = longueur / v_scale."""
    b = M.bm(m); uv = b.loops.layers.uv.active
    rings = []; L = 0.0; prev = None; vs = []
    for i, p in enumerate(pts):
        if prev is not None: L += (p - prev).length
        prev = p; vs.append(L / v_scale)
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))).normalized(); c = t.cross(a)
        rings.append([b.verts.new(p + (a * math.cos(2 * math.pi * k / sides) + c * math.sin(2 * math.pi * k / sides)) * radii[i]) for k in range(sides)])
    made = []
    for i in range(len(pts) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = b.faces.new([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
            u0, u1 = k / sides * u_rep, (k + 1) / sides * u_rep
            for l, t in zip(f.loops, ((u0, vs[i]), (u1, vs[i]), (u1, vs[i + 1]), (u0, vs[i + 1]))): l[b.loops.layers.uv.active].uv = t
            f.smooth = True; made.append(f)
    if cap:
        made.append(b.faces.new(rings[-1]))
    for f in made: f.normal_update()
    return made

def palm_canary(M, rng, base=(0, 0, 0), trunk_h=6.0, n_fronds=56, frond_len=4.0, lean=(0.0, 0.0), dates=True, segs=8, sides=14):
    """Palmier des Canaries (planche : tronc épais en losanges, couronne ronde et dense, grappes de dattes oranges)."""
    mt = mat('palmier_tronc', 'tronc_palmier.jpg', rough=0.95, normal='tronc_palmier_n.jpg', nstrength=1.2)
    mf = mat('palmier_palme', 'palme.png', rough=0.8, alpha=True)
    md = mat('palmier_dattes', 'dattes.jpg', rough=0.7)
    B = Vector(base)
    # tronc : légère courbe, renflement en haut (« ananas » des bases de palmes)
    pts, rad = [], []
    for i in range(13):
        t = i / 12
        p = B + Vector((lean[0] * t * t * trunk_h, lean[1] * t * t * trunk_h, t * trunk_h))
        r = 0.37 - 0.03 * t + (0.22 * math.sin((t - 0.82) / 0.18 * math.pi / 2) if t > 0.82 else 0) + (0.08 * (1 - t / 0.08) if t < 0.08 else 0)
        pts.append(p); rad.append(r * rng.uniform(0.97, 1.03))
    top = pts[-1] + Vector((0, 0, 0.25)); pts.append(top); rad.append(0.30)
    tube(M, mt, pts, rad, sides=sides, u_rep=3.0, v_scale=2.6)
    # couronne : 3 étages de palmes (montantes, horizontales, retombantes)
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(n_fronds):
        f = i / (n_fronds - 1)
        az = i * golden + rng.uniform(-0.15, 0.15)
        # planche : palmes raides ; le haut de la couronne monte (55-80°), le milieu s'ouvre, le bas retombe
        if f < 0.3: el, droop, L = rng.uniform(52, 72), rng.uniform(30, 52), frond_len * rng.uniform(0.85, 1.0)
        elif f < 0.68: el, droop, L = rng.uniform(22, 42), rng.uniform(48, 72), frond_len * rng.uniform(0.95, 1.08)
        else: el, droop, L = rng.uniform(-6, 14), rng.uniform(58, 85), frond_len * rng.uniform(0.92, 1.05)
        d0 = Vector((math.cos(az), math.sin(az), 0))
        start = top + d0 * 0.22 + Vector((0, 0, -0.35 * f))
        P, S, U = [], [], []
        p = start.copy(); ds = L / segs
        for k in range(segs + 1):
            s = k / segs
            e = math.radians(el - droop * s ** 1.35)
            dirv = (d0 * math.cos(e) + Vector((0, 0, math.sin(e)))).normalized()
            side = dirv.cross(Vector((0, 0, 1))).normalized()
            up = side.cross(dirv).normalized()
            twist = math.radians(rng.uniform(-8, 8)) * s
            side, up = side * math.cos(twist) + up * math.sin(twist), up * math.cos(twist) - side * math.sin(twist)
            P.append(p.copy()); S.append(side); U.append(up)
            p += dirv * ds
        ribbon(M, mf, P, S, U, [0.56 * L / 2.8] * (segs + 1), -math.radians(rng.uniform(16, 28)))   # folioles qui pendent (∧)
    if dates:   # grappes oranges sous la couronne (planche : jaune-orangé) : pendeloques allongées, serrées
        for i in range(rng.randint(4, 7)):
            az = rng.uniform(0, 2 * math.pi); d0 = Vector((math.cos(az), math.sin(az), 0))
            c = top + d0 * rng.uniform(0.38, 0.5) + Vector((0, 0, -rng.uniform(0.5, 0.75)))
            for j in range(3):
                cj = c + Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), -j * 0.12))
                lumpy(M, md, cj, (rng.uniform(0.06, 0.09), rng.uniform(0.06, 0.09), rng.uniform(0.15, 0.22)), rng, sub=2, amp=0.25, freq=4.0, flat_bottom=False, scale=0.4)
    return top

def norfolk_pine(M, rng, base=(0, 0, 0), h=14.0, bare=0.32, branch_max=3.2, whorl=6, cards=2, nseg=6, tier=1.0):
    """Pin de Norfolk (Araucaria) de la planche : tronc droit, étages de branches horizontales bien séparés, chaque
    étage touffu (rameaux en cordes qui retombent), silhouette la plus large vers le tiers bas de la couronne."""
    mt = mat('pin_ecorce', 'r_ecorce.jpg', rough=0.95, normal='r_ecorce_n.jpg', orm='r_ecorce_orm.jpg')
    mr = mat('pin_rameau', 'rameau_pin.png', rough=0.85, alpha=True)
    B = Vector(base)
    pts = [B + Vector((0, 0, h * t / 10)) for t in range(11)]
    tube(M, mt, pts, [0.28 * (1 - t / 10) + 0.03 for t in range(11)], sides=10, u_rep=2, v_scale=2.0)
    z = h * bare; k = 0; golden = math.pi * (3 - math.sqrt(5))
    while z < h - 0.3:
        t = (z - h * bare) / (h * (1 - bare))
        L0 = branch_max * (1 - t) ** 0.75 * (0.7 + 0.3 * min(1, t / 0.2)) + 0.3
        for j in range(whorl):
            if rng.random() < 0.12 and t < 0.8: continue
            L = L0 * rng.uniform(0.8, 1.1); eb = -6 + 22 * t + rng.uniform(-7, 7)
            az = 2 * math.pi * j / whorl + k * golden + rng.uniform(-0.15, 0.15)
            d0 = Vector((math.cos(az), math.sin(az), 0))
            n = nseg; P, S, U = [], [], []
            p = B + Vector((0, 0, z)) + d0 * 0.1
            for i in range(n + 1):
                s_ = i / n
                e = math.radians(eb - 6 * math.sin(s_ * math.pi) + 26 * s_ ** 3)   # creux puis bout relevé
                dirv = (d0 * math.cos(e) + Vector((0, 0, math.sin(e)))).normalized()
                side = dirv.cross(Vector((0, 0, 1))).normalized(); up = side.cross(dirv).normalized()
                P.append(p.copy()); S.append(side); U.append(up); p += dirv * (L / n)
            # bras de feuillage : carte « fougère » pliée en V (dessus) + carte retombante (dessous), branche nue au départ
            if cards > 1: tube(M, mt, P[:3], [0.06, 0.045, 0.035], sides=5, u_rep=1, v_scale=1.0, cap=False)
            W = 0.74 * min(1.0, 0.55 + L / 3.2)
            hw = [W * (0.35 + 0.65 * math.sin(min(1.0, i / n * 0.8 + 0.22) * math.pi)) for i in range(n + 1)]
            _branch_card(M, mr, P, S, U, hw, math.radians(rng.uniform(12, 24)))
            if cards > 1:
                _branch_card(M, mr, [q + Vector((0, 0, -0.07)) for q in P], S, U, [w * 0.85 for w in hw], math.radians(-38))
                _branch_card(M, mr, [q + Vector((0, 0, 0.09)) for q in P[1:]], S[1:], U[1:], [w * 0.7 for w in hw[1:]], math.radians(42))
        z += (0.85 - 0.42 * t) * tier + rng.uniform(-0.06, 0.06); k += 1
    # flèche (pousse du sommet)
    _branch_card(M, mr, [B + Vector((0, 0, h - 0.6 + 0.15 * i)) for i in range(5)], [Vector((1, 0, 0))] * 5, [Vector((0, -1, 0))] * 5, [0.18, 0.16, 0.13, 0.09, 0.04], 0.0)
    return B + Vector((0, 0, h))

def tuft(M, m, c, dirv, size, rng):
    """Touffe de rameaux : 3 cartes croisées le long de dirv (dessus, deux obliques retombantes)."""
    b = M.bm(m); uv = b.loops.layers.uv.active
    side = dirv.cross(Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(dirv).normalized()
    L = size * 1.25; W = size * 0.5
    for ang in (rng.uniform(-12, 12), rng.uniform(-60, -40), rng.uniform(40, 60)):
        a = math.radians(ang); s2 = side * math.cos(a) + up * math.sin(a)
        if ang > 20: s2 = side * math.cos(a) - up * math.sin(a) * 1.0; s2 = -s2.normalized() if s2.z > 0 else s2
        p0 = c - dirv * L / 2; p1 = c + dirv * L / 2
        vs = [b.verts.new(p0 - s2 * W), b.verts.new(p1 - s2 * W), b.verts.new(p1 + s2 * W), b.verts.new(p0 + s2 * W)]
        f = b.faces.new(vs); f.smooth = True
        for l, t in zip(f.loops, ((0.05, 0), (0.95, 0), (0.95, 1), (0.05, 1))): l[uv].uv = t

def _branch_card(M, m, P, S, U, hw, fold):
    """Carte de rameau : la texture rameau_pin.png a la branche suivant u (horizontale) -> u le long, v en travers."""
    b = M.bm(m); uv = b.loops.layers.uv.active
    rows = []
    for p, s, up, w in zip(P, S, U, hw):
        rows.append((b.verts.new(p - s * w * math.cos(fold) + up * w * math.sin(fold)), b.verts.new(p),
                     b.verts.new(p + s * w * math.cos(fold) + up * w * math.sin(fold))))
    n = len(P)
    for i in range(n - 1):
        u0, u1 = i / (n - 1), (i + 1) / (n - 1)
        for k, (va, vb) in enumerate(((0.0, 0.5), (0.5, 1.0))):
            f = b.faces.new([rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]])
            for l, t in zip(f.loops, ((u0, va), (u0, vb), (u1, vb), (u1, va))): l[uv].uv = t
            f.smooth = True

# --------------------------------------------------------------------------------------------------- architecture
def seg_frame(a, b):
    """Repère d'un segment de mur (a -> b) : direction, normale côté rue (à droite en allant de a vers b)."""
    a = Vector((a[0], a[1], 0)); b = Vector((b[0], b[1], 0)); d = (b - a); L = d.length; d /= L
    n = Vector((d.y, -d.x, 0))
    return a, d, n, L

def obox(M, m, a, d, n, s0, s1, t0, t1, z0, z1, scale=1.0, skip=()):
    """Boîte orientée sur un repère de segment : s le long, t vers l'extérieur (rue), z en hauteur."""
    b = M.bm(m)
    P = lambda s, t, z: b.verts.new(a + d * s + n * t + Vector((0, 0, z)))
    F = {'bottom': [(s0, t0, z0), (s0, t1, z0), (s1, t1, z0), (s1, t0, z0)],
         'top': [(s0, t0, z1), (s1, t0, z1), (s1, t1, z1), (s0, t1, z1)],
         'out': [(s1, t1, z0), (s0, t1, z0), (s0, t1, z1), (s1, t1, z1)],
         'in': [(s0, t0, z0), (s1, t0, z0), (s1, t0, z1), (s0, t0, z1)],
         'start': [(s0, t1, z0), (s0, t0, z0), (s0, t0, z1), (s0, t1, z1)],
         'end': [(s1, t0, z0), (s1, t1, z0), (s1, t1, z1), (s1, t0, z1)]}
    made = []
    for k, pts in F.items():
        if k in skip: continue
        f = b.faces.new([P(*p) for p in pts]); f.normal_update()
        if f.normal.dot((a + d * (s0 + s1) / 2 + n * (t0 + t1) / 2 + Vector((0, 0, (z0 + z1) / 2))) - f.calc_center_median()) > 0:
            f.normal_flip()
        made.append(f)
    box_uv(b, scale, made)
    return made

def wall(M, a, b, h, ground, m_wall, m_cap, thick=0.25, pillars=(), pw=0.5, ph=None, cap=True, pcap=True,
         cap_over=0.04, m_pillar=None, m_pcap=None):
    """Mur de clôture de a à b (face rue = côté droit), chaperon, piliers (positions s le long du mur)."""
    A, d, n, L = seg_frame(a, b)
    obox(M, m_wall, A, d, n, 0, L, -thick, 0, ground, h, scale=2.4, skip=('bottom',))
    if GRIME: grime(M, GRIME[0], GRIME[1], a, b, ground, h, base_h=0.4, streak_h=min(0.6, h * 0.35))
    if cap: obox(M, m_cap, A, d, n, -0.0, L, -thick - cap_over, cap_over, h, h + 0.06, scale=1.0, skip=('bottom',))
    ph = ph or h + 0.45
    for s in pillars:
        obox(M, m_pillar or m_wall, A, d, n, s - pw / 2, s + pw / 2, -thick - 0.08, 0.1, ground, ph, scale=2.4, skip=('bottom',))
        if pcap: obox(M, m_pcap or m_cap, A, d, n, s - pw / 2 - 0.05, s + pw / 2 + 0.05, -thick - 0.13, 0.15, ph, ph + 0.08, scale=1.0, skip=('bottom',))

def balustrade(M, a, b, z0, h, m, post=0.06, gap=0.11):
    """Balustrade blanche : main courante, lisse basse, barreaux carrés."""
    A, d, n, L = seg_frame(a, b)
    obox(M, m, A, d, n, 0, L, -0.16, 0.0, z0 + h - 0.07, z0 + h, scale=0.5)
    obox(M, m, A, d, n, 0, L, -0.13, -0.03, z0, z0 + 0.06, scale=0.5)
    k = int(L / gap)
    for i in range(1, k):
        s = i * L / k
        obox(M, m, A, d, n, s - post / 2, s + post / 2, -0.11, -0.05, z0 + 0.06, z0 + h - 0.07, scale=0.5, skip=('top', 'bottom'))

def planter(M, m_curb, m_soil, x0, y0, x1, y1, z0, h=0.2, t=0.12):
    """Bac à bordure blanche (bordure en 4 boîtes) avec terre au milieu."""
    add_box(M, m_curb, x0, y0, z0, x1, y0 + t, z0 + h, 0.6, ('bottom',))
    add_box(M, m_curb, x0, y1 - t, z0, x1, y1, z0 + h, 0.6, ('bottom',))
    add_box(M, m_curb, x0, y0 + t, z0, x0 + t, y1 - t, z0 + h, 0.6, ('bottom',))
    add_box(M, m_curb, x1 - t, y0 + t, z0, x1, y1 - t, z0 + h, 0.6, ('bottom',))
    add_box(M, m_soil, x0 + t, y0 + t, z0, x1 - t, y1 - t, z0 + h - 0.05, 1.0, ('bottom', '-x', '+x', '-y', '+y'))

def massif(M, m, x0, y0, x1, y1, z0, h, rng, scale=1.1):
    """Massif libre continu (planche : longue masse vert / rouge devant le mur) : boîte bosselée, dessus ondulé."""
    return hedge(M, m, x0, y0, z0, x1, y1, z0 + h, rng, cell=0.32, amp=0.2, round_top=min(0.5, h * 0.45), scale=scale, wave=0.45)

def shrub_row(M, m, x0, y0, x1, y1, z0, h, rng, step=0.9, scale=1.2, amp=0.22):
    """Rangée de massifs : boules bosselées qui se chevauchent dans le rectangle (x0, y0)-(x1, y1)."""
    along_x = (x1 - x0) >= (y1 - y0)
    L = (x1 - x0) if along_x else (y1 - y0); W = (y1 - y0) if along_x else (x1 - x0)
    n = max(1, int(L / step))
    for i in range(n):
        s = (i + 0.5) / n * L + rng.uniform(-0.15, 0.15)
        r = L / n * 0.75 * rng.uniform(0.9, 1.25)
        hh = h * rng.uniform(0.82, 1.08)
        c = (x0 + s, (y0 + y1) / 2 + rng.uniform(-0.1, 0.1), z0 + hh * 0.5) if along_x else ((x0 + x1) / 2 + rng.uniform(-0.1, 0.1), y0 + s, z0 + hh * 0.5)
        rx, ry = (r, W * 0.6) if along_x else (W * 0.6, r)
        lumpy(M, m, c, (rx, ry, hh * 0.55), rng, sub=3, amp=amp, freq=1.9, scale=scale)

def street_lamp(M, m_pole, m_head, m_light, x, y, h=7.2, toward=(0, -1)):
    """Lampadaire de la planche : mât bleu fin, haut courbé vers la rue, tête plate."""
    t = Vector((toward[0], toward[1], 0)).normalized()
    pts = [Vector((x, y, 0.15 + h * k / 8)) for k in range(9)]
    for k in range(1, 5):   # courbe du haut
        a = k / 4 * math.pi / 2
        pts.append(Vector((x, y, 0.15 + h)) + t * 0.55 * (1 - math.cos(a)) + Vector((0, 0, 0.55 * math.sin(a))))
    tube(M, m_pole, [Vector((x, y, 0.15)), Vector((x, y, 0.75))], [0.13, 0.11], sides=12, u_rep=1, v_scale=1)
    tube(M, m_pole, pts, [0.085 - 0.03 * k / (len(pts) - 1) for k in range(len(pts))], sides=10, u_rep=1, v_scale=1)
    c = pts[-1] + t * 0.25 + Vector((0, 0, -0.04))
    lumpy(M, m_head, tuple(c), (0.32 if abs(t.x) > 0.5 else 0.2, 0.32 if abs(t.y) > 0.5 else 0.2, 0.08), random.Random(1), sub=2, amp=0.0, flat_bottom=False)
    add_box(M, m_light, c.x - 0.15, c.y - 0.15, c.z - 0.075, c.x + 0.15, c.y + 0.15, c.z - 0.06, 1.0, ('top',))

def wood_pole(M, m, x, y, h=9.5):
    """Poteau bois brun (planche : à côté du lampadaire bleu)."""
    tube(M, m, [Vector((x, y, 0.1 + h * k / 6)) for k in range(7)], [0.14 - 0.035 * k / 6 for k in range(7)], sides=10, u_rep=1, v_scale=3)
    add_box(M, m, x - 0.12, y - 0.04, 0.1 + h - 0.8, x + 0.12, y + 0.04, 0.1 + h - 0.72, 1.0)

def offset_poly(pts, dist):
    """Décale un contour (sens trigonométrique) vers l'extérieur de dist (onglets aux angles)."""
    out = []; n = len(pts)
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        d0 = (p1 - p0).normalized(); d1 = (p2 - p1).normalized()
        n0 = Vector((d0.y, -d0.x)); n1 = Vector((d1.y, -d1.x))
        m = (n0 + n1); m = m.normalized() if m.length > 1e-6 else n0
        k = dist / max(0.3, m.dot(n0))
        out.append(tuple(p1 + m * k))
    return out

def window(M, m_wall, m_glass, m_sill, a, d, n, s, w, z0, z1, depth=0.18, sill=True, surround=0.12):
    """Fenêtre dans une façade (repère de segment a, d, n ; n = extérieur) : tableau creusé, vitre texturée, appui."""
    b = M.bm(m_glass); uv = b.loops.layers.uv.active
    P = lambda ss, t, z: a + d * ss + n * t + Vector((0, 0, z))
    s0, s1 = s - w / 2, s + w / 2
    f = b.faces.new([b.verts.new(P(s0, -depth, z0)), b.verts.new(P(s1, -depth, z0)), b.verts.new(P(s1, -depth, z1)), b.verts.new(P(s0, -depth, z1))])
    for l, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = t
    f.normal_update()
    if f.normal.dot(n) < 0: f.normal_flip()
    bw = M.bm(m_wall)
    for q in ([(s0, 0, z0), (s0, -depth, z0), (s0, -depth, z1), (s0, 0, z1)], [(s1, -depth, z0), (s1, 0, z0), (s1, 0, z1), (s1, -depth, z1)],
              [(s0, 0, z1), (s0, -depth, z1), (s1, -depth, z1), (s1, 0, z1)], [(s0, -depth, z0), (s0, 0, z0), (s1, 0, z0), (s1, -depth, z0)]):
        ff = bw.faces.new([bw.verts.new(P(*p)) for p in q]); ff.normal_update()
        c = P(s, -depth / 2, (z0 + z1) / 2)
        if ff.normal.dot(c - ff.calc_center_median()) < 0: pass
        else: ff.normal_flip()
        box_uv(bw, 1.0, [ff])
    if sill: obox(M, m_sill, a, d, n, s0 - 0.14, s1 + 0.14, -0.02, 0.11, z0 - 0.09, z0, scale=0.5)
    if surround:   # encadrement (planche : cadre clair en saillie autour de la baie)
        e = surround
        obox(M, m_sill, a, d, n, s0 - e, s0, 0.0, 0.04, z0, z1 + e, scale=0.5, skip=('bottom', 'in'))
        obox(M, m_sill, a, d, n, s1, s1 + e, 0.0, 0.04, z0, z1 + e, scale=0.5, skip=('bottom', 'in'))
        obox(M, m_sill, a, d, n, s0, s1, 0.0, 0.04, z1, z1 + e, scale=0.5, skip=('bottom', 'in', 'start', 'end'))

def facade_with_openings(M, m, a, b, z0, z1, openings, scale=2.4):
    """Mur de façade (a -> b, extérieur à droite) percé d'ouvertures [(s, w, oz0, oz1)] : découpé en panneaux."""
    A, d, n, L = seg_frame(a, b)
    bm_ = M.bm(m); made = []
    P = lambda s, z: bm_.verts.new(A + d * s + Vector((0, 0, z)))
    def rect(s0, s1, zz0, zz1):
        if s1 - s0 < 1e-4 or zz1 - zz0 < 1e-4: return
        f = bm_.faces.new([P(s0, zz0), P(s1, zz0), P(s1, zz1), P(s0, zz1)]); f.normal_update()
        if f.normal.dot(n) < 0: f.normal_flip()
        made.append(f)
    ops = sorted(openings)
    cur = 0.0
    for s, w, oz0, oz1 in ops:
        s0, s1 = s - w / 2, s + w / 2
        rect(cur, s0, z0, z1); rect(s0, s1, z0, oz0); rect(s0, s1, oz1, z1); cur = s1
    rect(cur, L, z0, z1)
    box_uv(bm_, scale, made)
    return A, d, n, L

def small_tree(M, m_leaf, m_bark, rng, base, h=4.5, crown=1.3):
    """Petit arbre à couronne ronde (planche, vue de côté : derrière le mur) : tronc fin, 3 à 5 boules de feuillage."""
    B = Vector(base)
    tube(M, m_bark, [B, B + Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), h * 0.6))], [0.09, 0.06], sides=7, u_rep=1, v_scale=1.5)
    top = B + Vector((0, 0, h - crown))
    for i in range(rng.randint(3, 5)):
        c = top + Vector((rng.uniform(-crown * .45, crown * .45), rng.uniform(-crown * .45, crown * .45), rng.uniform(-crown * .25, crown * .35)))
        r = crown * rng.uniform(0.55, 0.8)
        lumpy(M, m_leaf, tuple(c), (r, r, r * 0.85), rng, sub=2, amp=0.28, freq=2.0, flat_bottom=False, scale=0.9)

def fringe(M, m_card, faces_or_objs, rng, density=5.0, size=(0.32, 0.5), out=0.06, min_z=None):
    """Frange de feuilles : cartes transparentes posées sur la surface (faces bmesh d'une masse), un peu en avant de la
    surface, tournées au hasard autour de la normale et inclinées : contours feuillus (planche) pour 2 triangles."""
    b = M.bm(m_card); uv = b.loops.layers.uv.active
    for f in faces_or_objs:
        area = f.calc_area(); n = f.normal.copy()
        if n.length < 0.5: continue
        k = area * density; cnt = int(k) + (1 if rng.random() < k - int(k) else 0)
        vs = [v.co for v in f.verts]
        for _ in range(cnt):
            a, c2 = rng.random(), rng.random()
            if a + c2 > 1: a, c2 = 1 - a, 1 - c2
            p = vs[0] + (vs[1] - vs[0]) * a + (vs[-1] - vs[0]) * c2
            if min_z is not None and p.z < min_z: continue
            s = rng.uniform(*size)
            t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized(); bt = n.cross(t)
            ang = rng.uniform(0, 2 * math.pi); t, bt = t * math.cos(ang) + bt * math.sin(ang), bt * math.cos(ang) - t * math.sin(ang)
            tilt = rng.uniform(0.25, 0.7)      # inclinée : la carte sort de la surface
            u_ = t; v_ = (bt * (1 - tilt) + n * tilt).normalized()
            c = p + n * out * rng.uniform(0.3, 1.0)
            q = [c - u_ * s / 2, c + u_ * s / 2, c + u_ * s / 2 + v_ * s, c - u_ * s / 2 + v_ * s]
            q = [x - v_ * s * 0.35 for x in q]
            ff = b.faces.new([b.verts.new(x) for x in q])
            for l, tt in zip(ff.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = tt


def profile_ring(M, m, outline, pts, scale=2.4):
    """Couronnement mouluré : profil [(décalage vers l'extérieur, z), ...] tiré le long du contour du bâtiment."""
    b = M.bm(m); made = []
    rings = [[b.verts.new((x, y, z)) for x, y in offset_poly(outline, o)] for o, z in pts]
    n = len(outline)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n; made.append(b.faces.new([r0[i], r0[j], r1[j], r1[i]]))
    for f in made: f.normal_update()
    box_uv(b, scale, made)
