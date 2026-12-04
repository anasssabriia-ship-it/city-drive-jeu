"""The Tahiti Beach Club entrance on the corniche, from the user's picture
tools/reality/sources/models8/tahiti_beach.jpeg (textures: tools/prep_tahiti_beach_tex.py):
  - the dark timber entrance pavilion: square posts, beams, braces, rafter
    tails, plank walls, the louvred screen on its right side, its thatched hip
    roof (coursed, its shaggy edge as hanging straw, the tuft on top);
  - the TERRAZZA board on its posts (left), the CHIRINGUITO board (middle);
  - the « Tahiti Beach Club » board (white 3D letters) under its own thatch
    on braced timber legs, on the raised walk;
  - the walkway: concrete slabs, a step down to the street, the raised walk
    along the sea with its brushed-steel railing on timber posts, the drain
    gratings;
  - two tall white planters with clipped box balls, the stanchions and their
    red rope, the bamboo host stand, the beige parasol;
  - four flagpoles: Morocco, two white flags, the TERRAZZA banner.
Model axes (Blender): x along the frontage (to the right in the picture), y
toward the sea, z up; origin at the ground under the pavilion's front-left
post. The camera of the picture was fitted on the pavilion (4 points + the
frontage's vanishing point, f = 2000 px of 2752; the picture is AI-made and
not a true perspective: ~40 px rms).

    blender -b --python tools/build_tahiti_beach.py -- <out.glb> [--render shot.png]

--render: <shot> = 2 x 2 sheet: the picture's view, its 50/50 blend with the
picture, a 3/4 aerial, a close-up of the pavilion (Eevee).
"""
import sys, os, math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TEX = os.path.join(ROOT, 'assets/models8/tahiti_beach')
PBR = os.path.join(ROOT, 'assets/textures/pbr')
PIC = os.path.join(ROOT, 'tools/reality/sources/models8/tahiti_beach.jpeg')
UP = Vector((0, 0, 1))
rnd = random.Random(5)
# CLUB_K (env, 2026-11-08): one of the club entrances the user placed on the Ain Diab corniche
# (tools/clubs_corniche/plan.py -> clubs.json): its names (boards, banner, letters), no timber railings, the
# terrace deepened over the beach (TERR) with the corniche's railing (stone blades, steel tubes) on its edges,
# and under it on the sand a low building (white = the Opera's plaster, or black), glazed toward the sea.
CLUB = None
if os.environ.get('CLUB_K'):
    import json
    CLUB = next(c for c in json.load(open(os.path.join(ROOT, 'tools/clubs_corniche/clubs.json')))['clubs'] if c['k'] == os.environ['CLUB_K'])
    CTEX = os.path.join(ROOT, CLUB['tex'])
TERR = 9.0 if CLUB else 6.0

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


def load(path, data=False):
    img = bpy.data.images.load(path); img.pack()
    if data: img.colorspace_settings.name = 'Non-Color'
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, normal=None, nstrength=1.0, two=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = not two
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.25
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = load(os.path.join(TEX, tex))
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if tex.endswith('.png') and t.image.channels == 4:
            nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if normal:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = load(normal, data=True)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstrength
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


MATS = {
    'timber': mat('tb_timber', tex='timber.jpg', rough=0.85, normal=os.path.join(TEX, 'timber_n.jpg'), nstrength=0.8),
    'thatch': mat('tb_thatch', tex='thatch.jpg', rough=0.95, normal=os.path.join(TEX, 'thatch_n.jpg'), nstrength=1.2),
    'thatch_under': mat('tb_thatch_under', (0.45, 0.40, 0.33), rough=1.0, tex='thatch.jpg'),
    'straw': mat('tb_straw', (0.95, 0.92, 0.88), rough=1.0, tex='thatch.jpg', two=True),
    'concrete': mat('tb_concrete', tex='concrete.jpg', rough=0.9, normal=os.path.join(PBR, 'concrete034_n.jpg'), nstrength=0.6),
    'grating': mat('tb_grating_iron', tex='grating.jpg', rough=0.6, metal=0.5),
    'steel': mat('tb_steel', (0.74, 0.75, 0.76), rough=0.32, metal=0.85),
    'sign_terrazza': mat('tb_sign_terrazza', tex=os.path.join(CTEX, 'sign_left.jpg') if CLUB else 'sign_terrazza.jpg', rough=0.6),
    'sign_chiringuito': mat('tb_sign_chiringuito', tex=os.path.join(CTEX, 'sign_mid.jpg') if CLUB else 'sign_chiringuito.jpg', rough=0.6),
    'letters': mat('tb_letters_white', (0.93, 0.93, 0.91), rough=0.35),
    'planter': mat('tb_planter_white', (0.92, 0.91, 0.89), rough=0.3),
    'shrub': mat('tb_shrub', tex='leaves.jpg', rough=0.9),
    'soil': mat('tb_soil', (0.12, 0.09, 0.07), rough=1.0),
    'rope': mat('tb_rope_red', (0.62, 0.04, 0.05), rough=0.7),
    'bamboo': mat('tb_bamboo', tex='bamboo.jpg', rough=0.7),
    'parasol': mat('tb_parasol', (0.44, 0.33, 0.23), rough=0.9, two=True),
    'base_dark': mat('tb_parasol_base', (0.10, 0.10, 0.10), rough=0.5, metal=0.3),
    'flag_ma': mat('tb_flag_ma', tex='flag_ma.png', rough=0.8, two=True),
    'flag_white': mat('tb_flag_white', (0.93, 0.93, 0.91), rough=0.8, two=True),
    'flag_terrazza': mat('tb_flag_terrazza', tex=os.path.join(CTEX, 'banner.jpg') if CLUB else 'flag_terrazza.jpg', rough=0.8, two=True),
}
if CLUB:
    MATS['cr_stone'] = mat('cr_pierre', (0.72, 0.68, 0.61), tex=os.path.join(ROOT, 'assets/textures/sidewalk/curb_grey.jpg'), rough=0.9)
    MATS['cr_blade'] = mat('cr_montant', (0.95, 0.89, 0.74), tex=os.path.join(ROOT, 'assets/textures/sidewalk/curb_grey.jpg'), rough=0.75)
    MATS['cr_steel'] = mat('cr_inox', (0.78, 0.79, 0.80), rough=0.22, metal=1.0)
    # (the Opera's plaster, assets/textures/v2/plaster.jpg, tinted into its own image: the texture replaces the color)
    MATS['bat_wall'] = mat('bat_enduit_' + CLUB['building'], tex=os.path.join(ROOT, 'assets/clubs_corniche/enduit_%s.jpg' % CLUB['building']), rough=0.85)
    MATS['bat_glass'] = mat('bat_vitre', (0.10, 0.14, 0.16), rough=0.12, metal=0.6)
    MATS['bat_frame'] = mat('bat_cadre', (0.25, 0.26, 0.27) if CLUB['building'] == 'blanc' else (0.75, 0.76, 0.77), rough=0.5, metal=0.5)
