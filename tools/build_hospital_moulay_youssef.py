"""Builds the Centre Hospitalier Régional Moulay Youssef (boulevard Moulay
Youssef, south-east of the Hassan II Mosque) for the game, after a picture of
the hospital: a four-floor main building of ochre bays between cream
pilasters, a tall blue glass bay with an arched top in the middle, an
entrance canopy over steps, a steel lattice dome with the flag on the roof,
roof units and the hospital's name in French and Arabic standing on the
roof; a one-floor annex beside it; a car park with a planted middle strip
and red and white curbs in front; the gate on the boulevard (a cream beam on
two pillars with the names on black panels, the guard's booth in the
middle); a low white wall with a dark railing all around the block.

It fills the whole block between boulevard Moulay Youssef, rue de
Laaroussiyine, rue du Zaïre and rue de Boucraa (the area marked on the city
map; OpenStreetMap: "Hôpital Moulay Youssef", tools/osm/moulay_youssef_hospital.osm),
so the main building is longer than on the picture and two wings go back
from it around a garden.

Writes:
  <out>.glb          the model (meters, origin on the ground at the block's
                     south-west corner, game (ORIGIN_X, ORIGIN_Z): the
                     landmark anchor in src/main.js; Blender x = game x,
                     Blender y = -game z)
  <out>.props.json   its palms and trees, placed by the game (extraProps)
  <out>.json         the block: city buildings removed ("replace"), city
                     ground cut out ("cut", the model has its own),
                     driveways closed to the traffic ("closedRoads")

    blender -b --python tools/build_hospital_moulay_youssef.py -- assets/hospital_moulay_youssef.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]

# The block, game (x, z), inside its sidewalks (city tiles): south-west,
# north-west (boulevard Moulay Youssef between them), north-east, south-east
BLOCK = [(48.0, 282.5), (21.5, 132.5), (116.0, 86.5), (151.5, 231.5)]
ORIGIN_X, ORIGIN_Z = BLOCK[0]
# Frame: u along the boulevard's wall toward the north, v toward the
# boulevard (west); the block is at v < 0
_d = np.array(BLOCK[1]) - np.array(BLOCK[0])
U = tuple(_d / np.linalg.norm(_d))
V = (U[1], -U[0])
if V[0] > 0: V = (-V[0], -V[1])

FLOOR = 3.6
GROUND = 4.5
ROOF = GROUND + 3 * FLOOR        # 15.3
PARAPET = ROOF + 0.9
MAIN = (30.0, 130.0, -50.0, -32.0)          # u0, u1, v0, v1 (front at v1)
WINGS = [(30.0, 48.0), (112.0, 130.0)]      # u ranges, from the main building back to WING_BACK
WING_BACK = -92.0
ANNEX = (135.0, 160.0, -56.0, -24.0, 5.2)   # u0, u1, v0, v1, height
MID = 80.0                                  # the glass bay, the dome, the gate
GATE = (66.0, 94.0)                         # opening in the boulevard's wall
PARK = (34.0, 126.0, -30.0, -4.0)           # car park (u0, u1, v0, v1)

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(23)


# --- Textures ----------------------------------------------------------------------
def noise(n, cells):
    g = RNG.random((cells, cells))
    x = np.arange(n) * cells / n
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, j] * f[None, :]
    b = g[j][:, i] * (1 - f)[None, :] + g[j][:, j] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def grain(n):
    return 0.5 * noise(n, 8) + 0.3 * noise(n, 32) + 0.2 * RNG.random((n, n))


def image(name, rgb, alpha=None):
    """numpy (h, w, 3) sRGB 0..1, row 0 at the bottom -> packed Blender image."""
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def render_tex(color, n=512, stains=0.05):
    g = grain(n)
    v = 1.0 + 0.05 * (g - 0.5) - stains * np.clip(noise(n, 12) - 0.6, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def window_tex(bars=False, w=256, h=320):
    """Window, 1.3 m x 1.6 m: dark blue glass, grey aluminium frame, a
    transom; bars: a white grille in front (ground floor)."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.10, 0.15, 0.24]) * (0.75 + 0.6 * yy[..., None]) + 0.03 * RNG.random((h, w, 1))
    rgb += 0.10 * (np.sin(xx * 7 + yy * 4) > 0.75)[..., None]
    frame = (xx < 0.06) | (xx > 0.94) | (yy < 0.05) | (yy > 0.95) | (np.abs(xx - 0.5) < 0.025) | (np.abs(yy - 0.72) < 0.022)
    rgb[frame] = (0.62, 0.64, 0.66)
    if bars:
        g = ((xx * w) % 22 < 3) | (np.abs(yy - 0.3) < 0.01) | (np.abs(yy - 0.62) < 0.01)
        rgb[g] = (0.88, 0.88, 0.85)
    return rgb


