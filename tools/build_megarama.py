"""The Megarama cinema of the corniche (Casablanca) after the user's picture
tools/reality/sources/models8/megarama.jpeg (textures: tools/prep_megarama_tex.py).

Measures: the picture's camera read off it (CAMERA below): its horizon (the
left wing's roof and plinth lines meet at v = 1150 px), a 22 mm lens (1700 px
over its 2752 px), 1.6 m up; each thing's distance from its foot's height
under the horizon, its size from its pixels (the picture is a generated image:
not exactly consistent, the parts are placed where they show). Then:
  - the ring of white columns (radius 18 m, 18 m tall, tan travertine feet),
    its upper band (13.8-16.1 m) carrying the big yellow MEGARAMA (3D letters
    standing above the band) and its lower band (10.3-12.2 m, the smaller
    MEGARAMA), the inner ring of columns and the canopy's lattice of beams;
  - the long building: its centre facing the street (the poster wall, the
    louvred glazing, the recessed glass doors and box office, the stone plinth),
    its left wing on pilotis running off along the street;
  - the spiral ramp inside the ring (deck, tall white parapet) coming down to
    the terrace over the car park, the stair up to it from the forecourt;
  - the car park's entrance (its ramp down, side walls, louvres, no-entry
    sign), the terrace's railing, the blue lamp posts;
  - the billboard hung between two columns (a generic black and white poster);
  - planters with cactus and agaves, the forecourt's paving and bollards.
Not modelled: the palms (the game places its trees), the street.
Model frame (Blender): x along the street (right in the picture), y away from
it, z up; the origin on the ground at the ring's centre.

    blender -b --python tools/build_megarama.py -- <out.glb> [--render shot.png] [--blend blend.png] [--aerial shot.png]
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
opt = lambda k: args[args.index(k) + 1] if k in args else None
RENDER, BLEND, AERIAL = opt('--render'), opt('--blend'), opt('--aerial')
TEX = os.path.abspath('assets/models8/megarama')
PICTURE = os.path.abspath('tools/reality/sources/models8/megarama.jpeg')
UP = Vector((0, 0, 1))
# the picture's camera
PW_, PH_, F_PX, HORIZON = 2752, 1536, 1700.0, 1150.0
CAMERA = Vector((0.0, -44.0, 1.6))
PITCH = math.atan((HORIZON - PH_ / 2) / F_PX)              # (looking up)

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


def load(path, data=False):
    img = bpy.data.images.load(path); img.pack()
    if data: img.colorspace_settings.name = 'Non-Color'
    return img


NORMAL = load(os.path.abspath('assets/textures/pbr/concrete034_n.jpg'), data=True)


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True, normal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.25
    if tex is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = tex
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP'
    if normal:
        # (the concrete's relief, CC0 ambientCG Concrete034: kept by the glTF export as its normal map)
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = NORMAL
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


T = lambda n: load(os.path.join(TEX, n))
MATS = {
    'white': mat('mg_white', tex=T('white.jpg'), rough=0.88, normal=0.7),
    'band': mat('mg_band_white', tex=T('band.jpg'), rough=0.88, normal=0.7),
    'column': mat('mg_column_white', tex=T('column.jpg'), rough=0.85, normal=0.5),
    'stone': mat('mg_stone', tex=T('stone.jpg'), rough=0.8, normal=0.5),
    'posters': mat('mg_posters', tex=T('posters.jpg'), rough=0.3),
    'louvres': mat('mg_louvres_glass', tex=T('louvres.jpg'), rough=0.25, metal=0.3),
    'doors': mat('mg_doors_glass', tex=T('doors.jpg'), rough=0.12, metal=0.3),
    'park': mat('mg_park_louvres', tex=T('park.jpg'), rough=0.4, metal=0.2),
    'billboard': mat('mg_billboard', tex=T('billboard.jpg'), rough=0.3),
    'noentry': mat('mg_noentry_sign', tex=T('noentry.png'), alpha=True, cull=False, rough=0.5),
    'letter': mat('mg_letters', (0.80, 0.62, 0.07), 0.4, 0.35),
    'letter_edge': mat('mg_letters_edge', (0.40, 0.30, 0.05), 0.5, 0.4),
    'dark': mat('mg_dark', (0.025, 0.025, 0.03), 0.9),
    'deck': mat('mg_deck_concrete', (0.66, 0.65, 0.62), 0.9, normal=0.6),
    'paving': mat('mg_paving', tex=load(os.path.abspath('assets/textures/sidewalk/paving_grey.jpg')), rough=0.9),
    'steel': mat('mg_steel', (0.72, 0.73, 0.74), 0.3, 0.9),
    'blue': mat('mg_lamp_blue_steel', (0.05, 0.28, 0.42), 0.4, 0.6),
    'lamp': mat('mg_lamp', (0.95, 0.93, 0.88), 0.3),
    'frame': mat('mg_frame', (0.10, 0.10, 0.11), 0.5, 0.4),
    'soil': mat('mg_soil', (0.24, 0.17, 0.11), 0.95),
    'cactus': mat('mg_cactus_leaves', (0.10, 0.20, 0.09), 0.6),
    'agave': mat('mg_agave_leaves', (0.36, 0.48, 0.36), 0.5),
}
meshes = {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=3.0, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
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


def box(key, x0, x1, y0, y1, z0, z1, tile=3.0, bottom=False):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    ctr = sum(v, Vector()) / 8
    fs = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))
    for k, f in enumerate(fs):
        if k == 0 and not bottom and z0 <= 0.01: continue
        q = [v[i] for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - ctr)


def obox(key, c, a, w, d, z0, z1, tile=3.0):
    """A box centred on c (x, y), its width w along the unit 2d vector a, its depth d across."""
    a = Vector((a[0], a[1], 0)).normalized(); n = Vector((-a.y, a.x, 0))
    c = Vector((c[0], c[1], 0))
    p = [c + a * sa * w / 2 + n * sn * d / 2 for sa, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        q = [p[k] + UP * z0, p[(k + 1) % 4] + UP * z0, p[(k + 1) % 4] + UP * z1, p[k] + UP * z1]
        face(key, q, tile=tile, want=(p[k] + p[(k + 1) % 4]) / 2 - c)
    face(key, [q + UP * z1 for q in p], tile=tile, want=UP)


def quad_tex(key, a, b, z0, z1, u0, u1, v0=0.0, v1=1.0, want=None):
    face(key, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
         uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], want=want)


def cylinder(key, x, y, z0, z1, r, seg=20, cap=True, vmap=None):
    pts = [(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    V = vmap or (lambda z: z / 3.0)
    for k in range(seg):
        a, b = pts[k], pts[(k + 1) % seg]
        face(key, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)],
             uvs=[(k / seg, V(z0)), ((k + 1) / seg, V(z0)), ((k + 1) / seg, V(z1)), (k / seg, V(z1))],
             want=((a[0] + b[0]) / 2 - x, (a[1] + b[1]) / 2 - y, 0))
    if cap: face(key, [(*p, z1) for p in pts], want=(0, 0, 1))


def bar(key, a, b, w, h):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    c = [side * sx * w / 2 + up * sz * h / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        face(key, [a + c[k], a + c[(k + 1) % 4], b + c[(k + 1) % 4], b + c[k]], want=(c[k] + c[(k + 1) % 4]))
    face(key, [b + v for v in c], want=ax); face(key, [a + v for v in c], want=-ax)


def ring(key, R, z0, z1, th, a0, a1, seg_per_deg=0.5, tile_u=9.0):
    """A band of a circle (outer radius R, th thick) from z0 to z1, angles a0..a1 (degrees);
    its texture: u along the outer face (tile_u m), v over its height."""
    n = max(2, int(abs(a1 - a0) * seg_per_deg))
    ang = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    P = lambda r, t: (r * math.cos(t), r * math.sin(t))
    for k in range(n):
        t0, t1 = ang[k], ang[k + 1]
        for r, s in ((R, 1), (R - th, -1)):
            a, b = P(r, t0), P(r, t1)
            u0, u1 = R * t0 / tile_u, R * t1 / tile_u
            face(key, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], uvs=[(u0, 0), (u1, 0), (u1, 1), (u0, 1)],
                 want=(s * math.cos((t0 + t1) / 2), s * math.sin((t0 + t1) / 2), 0))
        for z, s in ((z0, -1), (z1, 1)):
            face(key, [(*P(R, t0), z), (*P(R, t1), z), (*P(R - th, t1), z), (*P(R - th, t0), z)],
                 uvs=[(R * t0 / tile_u, 0.98), (R * t1 / tile_u, 0.98), (R * t1 / tile_u, 0.99), (R * t0 / tile_u, 0.99)] if s < 0 else None,
                 tile=4.0, want=(0, 0, s))
    for t, s in ((ang[0], -1), (ang[-1], 1)):                  # (the band's cut ends)
        tn = (-math.sin(t) * s, math.cos(t) * s, 0)
        face(key, [(*P(R, t), z0), (*P(R - th, t), z0), (*P(R - th, t), z1), (*P(R, t), z1)], tile=4.0, want=tn)


# --- The ring: columns, bands, letters, inner columns, the canopy ---------------------------------------
R, HC = 18.0, 18.0
UP0, UP1, LO0, LO1 = 13.8, 16.1, 10.3, 12.2
FACADE_Y = 1.0
COLS = [192, 228, 258, 295, 322, 352]                           # (seen in the picture: 192, 258, 295, 322)
col_xy = lambda a, r=R: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
for a in COLS:
    x, y = col_xy(a)
    cylinder('column', x, y, 1.4, HC, 0.55, vmap=lambda z: z / HC)
    cylinder('stone', x, y, 0.0, 1.4, 0.62, vmap=lambda z: z / 1.4)
    face('column', [(x + 0.55 * math.cos(2 * math.pi * k / 20), y + 0.55 * math.sin(2 * math.pi * k / 20), HC) for k in range(20)], want=UP)
for a in (20, 70, 120, 160):                                    # (the back half: standing on the roof)
    x, y = col_xy(a)
    cylinder('column', x, y, 11.0, HC, 0.55, vmap=lambda z: z / HC)
ring('band', R + 0.7, UP0, UP1, 0.75, -2, 362, tile_u=9.0)
ring('band', R + 0.65, LO0, LO1, 0.7, 186, 356, tile_u=9.0)
# the canopy: an inner ring of columns, its beam, radial beams out to the columns, a lattice between
RI = 9.0
for a in (200, 240, 280, 320):
    x, y = col_xy(a, RI)
    cylinder('column', x, y, 1.0, 10.0, 0.42, vmap=lambda z: z / HC)
    cylinder('stone', x, y, 0.0, 1.0, 0.48, vmap=lambda z: z / 1.4)
ring('white', RI + 0.3, 9.6, 10.2, 0.5, 0, 360, seg_per_deg=0.25)
ring('white', 13.8, 9.85, 10.2, 0.3, 0, 360, seg_per_deg=0.25)
for k in range(24):
    t = math.radians(k * 15)
    c, s = math.cos(t), math.sin(t)
    bar('white', (c * RI, s * RI, 9.95), (c * (R - 0.3), s * (R - 0.3), 9.95 if k % 2 else LO0 + 0.2), 0.25, 0.45)
    if k % 2 == 0:
        t2 = math.radians(k * 15 + 30)
        bar('white', (c * 13.7, s * 13.7, 10.0), (math.cos(t2) * RI, math.sin(t2) * RI, 10.0), 0.15, 0.25)   # (diagonals)
for k in range(12):                                               # (struts from the canopy up to the upper band)
    t = math.radians(15 + k * 30)
    bar('white', (math.cos(t) * 13.7, math.sin(t) * 13.7, 10.2), (math.cos(t) * (R - 0.1), math.sin(t) * (R - 0.1), UP0 + 0.3), 0.2, 0.3)


def glyph(ch, w, h, t):
    Rr = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if ch == 'M':     # the logo's M: a square arch, a smaller one inside it
        iw, ih = w * 0.42, h * 0.62
        return [Rr(0, 0, t, h), Rr(w - t, 0, w, h), Rr(0, h - t, w, h),
                Rr((w - iw) / 2, 0, (w - iw) / 2 + t * 0.9, ih), Rr((w + iw) / 2 - t * 0.9, 0, (w + iw) / 2, ih), Rr((w - iw) / 2, ih - t * 0.9, (w + iw) / 2, ih)]
    if ch == 'A':     # the logo's A: a solid triangle
        return [[(0, 0), (w, 0), (w / 2, h)]]
    if ch == 'E':
        return [Rr(0, 0, t, h), Rr(0, h - t, w, h), Rr(0, h / 2 - t / 2, w * 0.85, h / 2 + t / 2), Rr(0, 0, w, t)]
    if ch == 'G':
        return [Rr(0, 0, t, h), Rr(0, h - t, w, h), Rr(0, 0, w, t), Rr(w - t, 0, w, h / 2 + t / 2), Rr(w * 0.5, h / 2 - t / 2, w, h / 2 + t / 2),
                Rr(w - t, h - t * 2.2, w, h)]
    if ch == 'R':
        return [Rr(0, 0, t, h), Rr(0, h - t, w * 0.8, h), Rr(w * 0.8 - t * 0.2, h * 0.5, w, h * 0.95), Rr(0, h * 0.5 - t / 2, w * 0.85, h * 0.5 + t / 2),
                [(w * 0.38, h * 0.5 - t / 2), (w * 0.38 + t * 1.1, h * 0.5 - t / 2), (w, 0), (w - t * 1.1, 0)]]
    raise ValueError(ch)


def prism(pts3, normal, depth):
    back = [p - normal * depth for p in pts3]
    face('letter', pts3, want=normal)
    face('letter_edge', back, want=-normal)
    n = len(pts3)
    for k in range(n):
        a, b = pts3[k], pts3[(k + 1) % n]
        face('letter_edge', [a, b, back[(k + 1) % n], back[k]], want=((a + b) / 2 - sum(pts3, Vector()) / n))


def word(text, Rw, zb, w, h, t, gap, centre_deg, depth=0.35):
    pitch = w + gap
    total = pitch * len(text) - gap
    for k, ch in enumerate(text):
        s = -total / 2 + k * pitch + w / 2
        a = math.radians(centre_deg) + s / Rw
        nrm = Vector((math.cos(a), math.sin(a), 0))
        tan = Vector((-math.sin(a), math.cos(a), 0))
        base = nrm * (Rw + depth + 0.02)
        for piece in glyph(ch, w, h, t):
            prism([base + tan * (x - w / 2) + UP * (zb + y) for x, y in piece], nrm, depth)


word('MEGARAMA', R + 0.7, UP0 - 0.05, 2.6, 3.3, 0.48, 0.65, 290.0)
word('MEGARAMA', R + 0.65, LO0 - 0.1, 1.75, 2.05, 0.33, 0.55, 280.0, depth=0.3)

# --- The building ---------------------------------------------------------------------------------------------
BH = 11.0
CX0, CX1 = -27.0, 19.0                           # its centre's front (y = FACADE_Y)
Y = FACADE_Y
Z_DOOR, Z_POST0, Z_POST1, Z_LOUV0, Z_LOUV1 = 2.7, 3.0, 4.9, 5.0, 7.4
quad_tex('white', (CX0, Y), (CX1, Y), Z_LOUV1, BH, CX0 / 6, CX1 / 6, 0.0, (BH - Z_LOUV1) / 3.6, want=(0, -1, 0))
quad_tex('louvres', (CX0 + 3.0, Y + 0.3), (CX1, Y + 0.3), Z_LOUV0, Z_LOUV1, 0, (CX1 - CX0 - 3) / 4.2, 0, 1, want=(0, -1, 0))
quad_tex('white', (CX0, Y), (CX0 + 3.0, Y), Z_POST1, Z_LOUV1, 0, 0.5, 0, 0.6, want=(0, -1, 0))
face('white', [(CX0 + 3, Y, Z_LOUV1), (CX1, Y, Z_LOUV1), (CX1, Y + 0.3, Z_LOUV1), (CX0 + 3, Y + 0.3, Z_LOUV1)], want=(0, 0, -1))
face('white', [(CX0 + 3, Y, Z_LOUV0), (CX1, Y, Z_LOUV0), (CX1, Y + 0.3, Z_LOUV0), (CX0 + 3, Y + 0.3, Z_LOUV0)], want=(0, 0, 1))
face('white', [(CX0 + 3, Y, Z_LOUV0), (CX0 + 3, Y + 0.3, Z_LOUV0), (CX0 + 3, Y + 0.3, Z_LOUV1), (CX0 + 3, Y, Z_LOUV1)], want=(1, 0, 0))
quad_tex('white', (CX0, Y), (CX1, Y), Z_POST1, Z_LOUV0, 0, 4, 0, 0.05, want=(0, -1, 0))
# the poster wall: 1.5 m a poster (a tile of 15: 22.5 m), proud of the wall by 10 cm, a ledge over it
quad_tex('posters', (CX0 + 0.2, Y - 0.1), (CX1, Y - 0.1), Z_POST0 - 0.1, Z_POST1, 0, (CX1 - CX0 - 0.2) / 22.5, 0, 1, want=(0, -1, 0))
box('white', CX0, CX1, Y - 0.45, Y, Z_POST1, Z_POST1 + 0.18)
box('white', CX0, CX1, Y - 0.25, Y, Z_POST0 - 0.25, Z_POST0 - 0.1)
# the ground floor: the glass door bays and the box office set back 0.8 m, white pillars and stone between
BAYS = [(-26.8, -21.6, 'doors'), (-20.3, -18.2, 'doors'), (-12.6, -8.9, 'box'), (-2.3, 2.6, 'doors'), (9.0, 13.0, 'doors')]
xs = [CX0] + [v for a, b, _ in BAYS for v in (a, b)] + [CX1]
for x0, x1 in zip(xs[0::2], xs[1::2]):                          # (the solid parts between)
    if x1 - x0 < 0.05: continue
    quad_tex('stone', (x0, Y), (x1, Y), 0.0, 0.9, x0 / 1.6, x1 / 1.6, 0, 0.9 / 1.6, want=(0, -1, 0))
    quad_tex('white', (x0, Y), (x1, Y), 0.9, Z_POST0 - 0.25, x0 / 6, x1 / 6, 0.2, 0.5, want=(0, -1, 0))
for x0, x1, kind in BAYS:
    if kind == 'doors':
        n = max(1, round((x1 - x0) / 2.6))
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            quad_tex('doors', (a, Y + 0.8), (b, Y + 0.8), 0.0, Z_DOOR - 0.15, 0, 0.5, 0, 1, want=(0, -1, 0))
            box('frame', a - 0.04, a + 0.04, Y + 0.72, Y + 0.8, 0.0, Z_DOOR - 0.15)
        quad_tex('white', (x0, Y + 0.8), (x1, Y + 0.8), Z_DOOR - 0.15, Z_POST0 - 0.25, 0, 1, 0, 0.1, want=(0, -1, 0))
    else:
        quad_tex('stone', (x0, Y + 0.8), (x1, Y + 0.8), 0.0, 1.1, 0, (x1 - x0) / 1.6, 0, 0.7, want=(0, -1, 0))
        face('dark', [(x0, Y + 0.8, 1.1), (x1, Y + 0.8, 1.1), (x1, Y + 0.8, 2.4), (x0, Y + 0.8, 2.4)], want=(0, -1, 0))
        for k in range(1, 6):                                        # (the box office's windows: mullions, a shelf)
            xx = x0 + (x1 - x0) * k / 6
            box('frame', xx - 0.03, xx + 0.03, Y + 0.7, Y + 0.8, 1.1, 2.4)
        box('steel', x0, x1, Y + 0.55, Y + 0.8, 1.05, 1.12)
        quad_tex('white', (x0, Y + 0.8), (x1, Y + 0.8), 2.4, Z_POST0 - 0.25, 0, 1, 0, 0.1, want=(0, -1, 0))
    for x in (x0, x1):
        face('white', [(x, Y, 0), (x, Y + 0.8, 0), (x, Y + 0.8, Z_POST0 - 0.25), (x, Y, Z_POST0 - 0.25)], want=(1 if x == x0 else -1, 0, 0))
    face('white', [(x0, Y, Z_POST0 - 0.25), (x1, Y, Z_POST0 - 0.25), (x1, Y + 0.8, Z_POST0 - 0.25), (x0, Y + 0.8, Z_POST0 - 0.25)], want=(0, 0, -1))
# the centre's right end, back and roof
# the left wing: along the street, off to the back left (its front's direction read off the picture's
# vanishing point), 89 m; pilotis before a recessed wall, its roof slab, boxes jutting out at its far end
WD = Vector((-0.66, 0.75, 0)).normalized(); WN = Vector((-WD.y, WD.x, 0))        # WN: its front's outward normal
if WN.dot(Vector((0, -45, 0)) - Vector((CX0, Y, 0))) < 0: WN = -WN
W0 = Vector((CX0, Y, 0)); WL = 89.0; REC = 3.2
W1 = W0 + WD * WL
P = lambda s, d, z: W0 + WD * s + WN * d + UP * z                                  # (s along, d out from the wall line)
face('white', [P(0, 0, 0), P(WL, 0, 0), P(WL, 0, BH), P(0, 0, BH)], want=WN, tile=1.0,
     uvs=[(0, 0), (WL / 6, 0), (WL / 6, BH / 3.6), (0, BH / 3.6)])
face('stone', [P(0, 0.02, 0), P(WL, 0.02, 0), P(WL, 0.02, 1.6), P(0, 0.02, 1.6)], want=WN, uvs=[(0, 0), (WL / 1.6, 0), (WL / 1.6, 1), (0, 1)])
SL = [P(-0.0, REC + 0.4, BH - 1.3), P(WL, REC + 0.4, BH - 1.3), P(WL, 0, BH - 1.3), P(0, 0, BH - 1.3)]
face('white', SL, want=-UP)
face('white', [p + UP * 1.3 for p in SL], want=UP)
face('white', [SL[0], SL[1], SL[1] + UP * 1.3, SL[0] + UP * 1.3], want=WN)
for k in range(int(WL / 6.4)):
    s = 3.2 + k * 6.4
    c = P(s, REC - 0.2, 0)
    obox('white', (c.x, c.y), WD, 0.7, 0.9, 0.0, BH - 1.3)
    obox('stone', (c.x, c.y), WD, 0.78, 0.98, 0.0, 1.0)
for s in (62.0, 70.0, 78.0):
    c = P(s, 1.4, 0)
    obox('white', (c.x, c.y), WD, 5.5, 2.8, 4.0, 6.8)
# the roof over the centre and the wing, the back walls round it
OUTL = [(CX0, Y), (CX1, Y), (CX1, 60.0), tuple(P(WL, -30, 0))[:2], tuple(P(WL, 0, 0))[:2]]
face('deck', [(x, y, BH - 0.2) for x, y in OUTL], want=UP, tile=6.0)
cen = sum((Vector((x, y, 0)) for x, y in OUTL), Vector()) / len(OUTL)
for (ax, ay), (bx, by) in zip(OUTL[1:4], OUTL[2:5]):
    L = math.hypot(bx - ax, by - ay)
    quad_tex('white', (ax, ay), (bx, by), 0.0, BH, 0, L / 6, 0, BH / 3.6, want=(Vector(((ax + bx) / 2, (ay + by) / 2, 0)) - cen))
# the roof's parapet over the centre's front
box('white', CX0, CX1, Y - 0.1, Y + 0.25, BH - 0.2, BH + 0.7)

# --- The ramp: level round the left and the front, then down the right side to the terrace -----------------------
TER_Z = 3.6


def ramp(r0, r1, a0, a1, z0, z1, seg=48, par=1.15, slab=1.0):
    for k in range(seg):
        ta, tb = math.radians(a0 + (a1 - a0) * k / seg), math.radians(a0 + (a1 - a0) * (k + 1) / seg)
        za, zb = z0 + (z1 - z0) * k / seg, z0 + (z1 - z0) * (k + 1) / seg
        Pp = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
        face('deck', [Pp(r0, ta, za), Pp(r1, ta, za), Pp(r1, tb, zb), Pp(r0, tb, zb)], want=UP)
        face('white', [Pp(r0, ta, za - slab), Pp(r1, ta, za - slab), Pp(r1, tb, zb - slab), Pp(r0, tb, zb - slab)], want=-UP)
        for r, s, hh in ((r1 + 0.25, 1, par), (r0 - 0.2, -1, par)):
            n = (s * math.cos((ta + tb) / 2), s * math.sin((ta + tb) / 2), 0)
            ua, ub = r * ta / 9.0, r * tb / 9.0
            face('band', [Pp(r, ta, za - slab), Pp(r, tb, zb - slab), Pp(r, tb, zb + hh), Pp(r, ta, za + hh)],
                 uvs=[(ua, 0), (ub, 0), (ub, 1), (ua, 1)], want=n)
            rin = r - 0.25 if s > 0 else r + 0.2
            face('white', [Pp(rin, ta, za), Pp(rin, tb, zb), Pp(rin, tb, zb + hh), Pp(rin, ta, za + hh)], want=(-n[0], -n[1], 0))
            face('white', [Pp(r, ta, za + hh), Pp(r, tb, zb + hh), Pp(rin, tb, zb + hh), Pp(rin, ta, za + hh)], want=UP)


ramp(11.6, 14.0, 180.0, 272.0, 6.4, 6.4, seg=40)
ramp(11.6, 14.0, 272.0, 338.0, 6.4, TER_Z, seg=36)
for a in (195, 225, 250, 300, 325):                             # (its posts)
    x, y = col_xy(a, 12.8)
    z = 6.4 if a < 272 else 6.4 + (TER_Z - 6.4) * (a - 272) / 66
    cylinder('column', x, y, 0.0, z - 1.0, 0.35, vmap=lambda zz: zz / HC)

# --- The terrace over the car park, its entrance, the stair, the railing ------------------------------------------
TX0, TX1, TY0, TY1 = 11.0, 44.0, -16.0, Y
face('deck', [(TX0, TY0, TER_Z), (TX1, TY0, TER_Z), (TX1, TY1, TER_Z), (TX0, TY1, TER_Z)], want=UP, tile=4.0)
PX0, PX1, PZ = 12.2, 16.8, -2.8                                # (the entrance: a car's width, the ramp down to it)
quad_tex('white', (PX1, TY0), (TX1, TY0), 0.0, TER_Z, 0, (TX1 - PX1) / 6, 0, TER_Z / 3.6, want=(0, -1, 0))
face('white', [(TX1, TY0, 0), (TX1, TY1, 0), (TX1, TY1, TER_Z), (TX1, TY0, TER_Z)], want=(1, 0, 0))
face('white', [(TX0, TY0, 0), (TX0, TY1, 0), (TX0, TY1, TER_Z), (TX0, TY0, TER_Z)], want=(-1, 0, 0))
quad_tex('white', (TX0, TY0), (PX0, TY0), 0.0, TER_Z, 0, 0.2, 0, 1, want=(0, -1, 0))
# the entrance's front: the dark opening, the lintel with its sign, the louvres, the cornice
face('dark', [(PX0, TY0 + 2.5, PZ), (PX1, TY0 + 2.5, PZ), (PX1, TY0 + 2.5, 0.7), (PX0, TY0 + 2.5, 0.7)], want=(0, -1, 0))
for x, s in ((PX0, 1), (PX1, -1)):
    face('white', [(x, TY0, PZ), (x, TY0 + 2.5, PZ), (x, TY0 + 2.5, 0.7), (x, TY0, 0.7)], want=(s, 0, 0))
face('white', [(PX0, TY0, 0.7), (PX1, TY0, 0.7), (PX1, TY0 + 2.5, 0.7), (PX0, TY0 + 2.5, 0.7)], want=(0, 0, -1))
quad_tex('white', (PX0, TY0), (PX1, TY0), 0.7, 1.4, 0, 0.8, 0, 0.2, want=(0, -1, 0))
quad_tex('park', (PX0 + 0.15, TY0 - 0.02), (PX1 - 0.15, TY0 - 0.02), 1.4, 3.3, 0, 1, 0, 1, want=(0, -1, 0))
box('white', PX0 - 0.15, PX1 + 0.15, TY0 - 0.35, TY0, 3.3, 4.3, tile=3.6)
for x in (PX0, PX1): box('white', x - 0.15, x + 0.15, TY0 - 0.25, TY0, 1.4, 3.3, tile=3.6)
face('noentry', [((PX0 + PX1) / 2 - 0.32, TY0 - 0.03, 0.85), ((PX0 + PX1) / 2 + 0.32, TY0 - 0.03, 0.85),
                 ((PX0 + PX1) / 2 + 0.32, TY0 - 0.03, 1.33), ((PX0 + PX1) / 2 - 0.32, TY0 - 0.03, 1.33)],
     uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))
# the ramp down to it between its two walls (the left one sloping, as a planter's back)
RY0 = -34.0
face('deck', [(PX0, RY0, 0.0), (PX1, RY0, 0.0), (PX1, TY0 + 2.5, PZ), (PX0, TY0 + 2.5, PZ)], want=UP, tile=4.0)
for x, s, h0, h1 in ((PX0 - 0.3, -1, 0.9, 1.6), (PX1 + 0.3, 1, 1.0, 1.0)):
    xi = x + s * -0.3
    for xx, nn in ((x, s), (xi, -s)):
        face('white', [(xx, RY0, 0.0 if nn == s else 0.0), (xx, TY0, PZ if nn != s else 0.0), (xx, TY0, h1), (xx, RY0, h0)], want=(nn, 0, 0),
             uvs=[(0, 0), ((TY0 - RY0) / 6, 0), ((TY0 - RY0) / 6, h1 / 3.6), (0, h0 / 3.6)])
    face('white', [(x, RY0, h0), (x, TY0, h1), (xi, TY0, h1), (xi, RY0, h0)], want=UP)
    face('white', [(x, RY0, 0), (xi, RY0, 0), (xi, RY0, h0), (x, RY0, h0)], want=(0, -1, 0))
# the curved wall on the right: the terrace's edge running off to the right, its railing
for k in range(16):
    t0, t1 = k / 16, (k + 1) / 16
    pa = (PX1 + 0.3 + t0 * 30, TY0 - 4.0 * (1 - (1 - t0) ** 2) - 0.0)
    pb = (PX1 + 0.3 + t1 * 30, TY0 - 4.0 * (1 - (1 - t1) ** 2) - 0.0)
STEP_N, STEP_R, STEP_T = 16, TER_Z / 16, 0.38                    # the stair: forecourt -> terrace, climbing to the right
SX0, SY0, SY1 = TX0 - STEP_N * STEP_T, -14.0, -9.0
for k in range(STEP_N):
    box('deck', SX0 + k * STEP_T, TX0 + 0.01, SY0, SY1, 0.0, (k + 1) * STEP_R, tile=2.0)
box('white', SX0, TX0, SY0 - 0.3, SY0, 0.0, TER_Z + 1.0, tile=3.6)
for k in range(int((TX1 - PX1) / 1.3) + 1):                     # the terrace's railing (curved flats, as in the picture)
    x = PX1 + 0.6 + k * 1.3
    bar('steel', (x, TY0 + 0.15, TER_Z), (x - 0.12, TY0 + 0.15, TER_Z + 1.05), 0.05, 0.12)
bar('steel', (PX1 + 0.48, TY0 + 0.15, TER_Z + 1.07), (TX1, TY0 + 0.15, TER_Z + 1.07), 0.08, 0.06)
bar('steel', (PX1 + 0.55, TY0 + 0.15, TER_Z + 0.5), (TX1, TY0 + 0.15, TER_Z + 0.5), 0.04, 0.04)


def lamp(x, y, z0, h, toward):
    cylinder('blue', x, y, z0, z0 + h, 0.12, seg=10)
    cylinder('blue', x, y, z0, z0 + 0.6, 0.2, seg=10)
    d = Vector((toward[0], toward[1], 0)).normalized()
    top = Vector((x, y, z0 + h))
    bar('blue', top, top + d * 2.6 + UP * 0.25, 0.08, 0.08)
    e = top + d * 2.6 + UP * 0.25
    obox('steel', (e.x, e.y), d, 0.9, 0.35, e.z - 0.12, e.z + 0.05)
    face('lamp', [e + Vector((-d.y, d.x, 0)) * sx * 0.15 + d * sy * 0.4 + UP * -0.13 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], want=-UP)


lamp(28.7, -10.0, TER_Z, 13.0, (-0.5, -1))
lamp(40.0, -9.0, TER_Z, 9.5, (-0.5, -1))
# the double lamp on the wing's roof
c = W0 + WD * 5.0 + WN * 1.0
cylinder('steel', c.x, c.y, BH, BH + 3.6, 0.08, seg=8)
for s in (-1, 1):
    e = Vector((c.x, c.y, BH + 3.6)) + WN * 0.5 * s + UP * 0.3
    bar('steel', Vector((c.x, c.y, BH + 3.5)), e, 0.05, 0.05)
    bm = bm_of('steel'); res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.28)
    for v in res['verts']: v.co += e

# --- The billboard, between the columns at 295 and 322 degrees ----------------------------------------------------------
a0, a1 = col_xy(296, R + 0.9), col_xy(321, R + 0.9)
A, B = Vector((*a0, 0)), Vector((*a1, 0))
bt = (B - A).normalized(); bn = Vector((bt.y, -bt.x, 0))
if bn.dot(Vector((0, -44, 0)) - (A + B) / 2) < 0: bn = -bn
BZ0, BZ1 = 6.4, 13.8
face('billboard', [A + UP * BZ0, B + UP * BZ0, B + UP * BZ1, A + UP * BZ1], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=bn)
face('frame', [A + UP * BZ0 - bn * 0.25, B + UP * BZ0 - bn * 0.25, B + UP * BZ1 - bn * 0.25, A + UP * BZ1 - bn * 0.25], want=-bn)
for z in (BZ0, BZ1):
    face('frame', [A + UP * z, B + UP * z, B + UP * z - bn * 0.25, A + UP * z - bn * 0.25], want=UP if z == BZ1 else -UP)
for c in (A, B):
    face('frame', [c + UP * BZ0, c + UP * BZ1, c + UP * BZ1 - bn * 0.25, c + UP * BZ0 - bn * 0.25], want=(c - (A + B) / 2).normalized())
for z in (BZ0 + 0.6, BZ1 - 0.6):                                  # (its brackets to the columns)
    for a in (295, 322):
        x, y = col_xy(a)
        bar('steel', (x, y, z), A + UP * z - bn * 0.2 if a == 295 else B + UP * z - bn * 0.2, 0.12, 0.12)

# --- The forecourt: paving, curb, bollards, planters with cactus and agaves --------------------------------------------
CURB = [(-80, 52), (-40, 14), (-22, -11), (-10, -25), (0, -33), (10, -36), (PX0 - 0.6, -36)]
FC = [(CX0 - 6, Y), (CX1, Y), (TX0, TY0), (PX0 - 0.6, RY0), (PX0 - 0.6, -36)] + CURB[::-1][1:]
bmp = bm_of('paving')
fpts = [(x, y, 0.02) for x, y in FC]
f = face('paving', fpts, tile=3.0, want=UP)
for (ax, ay), (bx, by) in zip(CURB, CURB[1:]):
    L = math.hypot(bx - ax, by - ay); n = (-(by - ay) / L, (bx - ax) / L)
    if n[0] * (0 - ax) + n[1] * (-44 - ay) > 0: n = (-n[0], -n[1])
    face('stone', [(ax, ay, 0.02), (bx, by, 0.02), (bx + n[0] * 0.25, by + n[1] * 0.25, 0.02), (ax + n[0] * 0.25, ay + n[1] * 0.25, 0.02)], want=UP, tile=1.0)
    face('stone', [(ax + n[0] * 0.25, ay + n[1] * 0.25, -0.15), (bx + n[0] * 0.25, by + n[1] * 0.25, -0.15), (bx + n[0] * 0.25, by + n[1] * 0.25, 0.02),
                   (ax + n[0] * 0.25, ay + n[1] * 0.25, 0.02)], want=(n[0], n[1], 0), tile=1.0)
BOLL = [(-19, -14), (-16, -17), (-12, -21.3), (-6.5, -26), (-4.4, -29), (-0.3, -31)]
for x, y in BOLL:
    cylinder('column', x, y, 0.0, 0.62, 0.26, seg=14, cap=False, vmap=lambda z: 0.02 + z / 30)
    bm = bm_of('column'); res = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=6, radius=0.26)
    for v in res['verts']:
        v.co.z = max(v.co.z, 0) * 0.8
        v.co += Vector((x, y, 0.62))
    cylinder('column', x, y, 0.0, 0.1, 0.34, seg=14, vmap=lambda z: 0.01)
rng = np.random.default_rng(11)


def planter(x0, x1, y0, y1, plants):
    box('white', x0, x1, y0, y1, 0.0, 0.75, tile=3.6)
    face('soil', [(x0 + 0.15, y0 + 0.15, 0.7), (x1 - 0.15, y0 + 0.15, 0.7), (x1 - 0.15, y1 - 0.15, 0.7), (x0 + 0.15, y1 - 0.15, 0.7)], want=UP)
    for kind, x, y, h in plants:
        if kind == 'cactus':                 # a candelabra cactus: trunk and arms
            cylinder('cactus', x, y, 0.7, 0.7 + h, 0.16, seg=8)
            for k in range(4):
                a = rng.uniform(0, 6.28); z = 0.7 + h * rng.uniform(0.3, 0.6); L = rng.uniform(0.35, 0.6)
                ex, ey = x + math.cos(a) * L, y + math.sin(a) * L
                bar('cactus', (x, y, z), (ex, ey, z + 0.15), 0.18, 0.18)
                cylinder('cactus', ex, ey, z + 0.1, z + h * rng.uniform(0.35, 0.55), 0.12, seg=8)
        else:                                # an agave: a rosette of thick pointed leaves
            for k in range(14):
                a = k * 2.4 + rng.uniform(-0.2, 0.2); tilt = rng.uniform(0.35, 1.1); L = h * rng.uniform(0.7, 1.0)
                d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
                side = d.cross(UP).normalized() * 0.09
                base = Vector((x, y, 0.72))
                face('agave', [base - side, base + side, base + d * L], want=d.cross(side))
                face('agave', [base + side, base - side, base + d * L], want=-d.cross(side))


planter(1.5, 7.5, -24.0, -19.0, [('cactus', 4.0, -21.5, 3.6), ('agave', 2.6, -22.8, 1.0), ('agave', 6.3, -20.4, 0.9), ('agave', 5.5, -23.0, 0.8)])
planter(7.8, 11.6, -16.6, -14.4, [('agave', 9.0, -15.5, 0.9), ('agave', 10.6, -15.4, 0.8)])
planter(-24.0, -22.0, -11.0, -9.0, [('agave', -23.0, -10.0, 0.7)])

# --- Export ------------------------------------------------------------------------------------------------------------------
objs = []
for key, bm in meshes.items():
    me = bpy.data.meshes.new('mg_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('mg_' + key, me); coll.objects.link(o); objs.append(o)
meshes.clear()
for o in coll.objects: o.select_set(o in objs)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in objs), 'faces', os.path.getsize(out) // 1000, 'kB')

# --- Renders: the picture's camera (and a 50/50 blend with the picture), a 3/4 aerial ------------------------------------------
if RENDER or AERIAL:
    MATS['road'] = mat('mg_road', (0.16, 0.16, 0.17), 0.85, normal=0.4)
    MATS['ground'] = mat('mg_ground', (0.50, 0.48, 0.45), 0.95)
    face('road', [(-200, -120, -0.15), (120, -120, -0.15), (120, 120, -0.15), (-200, 120, -0.15)], want=UP, tile=4.0)
    face('ground', [(TX1, -36, 0.01), (120, -36, 0.01), (120, 60, 0.01), (TX1, 60, 0.01)], want=UP)
    for key, bm in meshes.items():
        me = bpy.data.meshes.new('r_' + key); bm.to_mesh(me); bm.free(); me.materials.append(MATS[key])
        coll.objects.link(bpy.data.objects.new('r_' + key, me))
    sc = bpy.context.scene
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 4.2; sun.data.angle = 0.02
    sun.rotation_euler = Vector((0.45, 0.85, -0.9)).to_track_quat('-Z', 'Y').to_euler()      # (from behind the camera, left, high)
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.9, 0.93, 1.0, 1); bg.inputs['Strength'].default_value = 0.8
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 64; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 1000
    if RENDER:
        sc.render.resolution_x, sc.render.resolution_y = PW_ // 2, PH_ // 2
        cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
        cam.data.lens = F_PX * 36.0 / PW_
        cam.location = CAMERA
        cam.rotation_euler = (math.pi / 2 + PITCH, 0, 0)
        sc.render.filepath = os.path.abspath(RENDER)
        bpy.ops.render.render(write_still=True)
        print('rendered', RENDER)
    if AERIAL:
        sc.render.resolution_x, sc.render.resolution_y = 1376, 768
        cam.data.lens = 24
        cam.location = (44, -66, 36)
        cam.rotation_euler = (Vector((-12, 2, 5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.abspath(AERIAL)
        bpy.ops.render.render(write_still=True)
        print('rendered', AERIAL)