meshes = {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None, swap=False):
    bm = bm_of(key)
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops:
        if uvs is not None: l[lay].uv = uvs[vs.index(l.vert)]; continue
        c, n = l.vert.co, f.normal
        if abs(n.z) > 0.7: uv = (c.x, c.y)
        elif abs(n.x) > abs(n.y): uv = (c.y, c.z)
        else: uv = (c.x, c.z)
        if swap: uv = (uv[1], uv[0])
        l[lay].uv = (uv[0] / tile, uv[1] / tile)
    return f


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0, swap=False, top=True):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    c = sum(v, Vector()) / 8
    fs = [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 5, 7, 6)] + ([(0, 2, 3, 1)] if top else [])
    for q in fs:
        p = [v[i] for i in q]
        face(key, p, tile=tile, want=sum(p, Vector()) / 4 - c, swap=swap)


def beam(key, a, b, w, h, tile=1.0):
    """A timber of section w x h from a to b (its h side as close to up as can be)."""
    a, b = Vector(a), Vector(b); ax = (b - a); L = ax.length; ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    up = side.cross(ax)
    corners = [side * sx * w / 2 + up * sy * h / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        p = [a + corners[i], a + corners[j], b + corners[j], b + corners[i]]
        mid = (corners[i] + corners[j]) / 2
        face(key, p, uvs=[(0, 0), (0, 0.25), (L / tile, 0.25), (L / tile, 0)], want=mid)
    for e, s in ((a, -1), (b, 1)):
        face(key, [e + c for c in corners], tile=tile, want=ax * s)


def cyl(key, p0, p1, r0, r1=None, seg=16, caps=True, ulen=1.0, vrep=1.0):
    r1 = r0 if r1 is None else r1
    p0, p1 = Vector(p0), Vector(p1); ax = p1 - p0; L = ax.length; ax.normalize()
    side = ax.cross(UP) if abs(ax.z) < 0.99 else Vector((1, 0, 0)); side.normalize(); up = side.cross(ax)
    ring = lambda c, r, k: c + (side * math.cos(2 * math.pi * k / seg) + up * math.sin(2 * math.pi * k / seg)) * r
    for k in range(seg):
        q = [ring(p0, r0, k), ring(p0, r0, k + 1), ring(p1, r1, k + 1), ring(p1, r1, k)]
        face(key, q, uvs=[(k / seg * vrep, 0), ((k + 1) / seg * vrep, 0), ((k + 1) / seg * vrep, L / ulen), (k / seg * vrep, L / ulen)],
             want=(q[0] + q[1]) / 2 - p0)
    if caps:
        face(key, [ring(p1, r1, k) for k in range(seg)], want=ax)
        face(key, [ring(p0, r0, k) for k in range(seg)], want=-ax)


def lumpy(key, c, r, seed, squash=1.0, sub=3):
    bm = bm_of(key); g = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    lay = bm.loops.layers.uv.verify()
    for v in res['verts']:
        d = v.co.normalized()
        bump = 1 + 0.06 * math.sin(d.x * 9 + seed) * math.sin(d.y * 11) + 0.05 * math.sin(d.z * 13 + seed * 2)
        v.co = Vector(c) + Vector((v.co.x * bump, v.co.y * bump, v.co.z * bump * squash))
    for f in {f for v in res['verts'] for f in v.link_faces}:
        for l in f.loops:
            d = (l.vert.co - Vector(c)).normalized()
            l[lay].uv = (math.atan2(d.y, d.x) / math.pi * 2, d.z * 1.5)


# =============================================================================================================
# The ground: walkway slabs, a step to the street, the raised walk along the sea
# =============================================================================================================
X0, X1 = -9.0, 30.0
PW, PD, PH = 3.4, 3.4, 2.95          # the pavilion: width, depth, posts' height
box('concrete', X0, X1, -3.6, 0.0, -0.3, 0.0, tile=3.0)
box('concrete', X0, 4.5, 0.0, TERR, -0.3, 0.0, tile=3.0)
box('concrete', X0, X1, -4.4, -3.6, -0.45, -0.15, tile=3.0)                  # the step down
PLAT = 0.35
box('concrete', 4.5, X1, 0.0, TERR, -0.3, PLAT, tile=3.0)                     # the raised walk
box('concrete', 4.5, X1, -0.06, 0.0, PLAT - 0.06, PLAT + 0.02, tile=3.0)     # (its nosing)
for xa, xb in ((0.0, PW), (4.6, X1)):
    face('grating', [(xa, -0.42, 0.006), (xb, -0.42, 0.006), (xb, -0.14, 0.006), (xa, -0.14, 0.006)],
         uvs=[(0, 0), ((xb - xa) / 1.0, 0), ((xb - xa) / 1.0, 1), (0, 1)], want=UP)

# =============================================================================================================
# The pavilion
# =============================================================================================================
PS = 0.22
for x, y in ((0, 0), (PW, 0), (0, PD), (PW, PD)):
    box('timber', x - PS / 2, x + PS / 2, y - PS / 2, y + PS / 2, 0, PH + 0.25, tile=1.5, swap=True)
# (the double front-left post of the picture)
box('timber', 0.20, 0.36, -0.08, 0.08, 0, PH, tile=1.5, swap=True)
# the plates round the top, a second course over them
box('timber', -0.35, PW + 0.35, -0.12, 0.12, PH - 0.3, PH, tile=2.0)
box('timber', -0.35, PW + 0.35, PD - 0.12, PD + 0.12, PH - 0.3, PH, tile=2.0)
box('timber', -0.12, 0.12, -0.35, PD + 0.35, PH - 0.3, PH, tile=2.0)
box('timber', PW - 0.12, PW + 0.12, -0.35, PD + 0.35, PH - 0.3, PH, tile=2.0)
box('timber', -0.45, PW + 0.45, -0.2, 0.05, PH, PH + 0.2, tile=2.0)
box('timber', -0.45, PW + 0.45, PD - 0.05, PD + 0.2, PH, PH + 0.2, tile=2.0)
# braces: from the posts up to the plates, on every side
for (ax, ay), (bx, by) in (((0, 0), (1, 0)), ((PW, 0), (-1, 0)), ((0, PD), (1, 0)), ((PW, PD), (-1, 0)),
                           ((0, 0), (0, 1)), ((0, PD), (0, -1)), ((PW, 0), (0, 1)), ((PW, PD), (0, -1))):
    beam('timber', (ax, ay, PH - 1.25), (ax + bx * 1.0, ay + by * 1.0, PH - 0.3), 0.12, 0.16, tile=1.5)
# rafter tails under the eaves, along each side
for k in range(7):
    s = -0.1 + k * (PW + 0.2) / 6
    for y0, y1 in ((-0.55, 0.0), (PD, PD + 0.55)):
        box('timber', s - 0.05, s + 0.05, y0, y1, PH + 0.2, PH + 0.32, tile=1.0)
    box('timber', -0.55, 0.0, s - 0.05, s + 0.05, PH + 0.2, PH + 0.32, tile=1.0)
    box('timber', PW, PW + 0.55, s - 0.05, s + 0.05, PH + 0.2, PH + 0.32, tile=1.0)
# the back wall of planks, the low plank wall on the left
for k in range(10):
    z = 0.05 + k * 0.205
    box('timber', 0.1, PW - 0.1, PD - 0.06, PD - 0.01, z, z + 0.19, tile=2.0)
for k in range(5):
    z = 0.05 + k * 0.205
    box('timber', 0.01, 0.06, 0.12, PD - 0.12, z, z + 0.19, tile=2.0)
# the louvred screen on the right side (a door half open, slats at 40°)
hx, hy = PW - 0.12, 0.35                                   # its hinge
ang = math.radians(-18)
dvec = Vector((math.sin(ang), math.cos(ang), 0))
LEN = 2.0
for side in (0, 1):
    p = Vector((hx, hy, 0)) + dvec * (side * LEN)
    box('timber', p.x - 0.05, p.x + 0.05, p.y - 0.05, p.y + 0.05, 0.05, 2.45, tile=1.5, swap=True)
box('timber', hx - 0.05, hx + 0.05, hy + LEN, PD - 0.1, 0.05, 2.45, tile=1.5, swap=True)
for k in range(19):
    z = 0.15 + k * 0.122
    a = Vector((hx, hy, z)); b = a + dvec * LEN
    nrm = dvec.cross(UP).normalized()
    t = math.radians(40)
    off = nrm * math.cos(t) * 0.055 + UP * math.sin(t) * 0.055
    for (p0, p1) in ((a, b),):
        q = [p0 - off, p1 - off, p1 + off, p0 + off]
        face('timber', q, uvs=[(0, 0), (LEN / 2, 0), (LEN / 2, 0.1), (0, 0.1)], want=-nrm)
        face('timber', list(reversed(q)), uvs=[(0, 0.1), (0, 0), (LEN / 2, 0), (LEN / 2, 0.1)], want=nrm)
for k in range(9):                                        # (the far part of that side: horizontal slats)
    z = 0.15 + k * 0.27
    box('timber', hx - 0.03, hx + 0.03, hy + LEN, PD - 0.12, z, z + 0.16, tile=1.5)
# the floor inside
box('concrete', -0.2, PW + 0.2, -0.2, PD + 0.2, 0.0, 0.05, tile=3.0)


def thatch_hip(cx, cy, hx_, hy_, z_eave, z_top, courses=6, nu=26, nt=14, ridge=0.0, fringe=True, seed=1):
    """A thatched hip roof over the rectangle (cx +- hx_, cy +- hy_) at z_eave, its apex or ridge
    (ridge: half length along x) at z_top: coursed top surface, dark soffit, thick edge, hanging straw."""
    g = random.Random(seed)
    E = [Vector((cx - hx_, cy - hy_, z_eave)), Vector((cx + hx_, cy - hy_, z_eave)),
         Vector((cx + hx_, cy + hy_, z_eave)), Vector((cx - hx_, cy + hy_, z_eave))]
    A = [Vector((cx - ridge, cy, z_top)), Vector((cx + ridge, cy, z_top)), Vector((cx + ridge, cy, z_top)), Vector((cx - ridge, cy, z_top))]
    tops = [(A[0], A[1]), (A[1], A[1]), (A[1], A[0]), (A[0], A[0])]  # (each side's top edge)
    for i in range(4):
        e0, e1 = E[i], E[(i + 1) % 4]
        t0, t1 = tops[i]
        out = (e0 + e1) / 2 - Vector((cx, cy, z_eave)); out.z = 0; out.normalize()
        grid = []
        for a in range(nt + 1):
            t = a / nt
            row = []
            for b in range(nu + 1):
                u = b / nu
                lo = e0.lerp(e1, u); hi = t0.lerp(t1, u)
                p = lo.lerp(hi, t)
                # courses: each one bulges out then steps in (sawtooth), with straw noise
                fr = (t * courses) % 1.0
                bulge = 0.09 * (1 - fr) * (1 - t) + 0.03 * math.sin(u * 37 + a * 3.1 + seed) * (1 - t)
                p = p + (out * 0.7 + UP * 0.7) * bulge
                row.append(p)
            grid.append(row)
        slope = (t0.lerp(t1, 0.5) - e0.lerp(e1, 0.5)).length
        width = (e1 - e0).length
        for a in range(nt):
            for b in range(nu):
                q = [grid[a][b], grid[a][b + 1], grid[a + 1][b + 1], grid[a + 1][b]]
                if (q[2] - q[3]).length < 1e-5 and (q[0] - q[1]).length < 1e-5: continue
                uvs = [(b / nu * width / 2, a / nt * slope / 1.6), ((b + 1) / nu * width / 2, a / nt * slope / 1.6),
                       ((b + 1) / nu * width / 2, (a + 1) / nt * slope / 1.6), (b / nu * width / 2, (a + 1) / nt * slope / 1.6)]
                if (q[2] - q[3]).length < 1e-5:
                    q, uvs = q[:3], uvs[:3]
                try:
                    face('thatch', q, uvs=uvs, want=out + UP)
                except ValueError:
                    pass
        # the thick edge: from the eave line down 0.28 m, slightly out
        th = 0.36
        ed = []
        for b in range(nu + 1):
            u = b / nu; p = grid[0][b]
            ed.append((p, p + out * 0.06 - UP * th))
        for b in range(nu):
            q = [ed[b][1], ed[b + 1][1], ed[b + 1][0], ed[b][0]]
            face('thatch', q, uvs=[(b / nu * width / 2, 0), ((b + 1) / nu * width / 2, 0), ((b + 1) / nu * width / 2, 0.2), (b / nu * width / 2, 0.2)], want=out)
        # the soffit: from the edge's foot in to the walls, dark straw
        inner = [e0.lerp(Vector((cx, cy, z_eave)), 0.25), e1.lerp(Vector((cx, cy, z_eave)), 0.25)]
        face('thatch_under', [e0 - UP * th + out * 0.06, e1 - UP * th + out * 0.06, inner[1] - UP * 0.1, inner[0] - UP * 0.1], tile=1.5, want=-UP)
        # hanging straw along the edge: thin strands, two layers
        if fringe:
            n = int(width / 0.03)
            for layer in (0, 1):
                for k in range(n):
                    u = (k + g.random()) / n
                    base = e0.lerp(e1, u) + out * (0.06 + 0.03 * layer) - UP * (th - 0.05 * layer + g.uniform(-0.04, 0.04))
                    L = g.uniform(0.04, 0.16) * (1.2 if layer == 0 else 0.8)
                    tip = base + out * g.uniform(0.0, 0.08) - UP * L + (e1 - e0).normalized() * g.uniform(-0.05, 0.05)
                    side = (e1 - e0).normalized() * g.uniform(0.02, 0.045)
                    v0 = g.random() * 4
                    face('straw', [base - side, base + side, tip + side * 0.3, tip - side * 0.3],
                         uvs=[(v0, 0.5), (v0 + 0.04, 0.5), (v0 + 0.04, 0.5 + L), (v0, 0.5 + L)], want=out)
    return E


thatch_hip(PW / 2, PD / 2, PW / 2 + 0.7, PD / 2 + 0.7, PH + 0.42, 4.45, courses=6, seed=3)
# the tuft on top: a little cone, straw spraying up
cyl('thatch', (PW / 2, PD / 2, 4.30), (PW / 2, PD / 2, 4.62), 0.24, 0.05, seg=12, ulen=0.5)
g = random.Random(9)
for k in range(60):
    a = g.uniform(0, 2 * math.pi); tilt = g.uniform(0.05, 0.6)
    base = Vector((PW / 2, PD / 2, 4.5))
    d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
    L = g.uniform(0.2, 0.45); side = d.cross(UP).normalized() * 0.015 if abs(d.z) < 0.999 else Vector((0.015, 0, 0))
    face('straw', [base - side, base + side, base + d * L + side * 0.3, base + d * L - side * 0.3],
         uvs=[(0, 0), (0.05, 0), (0.05, L), (0, L)])

# =============================================================================================================
# The sign boards
# =============================================================================================================
# TERRAZZA: on two dark posts at the pavilion's left
for x in (-0.48, -5.0):
    box('timber', x - 0.09, x + 0.09, -0.24, -0.06, 0, 2.95, tile=1.5, swap=True)
TX0, TX1, TZ0, TZ1 = -4.95, -0.4, 1.9, 2.62
box('timber', TX0, TX1, -0.12, -0.04, TZ0, TZ1, tile=2.0)
face('sign_terrazza', [(TX0, -0.125, TZ0), (TX1, -0.125, TZ0), (TX1, -0.125, TZ1), (TX0, -0.125, TZ1)],
     uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))