def curtain_tex(w=512, h=1024):
    """Blue glass curtain wall, 4 m x 8 m: panes 1 m x 1.33 m, light mullions."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.16, 0.34, 0.60]) * (0.7 + 0.6 * yy[..., None]) + 0.04 * RNG.random((h, w, 1))
    rgb += 0.12 * (np.sin(xx * 5 + yy * 9) > 0.8)[..., None]
    mull = ((xx * 4) % 1 < 0.03) | ((yy * 6) % 1 < 0.02)
    rgb[mull] = (0.80, 0.82, 0.84)
    return rgb


def railing_tex(w=512, h=256):
    """Dark railing panel, 2.5 m x 1.6 m: bars every 12 cm, two rails, a
    spear on each bar; alpha 0 between the bars."""
    a = np.zeros((h, w))
    xx = np.arange(w)[None, :] / w * 2.5 * np.ones((h, 1))
    yy = np.arange(h)[:, None] / h * 1.6 * np.ones((1, w))
    bx = xx % 0.12
    a[(bx < 0.02) & (yy < 1.5)] = 1
    a[(yy >= 1.5) & (np.abs(bx - 0.01) < 0.035 * (1.6 - yy) / 0.1)] = 1
    a[(np.abs(yy - 0.1) < 0.025) | (np.abs(yy - 1.38) < 0.025)] = 1
    return np.ones((h, w, 3)) * 0.10, a


def pavers_tex(n=512, size=4.0):
    """Beige concrete pavers, 4 m x 4 m: 20 cm x 10 cm bricks, herringbone-free."""
    yy, xx = np.mgrid[0:n, 0:n] / n * size
    row = (yy // 0.1).astype(int)
    xs = xx + (row % 2) * 0.1
    joint = ((xs % 0.2) < 0.008) | ((yy % 0.1) < 0.008)
    tone = 0.92 + 0.08 * RNG.random((int(size / 0.1) + 1, int(size / 0.2) + 2))[row, (xs // 0.2).astype(int)]
    base = np.array([0.78, 0.70, 0.60]) * (tone * (0.95 + 0.06 * grain(n)))[..., None]
    base[joint] *= 0.75
    return base


def asphalt_tex(n=512):
    g = grain(n)
    v = 0.34 + 0.06 * (g - 0.5) + 0.04 * (noise(n, 5) - 0.5)
    return np.stack([v, v, v * 1.03], -1)


def stripes_tex(w=256, h=32):
    """Red and white curb stripes, 1 m per stripe pair."""
    xx = np.arange(w)[None, :] / w * np.ones((h, 1))
    rgb = np.where(((xx * 2) % 1 < 0.5)[..., None], np.array([0.78, 0.10, 0.09]), np.array([0.93, 0.93, 0.90]))
    return rgb


def flag_tex(w=300, h=200):
    """Morocco: red, a green five-pointed star outline (pentagram)."""
    rgb = np.ones((h, w, 3)) * np.array([0.76, 0.07, 0.10])
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy, r = w / 2, h / 2, h * 0.32
    pts = [(cx + r * math.sin(2 * math.pi * k / 5), cy + r * math.cos(2 * math.pi * k / 5)) for k in range(5)]
    for k in range(5):
        (x0, y0), (x1, y1) = pts[k], pts[(k + 2) % 5]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(xx - x0 - t * dx, yy - y0 - t * dy)
        rgb[d < h * 0.025] = (0.0, 0.38, 0.20)
    return rgb


def mat(name, color, rough, metal=0.0, tex=None, alpha=False, decal=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not (decal or alpha)
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


OCHRE = (0.89, 0.74, 0.47)
CREAM = (0.94, 0.88, 0.75)
grass_img = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg'))
grass_img.pack()
TEX_SIZE = {'ochre': (4.0, 4.0), 'cream': (4.0, 4.0), 'white': (4.0, 4.0), 'pavers': (4.0, 4.0), 'asphalt': (6.0, 6.0),
            'lawn': (4.0, 4.0), 'roof': (6.0, 6.0), 'curtain': (4.0, 8.0), 'railing': (2.5, 1.6), 'stripes': (1.0, 0.3),
            'tiles': (1.0, 1.0)}
MATS = {
    'ochre': mat('hosp_ochre', (1, 1, 1), 0.85, tex=image('hosp_ochre', render_tex(OCHRE))),
    'cream': mat('hosp_cream', (1, 1, 1), 0.85, tex=image('hosp_cream', render_tex(CREAM))),
    'white': mat('hosp_white', (1, 1, 1), 0.85, tex=image('hosp_white', render_tex((0.93, 0.92, 0.89), stains=0.12))),
    'roof': mat('hosp_roof', (1, 1, 1), 0.95, tex=image('hosp_roof', render_tex((0.62, 0.61, 0.59), stains=0.1))),
    'window': mat('hosp_window', (1, 1, 1), 0.2, 0.3, tex=image('hosp_window', window_tex()), decal=True),
    'barred': mat('hosp_barred', (1, 1, 1), 0.3, 0.2, tex=image('hosp_barred', window_tex(True)), decal=True),
    'curtain': mat('hosp_curtain', (1, 1, 1), 0.08, 0.6, tex=image('hosp_curtain', curtain_tex()), decal=True),
    'railing': mat('hosp_railing', (1, 1, 1), 0.5, 0.6, tex=image('hosp_railing', *railing_tex()), alpha=True),
    'metal': mat('hosp_metal', (0.74, 0.76, 0.78), 0.3, 0.9),
    'dark': mat('hosp_dark', (0.05, 0.05, 0.05), 0.5, decal=True),
    'unit': mat('hosp_unit', (0.70, 0.71, 0.72), 0.5, 0.3),
    'pavers': mat('hosp_pavers', (1, 1, 1), 0.9, tex=image('hosp_pavers', pavers_tex()), decal=True),
    'asphalt': mat('hosp_asphalt', (1, 1, 1), 0.9, tex=image('hosp_asphalt', asphalt_tex()), decal=True),
    'paint': mat('hosp_paint', (0.93, 0.93, 0.90), 0.6, decal=True),
    'lawn': mat('hosp_lawn', (1, 1, 1), 0.95, tex=grass_img, decal=True),
    'stripes': mat('hosp_stripes', (1, 1, 1), 0.6, tex=image('hosp_stripes', stripes_tex())),
    'tiles': mat('hosp_tiles', (0.20, 0.42, 0.75), 0.3),
    'flag': mat('hosp_flag', (1, 1, 1), 0.8, tex=image('hosp_flag', flag_tex()), decal=True),
    'letters': mat('hosp_letters', (0.08, 0.08, 0.09), 0.5),
    'white_letters': mat('hosp_white_letters', (0.95, 0.95, 0.95), 0.5),
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
Ub = Vector((U[0], -U[1], 0))
Vb = Vector((V[0], -V[1], 0))
ONE = ((0, 0), (1, 0), (1, 1), (0, 1))


def L(u, v, h=0.0):
    return Ub * u + Vb * v + UP * h


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def to_uv(x, z):
    d = np.array([x - ORIGIN_X, z - ORIGIN_Z])
    return float(d @ np.array(U)), float(d @ np.array(V))


def box(key, origin, a, b, c):
    bm = meshes[key]
    pts = [origin + a * i + b * j + c * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def lbox(key, u0, u1, v0, v1, h0, h1):
    box(key, L(u0, v0, h0), Ub * (u1 - u0), Vb * (v1 - v0), UP * (h1 - h0))


def quad(key, a, b, c, d, uv=None):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    if uv:
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def poly(key, pts):
    bm = meshes[key]
    return bm.faces.new([bm.verts.new(p) for p in pts])


def ground(key, pts_uv, h):
    poly(key, [L(u, v, h) for u, v in pts_uv])


def cylinder(key, base, r, h, n=24, cap=True):
    bm = meshes[key]
    lo = [bm.verts.new(base + Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0))) for i in range(n)]
    hi = [bm.verts.new(v.co + UP * h) for v in lo]
    if cap:
        bm.faces.new(hi)
        bm.faces.new(lo[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def rod(key, a, b, r=0.05):
    """Thin square bar from a to b."""
    d = b - a
    t = d.cross(UP if abs(d.normalized().z) < 0.9 else Vector((1, 0, 0))).normalized() * r
    s = d.cross(t).normalized() * r
    box(key, a - t / 2 - s / 2, t, s, d)


# --- Windows ----------------------------------------------------------------------
def window(p, t, n, w=1.3, h=1.6, key='window'):
    """Window on a wall: p = bottom-left on the wall, t along it, n out of it;
    cream frame standing out around it, a sill."""
    quad(key, p + n * 0.01, p + t * w + n * 0.01, p + t * w + UP * h + n * 0.01, p + UP * h + n * 0.01, ONE)
    f = 0.15
    box('cream', p - t * f - UP * f, t * f, n * 0.12, UP * (h + 2 * f))
    box('cream', p + t * w - UP * 0.0 - UP * f, t * f, n * 0.12, UP * (h + 2 * f))
    box('cream', p + UP * h, t * w, n * 0.12, UP * f)
    box('cream', p - t * 0.25 - UP * 0.18, t * (w + 0.5), n * 0.22, UP * 0.12)


def floors_windows(p, t, n, x0, x1, pitch=2.5, skip=()):
    """Windows every `pitch` m from x0 to x1 on each floor of a wall."""
    k = int((x1 - x0) // pitch)
    if k < 1: return
    off = x0 + (x1 - x0 - k * pitch) / 2 + pitch / 2
    for fl in range(4):
        z = 1.1 if fl == 0 else GROUND + (fl - 1) * FLOOR + 1.0
        for i in range(k):
            c = off + i * pitch
            if any(a - 0.8 < c < b + 0.8 for a, b in skip): continue
            window(p + t * (c - 0.65) + UP * z, t, n, key='barred' if fl == 0 else 'window')


def wall_windows(a, b, skip=(), pitch=2.5):
    """Windows on the outside of the wall from a to b (Blender points; the
    outside on the right: going +Ub it is the back, -Vb; going +Vb, +Ub).
    skip: ranges of distance from a left plain."""
    t = (b - a)
    length = t.length
    t.normalize()
    n = Vector((t.y, -t.x, 0))
    floors_windows(a, t, n, 1.0, length - 1.0, pitch, skip)


# --- Main building --------------------------------------------------------------
u0, u1, v0, v1 = MAIN
lbox('ochre', u0, u1, v0, v1, 0, ROOF)
lbox('roof', u0 + 0.3, u1 - 0.3, v0 + 0.3, v1 - 0.3, ROOF, ROOF + 0.02)
for a0, a1, b0, b1 in ((u0, u1, v0, v0 + 0.3), (u0, u1, v1 - 0.3, v1), (u0, u0 + 0.3, v0, v1), (u1 - 0.3, u1, v0, v1)):
    lbox('cream', a0, a1, b0, b1, ROOF, PARAPET)
lbox('cream', u0 - 0.2, u1 + 0.2, v0 - 0.2, v1 + 0.2, ROOF - 0.5, ROOF)          # cornice band
lbox('cream', u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1, 0, 0.8)                     # plinth
# Front: cream pilasters every 10 m standing out, the end pavilions in cream
for k in range(int((u1 - u0) // 10) + 1):
    uc = u0 + k * 10
    if abs(uc - MID) < 8: continue
    lbox('cream', uc - 0.7, uc + 0.7, v1, v1 + 0.35, 0, ROOF + 0.4)
for a, b in ((u0, u0 + 7), (u1 - 7, u1)):
    lbox('cream', a, b, v1, v1 + 0.6, 0, PARAPET + 0.8)
    lbox('cream', a, b, v0 - 0.6, v0, 0, PARAPET + 0.8)
# Floor bands in cream
for z in (GROUND, GROUND + FLOOR, GROUND + 2 * FLOOR):
    lbox('cream', u0, u1, v1, v1 + 0.15, z - 0.12, z + 0.12)
# Front windows on the wall, clear of the pilasters and of the glass bay;
# the end pavilions' windows on their own front
front_skip = [(MID - u0 - 7.5, MID - u0 + 7.5)] + [(k * 10 - 0.7, k * 10 + 0.7) for k in range(int((u1 - u0) // 10) + 1)]
floors_windows(L(u0, v1), Ub, Vb, 7.0, u1 - u0 - 7.0, skip=front_skip)
floors_windows(L(u0, v1 + 0.6), Ub, Vb, 0.0, 7.0, pitch=3.0)
floors_windows(L(u0, v1 + 0.6), Ub, Vb, u1 - u0 - 7.0, u1 - u0, pitch=3.0)
wing_skip = [(a - u0 - 0.5, b - u0 + 0.5) for a, b in WINGS]
wall_windows(L(u0, v0), L(u1, v0), skip=wing_skip)     # back, between the wings
wall_windows(L(u0, v1), L(u0, v0))                      # south end
wall_windows(L(u1, v0), L(u1, v1))                      # north end

# Glass bay in the middle: cream surround, blue glass with an arched top
GW = 4.0           # half width of the glass
BAY_FRONT = v1 + 1.8
TOP = PARAPET + 2.6
lbox('cream', MID - GW - 1.6, MID - GW, v1, BAY_FRONT, 0, TOP)
lbox('cream', MID + GW, MID + GW + 1.6, v1, BAY_FRONT, 0, TOP)
lbox('cream', MID - GW - 1.6, MID + GW + 1.6, v1, BAY_FRONT, TOP, TOP + 1.0)
spring = TOP - GW - 0.4
arch = [L(MID - GW, BAY_FRONT - 0.6, 0.0), L(MID + GW, BAY_FRONT - 0.6, 0.0)]
for i in range(13):
    a = math.pi * i / 12
    arch.append(L(MID + GW * math.cos(a), BAY_FRONT - 0.6, spring + GW * math.sin(a)))
f = poly('curtain', arch)
lay = meshes['curtain'].loops.layers.uv.verify()
for l in f.loops:
    co = l.vert.co
    l[lay].uv = ((co.dot(Ub) - MID + GW) / 4.0, co.z / 8.0)
# fill above the arch, in the surround's plane
pts = [L(MID - GW, BAY_FRONT - 0.5, spring)] + [L(MID + GW * math.cos(math.pi - math.pi * i / 12), BAY_FRONT - 0.5, spring + GW * math.sin(math.pi - math.pi * i / 12)) for i in range(13)]
pts += [L(MID + GW, BAY_FRONT - 0.5, TOP), L(MID - GW, BAY_FRONT - 0.5, TOP)]
poly('cream', [pts[0]] + pts[1:14] + [pts[14], pts[15]])
lbox('cream', MID - GW, MID + GW, v1, BAY_FRONT - 0.6, spring, TOP)               # behind the fill
lbox('cream', MID - GW - 1.6, MID + GW + 1.6, BAY_FRONT, BAY_FRONT + 0.4, TOP - 1.2, TOP - 0.9)  # gold-like band
# Entrance: canopy on two posts, three glass doors, steps
lbox('cream', MID - 8.0, MID + 8.0, v1, BAY_FRONT + 3.8, 4.1, 4.5)
lbox('cream', MID - 8.2, MID + 8.2, BAY_FRONT + 3.6, BAY_FRONT + 4.0, 3.8, 4.6)
for su in (-7.5, 7.5):
    lbox('cream', MID + su - 0.25, MID + su + 0.25, BAY_FRONT + 3.3, BAY_FRONT + 3.8, 0.6, 4.1)
for i, du in enumerate((-3.6, -1.2, 1.2)):
    a = L(MID + du, BAY_FRONT - 0.55, 0.6)
    quad('curtain', a, a + Ub * 2.4, a + Ub * 2.4 + UP * 2.8, a + UP * 2.8, ((0, 0), (0.6, 0), (0.6, 0.35), (0, 0.35)))
lbox('pavers', MID - 8.0, MID + 8.0, v1, BAY_FRONT + 3.8, 0, 0.6)                   # landing
for i in range(4):
    lbox('pavers', MID - 6.0, MID + 6.0, BAY_FRONT + 3.8, BAY_FRONT + 3.8 + 0.35 * (4 - i), 0, 0.15 * (i + 1))

# Dome on the roof: a cream drum, a lattice of steel ribs, a finial; the flag
DC = L(MID, (v0 + v1) / 2)
cylinder('cream', DC + UP * PARAPET, 5.0, 1.0)
cylinder('ochre', DC + UP * (PARAPET + 1.0), 4.4, 0.5)
R = 4.2
base = PARAPET + 1.5
for k in range(16):                     # meridians
    a = 2 * math.pi * k / 16
    prev = None
    for i in range(9):
        e = math.pi / 2 * i / 8
        p = DC + Vector((R * math.cos(e) * math.cos(a), R * math.cos(e) * math.sin(a), base + R * math.sin(e)))
        if prev is not None: rod('metal', prev, p, 0.08)
        prev = p
for e in (0.0, 0.35, 0.7, 1.05):        # parallels
    r = R * math.cos(e)
    for k in range(32):
        a0, a1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
        rod('metal', DC + Vector((r * math.cos(a0), r * math.sin(a0), base + R * math.sin(e))),
            DC + Vector((r * math.cos(a1), r * math.sin(a1), base + R * math.sin(e))), 0.07)
cylinder('metal', DC + UP * (base + R), 0.12, 2.0, 8)
pole = DC + UP * (base + R + 2.0)
rod('metal', pole, pole + UP * 3.5, 0.06)
fl = pole + UP * 3.4
quad('flag', fl - Vb * 0.0, fl - Vb * 0.0 + Ub * 2.4, fl + Ub * 2.4 - UP * 1.6, fl - UP * 1.6, ((0, 1), (1, 1), (1, 0), (0, 0)))

# Roof: units and ducts
for uu, vv in ((36, -46), (40, -46), (44, -46), (118, -46), (122, -46), (126, -46), (58, -38), (102, -38)):
    lbox('unit', uu - 1.2, uu + 1.2, vv - 1.0, vv + 1.0, ROOF, ROOF + 1.4)
    cylinder('dark', L(uu, vv, ROOF + 1.41), 0.5, 0.02, 12)
for a, b in ((36, 58), (102, 126)):
    lbox('metal', a, b, -42.5, -42.0, ROOF + 0.3, ROOF + 0.8)
for uu in (50, 110):
    lbox('cream', uu - 6, uu + 6, -48, -42, ROOF, ROOF + 2.6)      # stair and lift houses

# Names on the roof, facing the boulevard
def text(body, u, h, size, font, key='letters', v=None, align='CENTER'):
    bpy.ops.object.text_add(location=L(u, (v1 + 0.6) if v is None else v, h))
    o = bpy.context.object
    o.data.body = body
    o.data.font = bpy.data.fonts.load(font)
    o.data.align_x = align
    o.data.size = size
    o.data.extrude = 0.08
    o.rotation_euler = (math.pi / 2, 0, math.atan2(-Ub.y, -Ub.x))  # reads from the boulevard
    o.data.materials.append(MATS[key])
    return o


BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
text('Centre Hospitalier Régional', 102, PARAPET + 1.9, 1.15, BOLD)   # seen from the boulevard: French on the left,
text('Moulay Youssef', 102, PARAPET + 0.5, 1.15, BOLD)                # Arabic on the right (as on the picture)
# "المركز الاستشفائي الجهوي" / "مولاي يوسف", shaped (presentation forms), visual order
AR1 = 'ﻱﻮﻬﺠﻟﺍ ﻲﺋﺎﻔﺸﺘﺳﻻﺍ ﺰﻛﺮﻤﻟﺍ'
AR2 = 'ﻒﺳﻮﻳ ﻱﻻﻮﻣ'
text(AR1, 58, PARAPET + 1.9, 1.3, BOLD)
text(AR2, 58, PARAPET + 0.4, 1.3, BOLD)
for uu in (58, 102):                    # the letters' frames
    for du in (-8, 8):
        rod('metal', L(uu + du, v1 + 0.45, ROOF), L(uu + du, v1 + 0.45, PARAPET + 3.2), 0.08)
    rod('metal', L(uu - 8, v1 + 0.45, PARAPET + 0.3), L(uu + 8, v1 + 0.45, PARAPET + 0.3), 0.06)

# --- Wings and annex ----------------------------------------------------------------
for a, b in WINGS:
    lbox('ochre', a, b, WING_BACK, v0, 0, ROOF)
    lbox('roof', a + 0.3, b - 0.3, WING_BACK + 0.3, v0 + 0.3, ROOF, ROOF + 0.02)
    for a0, a1, b0, b1 in ((a, b, WING_BACK, WING_BACK + 0.3), (a, a + 0.3, WING_BACK, v0), (b - 0.3, b, WING_BACK, v0)):
        lbox('cream', a0, a1, b0, b1, ROOF, PARAPET)
    lbox('cream', a - 0.2, b + 0.2, WING_BACK - 0.2, v0, ROOF - 0.5, ROOF)
    lbox('cream', a - 0.1, b + 0.1, WING_BACK - 0.1, v0, 0, 0.8)
    for z in (GROUND, GROUND + FLOOR, GROUND + 2 * FLOOR):
        lbox('cream', a - 0.15, b + 0.15, WING_BACK - 0.15, v0, z - 0.12, z + 0.12)
    wall_windows(L(a, v0), L(a, WING_BACK))
    wall_windows(L(b, WING_BACK), L(b, v0))
    wall_windows(L(a, WING_BACK), L(b, WING_BACK))
    lbox('unit', (a + b) / 2 - 1.5, (a + b) / 2 + 1.5, -75, -72, ROOF, ROOF + 1.4)

a0, a1, b0, b1, ah = ANNEX
lbox('cream', a0, a1, b0, b1, 0, ah)
lbox('ochre', a0 - 0.1, a1 + 0.1, b0 - 0.1, b1 + 0.1, ah - 0.6, ah)
lbox('roof', a0 + 0.3, a1 - 0.3, b0 + 0.3, b1 - 0.3, ah, ah + 0.02)
for x0, x1, y0, y1 in ((a0, a1, b0, b0 + 0.3), (a0, a1, b1 - 0.3, b1), (a0, a0 + 0.3, b0, b1), (a1 - 0.3, a1, b0, b1)):
    lbox('cream', x0, x1, y0, y1, ah, ah + 0.7)
for uu, vv in ((140, -45), (144, -45), (150, -35), (154, -35)):
    lbox('unit', uu - 1.0, uu + 1.0, vv - 0.8, vv + 0.8, ah, ah + 1.2)
lbox('metal', 139, 155, -40.2, -39.8, ah + 0.3, ah + 0.7)
t = Ub
for x in range(4):                      # windows of the annex front and side
    p = L(a0 + 2.5 + x * 5.5, b1 + 0.01, 1.2)
    quad('window', p, p + Ub * 2.6, p + Ub * 2.6 + UP * 1.6, p + UP * 1.6, ONE)
lbox('cream', a0 + 6, a0 + 16, b1, b1 + 4.0, 3.2, 3.5)                           # porch
for su in (a0 + 6.3, a0 + 15.7):
    lbox('cream', su - 0.2, su + 0.2, b1 + 3.6, b1 + 4.0, 0, 3.2)
p = L(a0 + 8, b1 + 0.02, 0.0)
quad('curtain', p, p + Ub * 6, p + Ub * 6 + UP * 2.8, p + UP * 2.8, ((0, 0), (1.5, 0), (1.5, 0.35), (0, 0.35)))

# --- Grounds ---------------------------------------------------------------------------
BLOCK_UV = [to_uv(*p) for p in BLOCK]
ground('pavers', BLOCK_UV, 0.02)
pu0, pu1, pv0, pv1 = PARK
ground('asphalt', [(pu0, pv0), (pu1, pv0), (pu1, pv1), (pu0, pv1)], 0.04)
ground('asphalt', [(GATE[0] + 2, pv1), (GATE[1] - 2, pv1), (GATE[1] - 2, 0.3), (GATE[0] + 2, 0.3)], 0.04)
# Bays: two rows facing the aisle, 2.5 m wide, 5 m deep
for row_v0, row_v1 in ((pv1 - 5.5, pv1 - 0.5), (pv0 + 0.5, pv0 + 5.5)):
    u = pu0 + 1.0
    while u < pu1 - 1.0:
        if not (MID - 4.5 < u < MID + 4.5):
            lbox('paint', u - 0.06, u + 0.06, row_v0, row_v1, 0.05, 0.06)
        u += 2.5
# Middle strip of the car park: curbs in red and white, lawn
lbox('stripes', MID - 2.2, MID + 2.2, pv0 + 7.0, pv1 - 7.0, 0.04, 0.2)
ground('lawn', [(MID - 1.9, pv0 + 7.3), (MID + 1.9, pv0 + 7.3), (MID + 1.9, pv1 - 7.3), (MID - 1.9, pv1 - 7.3)], 0.21)
# Lawns: along the walls inside, before the building, the garden between the wings
for poly_uv in ([(3.0, -1.0), (GATE[0] - 1.0, -1.0), (GATE[0] - 1.0, -3.5), (3.0, -3.5)],
                [(GATE[1] + 1.0, -1.0), (148.0, -1.0), (148.0, -3.5), (GATE[1] + 1.0, -3.5)],
                [(u0, v1 - 0.01 + 0.0 - 0.0 + 0.0), (MID - 9, v1), (MID - 9, pv0), (u0, pv0)],
                [(MID + 9, v1), (u1, v1), (u1, pv0), (MID + 9, pv0)],
                [(WINGS[0][1] + 3, WING_BACK + 2), (WINGS[1][0] - 3, WING_BACK + 2), (WINGS[1][0] - 3, v0 - 3), (WINGS[0][1] + 3, v0 - 3)]):
    ground('lawn', poly_uv, 0.05)

# --- Gate on the boulevard ---------------------------------------------------------------
g0, g1 = GATE
BEAM = (4.0, 5.1)
lbox('cream', g0 - 0.6, g1 + 0.6, -2.0, 2.0, BEAM[0], BEAM[1])
lbox('cream', g0 - 0.8, g1 + 0.8, -2.2, 2.2, BEAM[1], BEAM[1] + 0.25)
for uu in (g0, g1):
    lbox('cream', uu - 0.7, uu + 0.7, -1.2, 1.2, 0, BEAM[0])
    lbox('stripes', uu - 0.8, uu + 0.8, -1.3, 1.3, 0, 0.5)
# Black panels with the names, on the beam's front (toward the boulevard)
for a, b in ((g0 + 1.0, MID - 2.8), (MID + 2.8, g1 - 1.0)):
    lbox('dark', a, b, 2.0, 2.12, BEAM[0] + 0.1, BEAM[1] - 0.05)
FR_U, AR_U = (MID + 2.8 + g1 - 1.0) / 2, (g0 + 1.0 + MID - 2.8) / 2     # French on the left seen from the boulevard
text('Centre Hospitalier Régional', FR_U, BEAM[0] + 0.62, 0.42, BOLD, 'white_letters', v=2.14)
text('Moulay Youssef', FR_U, BEAM[0] + 0.16, 0.42, BOLD, 'white_letters', v=2.14)
text(AR1, AR_U, BEAM[0] + 0.6, 0.45, BOLD, 'white_letters', v=2.14)
text(AR2, AR_U, BEAM[0] + 0.12, 0.45, BOLD, 'white_letters', v=2.14)
# Guard's booth in the middle: blue tiles at its foot, a window, a steel arch over it
lbox('stripes', MID - 2.3, MID + 2.3, -2.5, 2.5, 0, 0.2)
lbox('tiles', MID - 1.9, MID + 1.9, -2.1, 2.1, 0.2, 1.1)
lbox('white', MID - 1.8, MID + 1.8, -2.0, 2.0, 1.1, 3.4)
lbox('cream', MID - 2.1, MID + 2.1, -2.3, 2.3, 3.4, BEAM[0])
p = L(MID - 1.2, 2.02, 1.4)
quad('window', p, p + Ub * 2.4, p + Ub * 2.4 + UP * 1.5, p + UP * 1.5, ONE)
for k in range(5):
    a = math.pi * k / 4
    rod('metal', L(MID - 2.0 * math.cos(a), -2.0, BEAM[1] + 0.25 + 1.6 * math.sin(a)), L(MID - 2.0 * math.cos(a), 2.0, BEAM[1] + 0.25 + 1.6 * math.sin(a)), 0.05)
for s in (-2.0, 2.0):
    prev = None
    for k in range(9):
        a = math.pi * k / 8
        q = L(MID - 2.0 * math.cos(a), s, BEAM[1] + 0.25 + 1.6 * math.sin(a))
        if prev is not None: rod('metal', prev, q, 0.05)
        prev = q
# Red and white curbs along the driveway
for uu in (g0 + 2.0, g1 - 2.0):
    lbox('stripes', uu - 0.15, uu + 0.15, pv1, 0.3, 0.04, 0.2)


# --- Wall and railing around the block --------------------------------------------------
def fence(a, b):
    """Low white wall, dark railing panels, white pillars every 2.5 m."""
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    length = (b - a).length
    box('white', a - n * 0.2 - UP * 0.2, b - a, n * 0.4, UP * 0.9)
    box('cream', a - n * 0.25 + UP * 0.7, b - a, n * 0.5, UP * 0.08)
    k = max(1, round(length / 2.5))
    step = (b - a) / k
    for i in range(k + 1):
        p = a + step * i
        box('white', p - t * 0.22 - n * 0.22 - UP * 0.2, t * 0.44, n * 0.44, UP * 2.65)
        box('cream', p - t * 0.27 - n * 0.27 + UP * 2.45, t * 0.54, n * 0.54, UP * 0.12)
        if i < k:
            q = p + UP * 0.78
            quad('railing', q + t * 0.22, q + step - t * 0.22, q + step - t * 0.22 + UP * 1.6, q + t * 0.22 + UP * 1.6, ONE)


inset = 0.35
cu = np.mean([p for p in BLOCK_UV], axis=0)
IN = [tuple(np.array(p) + (cu - np.array(p)) / np.linalg.norm(cu - np.array(p)) * inset) for p in BLOCK_UV]
sw, nw, ne, se = IN
# boulevard side, cut at the gate
fence(L(*sw), L(g0 - 0.7, sw[1] + (nw[1] - sw[1]) * (g0 - sw[0]) / (nw[0] - sw[0])))
fence(L(g1 + 0.7, sw[1] + (nw[1] - sw[1]) * (g1 - sw[0]) / (nw[0] - sw[0])), L(*nw))
fence(L(*nw), L(*ne))
fence(L(*ne), L(*se))
fence(L(*se), L(*sw))


# --- Trees, written for the game -------------------------------------------------------
def game_of(u, v):
    return (ORIGIN_X + U[0] * u + V[0] * v, ORIGIN_Z + U[1] * u + V[1] * v)


PROPS = []
def put(kind, u, v):
    x, z = game_of(u, v)
    PROPS.append([kind, round(x, 2), 0.0, round(z, 2), 0.0])


for u in (8, 18, 28, 38, 48, 58, 102, 112, 122, 132, 142):          # palms along the boulevard's wall
    put('palm_free', u, -2.3)
for u in np.arange(MID - 1.0, MID + 1.1, 1.0) if False else (MID,):
    for v in (pv0 + 9.0, (pv0 + pv1) / 2, pv1 - 9.0):                 # middle strip of the car park
        put('palm_free', u, v)
for u in (36, 46, 56, 66, 94, 104, 114, 124):                         # before the building
    put('palm_free', u, v1 + 0.9)
for u, v in ((60, -60), (70, -70), (80, -62), (92, -72), (100, -60), (64, -82), (86, -84), (98, -86)):
    put('ficus_free', u, v)                                           # garden between the wings
# rows of leafy trees along the other walls
def row(a, b, step, inset_v):
    a, b = np.array(a), np.array(b)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    if np.dot(cu - a, n) < 0: n = -n
    for s in np.arange(step / 2, np.linalg.norm(b - a), step):
        p = a + d * s + n * inset_v
        put('ficus_free', *p)


row(nw, ne, 9.0, 3.0)
row(ne, se, 9.0, 3.0)
row(se, sw, 9.0, 3.0)


# --- Mesh objects and export ------------------------------------------------------------
def planar_uvs(bm, su, sv):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / su, l.vert.co.z / sv)


coll = bpy.context.scene.collection
FLAT = ('pavers', 'asphalt', 'lawn')
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('hosp_' + key)
    if key in FLAT:
        for f in bm.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    elif key not in ('railing', 'window', 'barred', 'curtain', 'flag', 'paint', 'dark'):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('hosp_' + key, me))
for o in list(coll.objects):
    if o.type == 'FONT':
        for x in coll.objects: x.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target='MESH')
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')

base = os.path.splitext(out)[0]
json.dump(PROPS, open(base + '.props.json', 'w'))
json.dump({'_doc': 'tools/build_hospital_moulay_youssef.py: the hospital block',
           'replace': [[list(p) for p in BLOCK]], 'cut': [[list(p) for p in BLOCK]],
           'closedRoads': [[list(p) for p in BLOCK]]}, open(base + '.json', 'w'), indent=1)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'props', len(PROPS), 'origin', ORIGIN_X, ORIGIN_Z)