# CHIRINGUITO: its frame on the raised walk, behind the planter
CX0, CX1, CZ0, CZ1 = 4.15, 7.15, PLAT + 1.75, PLAT + 2.25
for x in (CX0 - 0.12, CX1 + 0.12):
    box('timber', x - 0.08, x + 0.08, 0.36, 0.52, PLAT, CZ1 + 0.3, tile=1.5, swap=True)
box('timber', CX0 - 0.2, CX1 + 0.2, 0.38, 0.5, CZ1 + 0.18, CZ1 + 0.32, tile=2.0)
box('timber', CX0, CX1, 0.42, 0.48, CZ0, CZ1, tile=2.0)
face('sign_chiringuito', [(CX0, 0.415, CZ0), (CX1, 0.415, CZ0), (CX1, 0.415, CZ1), (CX0, 0.415, CZ1)],
     uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))

# Tahiti Beach Club: the board under its own thatch, on braced legs (raised walk)
BX0, BX1, BY, BZ0, BZ1 = 11.8, 23.4, 3.0, PLAT + 1.75, PLAT + 2.95
for x in (12.4, 17.6, 22.8):
    box('timber', x - 0.11, x + 0.11, BY - 0.11, BY + 0.11, PLAT, BZ1 + 0.45, tile=1.5, swap=True)
    for s in (-1, 1):
        beam('timber', (x + s * 1.5, BY, PLAT), (x + s * 0.12, BY, PLAT + 1.6), 0.12, 0.16, tile=1.5)
    beam('timber', (x, BY + 1.3, PLAT), (x, BY + 0.12, PLAT + 1.4), 0.12, 0.16, tile=1.5)
for k in range(6):                                        # the board's planks
    z = BZ0 + k * (BZ1 - BZ0) / 6
    box('timber', BX0, BX1, BY - 0.18, BY - 0.1, z + 0.01, z + (BZ1 - BZ0) / 6 - 0.01, tile=2.5)
box('timber', BX0 - 0.1, BX1 + 0.1, BY - 0.22, BY - 0.08, BZ1, BZ1 + 0.1, tile=2.5)
box('timber', BX0 - 0.1, BX1 + 0.1, BY - 0.22, BY - 0.08, BZ0 - 0.1, BZ0, tile=2.5)
for x in (BX0 - 0.1, BX1):
    box('timber', x, x + 0.1, BY - 0.22, BY - 0.08, BZ0 - 0.1, BZ1 + 0.1, tile=2.5, swap=True)
thatch_hip((BX0 + BX1) / 2, BY + 0.1, (BX1 - BX0) / 2 + 0.6, 1.0, BZ1 + 0.42, BZ1 + 0.95, courses=2, nu=60, nt=4,
           ridge=(BX1 - BX0) / 2 - 0.4, seed=7)
box('timber', BX0 - 0.6, BX1 + 0.6, BY - 0.95, BY - 0.85, BZ1 + 0.08, BZ1 + 0.3, tile=2.5)   # (the front fascia)

# =============================================================================================================
# The railing along the sea (raised walk), and on the left behind the TERRAZZA board
# =============================================================================================================
RY = 0.9
def corniche_rail(a, b, z0):
    """The corniche's railing (tools/build_corniche_ain_diab.py) from a to b (x, y): a stone curb 0.5 m x 0.28, its top
    slab, tapered beige stone blades every ~2.4 m, four stainless tubes through them."""
    a, b = Vector((*a, 0)), Vector((*b, 0)); t = (b - a); L = t.length; t.normalize(); n = Vector((-t.y, t.x, 0))
    def slab(w, za, zb, ext):
        q = [a - t * ext - n * w, b + t * ext - n * w, b + t * ext + n * w, a - t * ext + n * w]
        for k in range(4):
            face('cr_stone', [q[k] + UP * (z0 + za), q[(k + 1) % 4] + UP * (z0 + za), q[(k + 1) % 4] + UP * (z0 + zb), q[k] + UP * (z0 + zb)], want=(q[k] + q[(k + 1) % 4]) / 2 - (a + b) / 2)
        face('cr_stone', [p + UP * (z0 + zb) for p in q], want=UP)
    slab(0.25, 0.0, 0.28, 0.0); slab(0.3, 0.28, 0.34, 0.03)
    ZR = z0 + 0.34; nb = max(1, round(L / 2.4))
    prof = [(-0.18, 0.0), (0.18, 0.0), (0.13, 0.85), (0.1, 1.05), (0.03, 1.12), (-0.05, 1.12), (-0.1, 1.05), (-0.1, 0.0)]
    for k in range(nb + 1):
        c = a + t * (L * k / nb)
        vs = {sd: [c + n * d + t * sd * 0.065 + UP * (ZR + h) for d, h in prof] for sd in (-1, 1)}
        face('cr_blade', vs[-1], want=-t); face('cr_blade', vs[1], want=t)
        for j in range(len(prof)):
            q = [vs[-1][j], vs[1][j], vs[1][(j + 1) % len(prof)], vs[-1][(j + 1) % len(prof)]]
            face('cr_blade', q, want=(q[0] + q[3]) / 2 - c - UP * (ZR + 0.5))
    for h, r in ((0.3, 0.022), (0.55, 0.022), (0.8, 0.022), (1.12, 0.04)):
        cyl('cr_steel', a - t * 0.02 + UP * (ZR + h), b + t * 0.02 + UP * (ZR + h), r, seg=10, caps=True)


if CLUB:
    # the terrace's two ends (from the corniche's railing, y_wall - 0.5) with the corniche's railing; its sea edge is the
    # building's front (2026-11-08, the user: « on ne voit pas du tout le bâtiment, il faut qu'il soit plus haut »)
    YS = CLUB['y_wall'] - 0.5
    corniche_rail((X0 + 0.27, YS), (X0 + 0.27, TERR), 0.0); corniche_rail((X1 - 0.27, YS), (X1 - 0.27, TERR), PLAT)
    box('concrete', 4.38, 4.5, 0.0, TERR, 0.0, PLAT, tile=3.0)                  # (the raised walk's side)
    # the building on the sand, against the promenade's wall: under the terrace (its floor), and past it, from the sand
    # up to HB over the promenade (seen over the railing from the street), glazed on the terrace and on the sea
    ZB = CLUB['z_beach'] - 0.4; ZT = -0.3; YW = CLUB['y_wall']; zb = CLUB['z_beach']
    HB, DB = 3.6, 7.0; Y1 = TERR + DB
    box('bat_wall', X0 + 0.05, X1 - 0.05, YW, TERR, ZB, ZT, tile=3.0, top=False)
    box('bat_wall', X0, X1, TERR, Y1, ZB, HB, tile=3.0)
    box('bat_wall', X0 - 0.06, X1 + 0.06, TERR - 0.06, Y1 + 0.06, HB, HB + 0.45, tile=3.0)          # (its parapet band)
    box('concrete', X0 + 0.2, X1 - 0.2, TERR + 0.2, Y1 - 0.2, HB + 0.45, HB + 0.47, tile=3.0)       # (the roof, inside it)
    nb = max(2, int((X1 - X0 - 1.2) // 3.2)); bay = (X1 - X0 - 1.2) / nb
    xd = PW / 2                                                               # (the door: behind the pavilion)
    for k in range(nb):
        xa = X0 + 0.6 + k * bay + 0.15; xb = xa + bay - 0.3
        door = xa <= xd <= xb
        # the terrace side (toward the street): glass to the terrace, the door behind the pavilion
        box('bat_glass', xa, xb, TERR - 0.04, TERR, 0.0 if door else 0.45, 2.7)
        box('bat_frame', xa - 0.15, xa, TERR - 0.06, TERR, 0.0, 2.85)
        # the sea side: two floors of glass (the sand's, the terrace's)
        box('bat_glass', xa, xb, Y1, Y1 + 0.04, zb + (0.0 if k == nb // 2 else 0.5), zb + 2.6)
        box('bat_glass', xa, xb, Y1, Y1 + 0.04, 0.4, 2.9)
        for z0_, z1_ in ((zb, zb + 2.75), (0.25, 3.05)):
            box('bat_frame', xa - 0.15, xa, Y1, Y1 + 0.06, z0_, z1_)
        box('bat_wall', xa - 0.1, xb + 0.1, Y1, Y1 + 0.35, -0.05, 0.12)       # (a slab edge between the floors)
    for xe, sg in ((X0, -1), (X1, 1)):                                        # (windows at each end, both floors)
        ym = (TERR + Y1) / 2
        for z0_, z1_ in ((zb + 0.9, zb + 2.3), (0.6, 2.6)):
            box('bat_glass', min(xe, xe + sg * 0.04), max(xe, xe + sg * 0.04), ym - 1.6, ym + 1.6, z0_, z1_)
for (xa, xb, z0) in (() if CLUB else ((4.6, X1, PLAT), (X0, -0.6, 0.0))):
    n = max(1, round((xb - xa) / 2.4))
    for k in range(n + 1):
        x = xa + k * (xb - xa) / n
        box('timber', x - 0.06, x + 0.06, RY - 0.05, RY + 0.05, z0, z0 + 1.15, tile=1.0, swap=True)
    for h in (0.38, 0.72, 1.06):
        cyl('steel', (xa - 0.05, RY, z0 + h), (xb + 0.05, RY, z0 + h), 0.024, seg=10, caps=True)

# =============================================================================================================
# The props
# =============================================================================================================
def planter(x, y, h, r0, r1, shrub):
    cyl('planter', (x, y, 0), (x, y, h), r0, r1, seg=28, caps=False)
    cyl('planter', (x, y, h - 0.02), (x, y, h + 0.03), r1 + 0.02, r1 + 0.02, seg=28, caps=False)
    bm = bm_of('planter')                                  # the rim's top ring
    face('soil', [(x + (r1 - 0.03) * math.cos(2 * math.pi * k / 28), y + (r1 - 0.03) * math.sin(2 * math.pi * k / 28), h - 0.05) for k in range(28)], want=UP)
    ring_o = [(x + (r1 + 0.02) * math.cos(2 * math.pi * k / 28), y + (r1 + 0.02) * math.sin(2 * math.pi * k / 28), h + 0.03) for k in range(28)]
    ring_i = [(x + (r1 - 0.03) * math.cos(2 * math.pi * k / 28), y + (r1 - 0.03) * math.sin(2 * math.pi * k / 28), h + 0.03) for k in range(28)]
    for k in range(28):
        j = (k + 1) % 28
        face('planter', [ring_i[k], ring_o[k], ring_o[j], ring_i[j]], want=UP)
    c = Vector((x, y, h + shrub * 0.62))
    lumpy('shrub', c, shrub * 0.92, seed=int(x * 10), squash=0.92, sub=3)
    # leaves standing out of the clipped ball: small cards facing out
    g3 = random.Random(int(x * 100))
    for k in range(int(900 * shrub)):
        d = Vector((g3.gauss(0, 1), g3.gauss(0, 1), g3.gauss(0, 1) * 0.92)).normalized()
        if d.z < -0.6: continue
        p = c + d * shrub * g3.uniform(0.9, 1.02)
        t1 = d.cross(Vector((0.3, 0.2, 1))).normalized(); t2 = d.cross(t1)
        s_ = g3.uniform(0.035, 0.06)
        u0 = g3.random() * 3
        face('shrub', [p - t1 * s_ - t2 * s_ * 0.5 - d * 0.01, p + t1 * s_ - t2 * s_ * 0.5 - d * 0.01,
                       p + t1 * s_ * 0.6 + t2 * s_ * 0.6 + d * 0.02, p - t1 * s_ * 0.6 + t2 * s_ * 0.6 + d * 0.02],
             uvs=[(u0, 0), (u0 + 0.06, 0), (u0 + 0.06, 0.06), (u0, 0.06)], want=d)


planter(-1.8, -2.5, 1.7, 0.30, 0.42, 0.44)
planter(4.2, -1.0, 1.45, 0.24, 0.32, 0.33)

# stanchions and their rope
ST = [(-0.5, -1.9), (1.9, -2.35)]
for x, y in ST:
    cyl('steel', (x, y, 0), (x, y, 0.03), 0.17, seg=20)
    cyl('steel', (x, y, 0.03), (x, y, 0.98), 0.028, seg=12)
    lumpy('steel', (x, y, 1.03), 0.055, seed=1, sub=2)
a = Vector((ST[0][0], ST[0][1], 0.93)); b = Vector((ST[1][0], ST[1][1], 0.93))
pts = [a.lerp(b, t) - UP * 0.42 * math.sin(math.pi * t) ** 1.2 for t in np.linspace(0, 1, 17)]
for p0, p1 in zip(pts, pts[1:]):
    cyl('rope', p0, p1, 0.033, seg=10, caps=False)
for p in (a, b):
    cyl('steel', p - UP * 0.04, p + UP * 0.02, 0.04, seg=10)

# the bamboo host stand: a box clad with culms, its timber top
HX0, HX1, HY0, HY1, HH = 2.0, 2.85, -2.95, -2.45, 1.4
box('timber', HX0 + 0.04, HX1 - 0.04, HY0 + 0.04, HY1 - 0.04, 0, HH, tile=1.0)
R = 0.034
for x in np.arange(HX0 + R, HX1, 2 * R + 0.003):
    for y in (HY0 + R, HY1 - R):
        cyl('bamboo', (x, y, 0), (x, y, HH - rnd.uniform(0, 0.05)), R, seg=8, ulen=1.25, vrep=0.15)
for y in np.arange(HY0 + 3 * R, HY1 - 2 * R, 2 * R + 0.003):
    for x in (HX0 + R, HX1 - R):
        cyl('bamboo', (x, y, 0), (x, y, HH - rnd.uniform(0, 0.05)), R, seg=8, ulen=1.25, vrep=0.15)
box('timber', HX0 - 0.04, HX1 + 0.04, HY0 - 0.04, HY1 + 0.04, HH, HH + 0.05, tile=1.0)

# the parasol: base, pole, 8 sagging panels, ribs, finial
PX, PY = 4.3, -2.0
cyl('base_dark', (PX, PY, 0), (PX, PY, 0.09), 0.45, 0.4, seg=24)
cyl('timber', (PX, PY, 0.09), (PX, PY, 3.45), 0.03, seg=10)
APEX = Vector((PX, PY, 3.42)); RR, RZ = 1.95, 2.72
rim = [Vector((PX + RR * math.cos(2 * math.pi * k / 8 + 0.2), PY + RR * math.sin(2 * math.pi * k / 8 + 0.2), RZ)) for k in range(8)]
for k in range(8):
    r0, r1 = rim[k], rim[(k + 1) % 8]
    # a fan of strips from the apex, sagging between the ribs
    M = 6
    for i in range(M):
        t0_, t1_ = i / M, (i + 1) / M
        for jj in range(4):
            s0, s1 = jj / 4, (jj + 1) / 4
            P = lambda t, s: APEX.lerp(r0.lerp(r1, s), t) - UP * 0.10 * math.sin(math.pi * s) * t
            q = [P(t0_, s0), P(t1_, s0), P(t1_, s1), P(t0_, s1)]
            if i == 0: q = [APEX, P(t1_, s0), P(t1_, s1)]
            face('parasol', q, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)][:len(q)], want=UP)
    cyl('timber', APEX - UP * 0.03, r0 - UP * 0.02, 0.012, seg=6, caps=False)
    cyl('timber', (PX, PY, 2.6), APEX.lerp(r0, 0.55) - UP * 0.05, 0.01, seg=6, caps=False)
lumpy('timber', APEX + UP * 0.06, 0.05, seed=2, sub=2)


# the flags: poles, cloth waved, both sides
def flag(key, base, h, w, fh, direction=1.0, phase=0.0, torn=False, swap_uv=False):
    bx, by, bz = base
    cyl('steel', (bx, by, bz), (bx, by, bz + h), 0.05, 0.035, seg=12)
    lumpy('steel', (bx, by, bz + h + 0.06), 0.06, seed=4, sub=2)
    NU, NV = 18, 8
    g2 = random.Random(int(bx * 7))
    for i in range(NU):
        for j in range(NV):
            def P(u, v):
                x = bx + direction * (0.06 + u * w)
                y = by + 0.18 * math.sin(2 * math.pi * (u * 1.3) + phase + v * 0.6) * u
                z = bz + h - 0.15 - fh + v * fh - 0.15 * u * u
                return Vector((x, y, z))
            u0, u1, v0, v1 = i / NU, (i + 1) / NU, j / NV, (j + 1) / NV
            if torn and u1 > 0.75 and (j % 3 == 1 or (u1 > 0.9 and j % 2)):
                continue
            q = [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            if swap_uv: uv = [(1 - v, u) for u, v in uv]      # (the banner: its text runs along the fly, upright)
            if direction < 0: uv = [(1 - a, b) for a, b in uv] if not swap_uv else uv
            face(key, q, uvs=uv)


flag('flag_ma', (6.4, 3.2, PLAT), 6.2, 1.65, 1.1, phase=0.4)
flag('flag_white', (9.6, 3.1, PLAT), 6.0, 2.0, 1.25, phase=1.3, torn=True)
flag('flag_white', (12.7, 3.5, PLAT), 5.3, 1.8, 1.0, phase=2.1, torn=True)
flag('flag_terrazza', (-1.9, 2.6, 0.0), 6.6, 2.1, 1.25, direction=-1.0, phase=0.9, swap_uv=True)

# =============================================================================================================
# Objects, the letters, export
# =============================================================================================================
root = bpy.data.objects.new('club_corniche_' + CLUB['k'] if CLUB else 'tahiti_beach', None); coll.objects.link(root)
for key, bm in meshes.items():
    me = bpy.data.meshes.new('tb_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('tb_' + key, me); coll.objects.link(o); o.parent = root
meshes.clear()
# « Tahiti Beach Club »: white 3D letters on the board's front
cu = bpy.data.curves.new('tb_letters', 'FONT'); cu.body = CLUB['letters'] if CLUB else 'Tahiti Beach Club'
cu.font = bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf')
cu.size = 1.25; cu.extrude = 0.035; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
txt = bpy.data.objects.new('tb_letters', cu); coll.objects.link(txt)
txt.rotation_euler = (math.pi / 2, 0, 0)
txt.location = ((BX0 + BX1) / 2, BY - 0.24, (BZ0 + BZ1) / 2 + 0.03)
bpy.context.view_layer.objects.active = txt; txt.select_set(True)
bpy.ops.object.convert(target='MESH')
txt = bpy.context.active_object; txt.data.materials.clear(); txt.data.materials.append(MATS['letters'])
txt.parent = root; txt.matrix_parent_inverse = root.matrix_world.inverted()
w = txt.dimensions.x
if w > (BX1 - BX0) * 0.8:
    s = (BX1 - BX0) * 0.8 / w; txt.scale = (s, s, s)

for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'EMPTY'))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
nf = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('written', out, nf, 'faces,', os.path.getsize(out) // 1000, 'kB')

# =============================================================================================================
# Renders
# =============================================================================================================
if RENDER:
    sc = bpy.context.scene
    gm = bpy.data.meshes.new('g'); gb = bmesh.new()
    gb.faces.new([gb.verts.new(v) for v in ((-60, -60, -0.46), (80, -60, -0.46), (80, 80, -0.46), (-60, 80, -0.46))]); gb.to_mesh(gm)
    go = bpy.data.objects.new('ground', gm); coll.objects.link(go); gm.materials.append(mat('g', (0.25, 0.25, 0.26), 0.9))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 3.5; sun.data.angle = 0.02
    sun.rotation_euler = Vector((0.6, 0.55, -0.9)).to_track_quat('-Z', 'Y').to_euler()
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
    wd.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    names = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in names else 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    base = os.path.splitext(os.path.abspath(RENDER))[0]
    shots = []
    # the picture's camera (fitted: see the docstring)
    W, H = 2752, 1536
    X, Y, Z, yaw, pitch, F = -1.77, -8.93, 2.04, 0.51, 0.07, 2000
    fwd = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36; cam.data.lens = F / W * 36
    cam.location = (X, Y, Z); cam.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = W // 2, H // 2
    sc.render.filepath = base + '_pic.png'; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
    cam.data.lens = 24
    for name, eye, tgt in (('air', (-14, -26, 18), (9, 2, 1)), ('close', (-1.8, -5.2, 1.6), (1.9, 1.5, 2.4))):
        cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = base + '_' + name + '.png'; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
    # the sheet: picture view, 50/50 blend with the picture, aerial, close-up
    def px(path):
        im = bpy.data.images.load(path); w_, h_ = im.size
        return np.array(im.pixels[:], np.float32).reshape(h_, w_, 4)
    A = px(shots[0]); h_, w_ = A.shape[:2]
    pic = bpy.data.images.load(PIC); pic.scale(w_, h_); P = np.array(pic.pixels[:], np.float32).reshape(h_, w_, 4)
    Bl = A * 0.5 + P * 0.5
    sheet = np.zeros((2 * h_, 2 * w_, 4), np.float32); sheet[..., 3] = 1
    sheet[h_:, :w_] = A; sheet[h_:, w_:] = Bl
    for k, pth in enumerate(shots[1:]):
        im = bpy.data.images.load(pth); im.scale(w_, h_)
        sheet[:h_, k * w_:(k + 1) * w_] = np.array(im.pixels[:], np.float32).reshape(h_, w_, 4)
    out_im = bpy.data.images.new('sheet', 2 * w_, 2 * h_); out_im.pixels.foreach_set(sheet.ravel())
    out_im.filepath_raw = os.path.abspath(RENDER); out_im.file_format = 'PNG'; out_im.save()
    print('rendered', RENDER)
