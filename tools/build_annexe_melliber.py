"""Builds the Annexe of the Préfecture d'arrondissements de Casablanca-Anfa
(migration and passports service) on rue de Tiznit, against the Melliber
hotel, after
pictures of them (tools/reality/sources/annexe_melliber.jpeg, generated;
annexe_melliber_photo.png and annexe_melliber_street.png, real): along the
sidewalk a low white wall with a white railing over a garden, cream volumes
with cornices behind it, a small block with a vent grille, then the entrance:
three arches on square pillars (ochre porch in the shade, grilles) under the
band with the names in French and Arabic (cut out of the real picture),
steps, the flag on the roof; a white railing with a palm.

Writes:
  <out>.glb          the model (meters, origin on the ground at game
                     (ORIGIN_X, ORIGIN_Z): the landmark anchor in src/main.js;
                     Blender x = game x, Blender y = -game z)
  <out>.props.json   its trees (extraProps)
  <out>.json         the city buildings it replaces ("replace")

    blender -b --python tools/build_annexe_melliber.py -- assets/annexe_melliber.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
PICTURE = os.path.abspath('tools/reality/sources/annexe_melliber.jpeg')
PHOTO = os.path.abspath('tools/reality/sources/annexe_melliber_photo.png')

# The plot, game (x, z): on the sidewalk of rue de Tiznit from the hotel's
# corner to the street on the east, 15 m deep along both
FRONT_W = (55.8, 5.1)                 # against the hotel
FRONT_E = (85.5, -9.8)                # at the corner
BACK_E = (79.6, -23.6)
BACK_W = (50.4, -8.9)
ORIGIN_X, ORIGIN_Z = FRONT_W

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(5)


# --- Textures ----------------------------------------------------------------------
def noise(n, m, cells):
    g = RNG.random((cells, cells))
    def axis(k):
        x = np.arange(k) * cells / k
        i = x.astype(int)
        f = x - i
        return i, (i + 1) % cells, f * f * (3 - 2 * f)
    iy, jy, fy = axis(n)
    ix, jx, fx = axis(m)
    a = g[iy][:, ix] * (1 - fx)[None, :] + g[iy][:, jx] * fx[None, :]
    b = g[jy][:, ix] * (1 - fx)[None, :] + g[jy][:, jx] * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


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


_pic = bpy.data.images.load(PICTURE)
PIC_W, PIC_H = _pic.size
PIC = np.array(_pic.pixels[:], np.float32).reshape(PIC_H, PIC_W, 4)[:, :, :3]   # row 0 at the bottom
K = PIC_W / 2000                                                                  # boxes below on a 2000 px wide copy


def crop(box):
    x0, y0, x1, y1 = (round(v * K) for v in box)
    return PIC[PIC_H - y1:PIC_H - y0, x0:x1].copy()


_photo = bpy.data.images.load(PHOTO)
PHOTO_H = _photo.size[1]
PHOTO_PX = np.array(_photo.pixels[:], np.float32).reshape(PHOTO_H, _photo.size[0], 4)[:, :, :3]


def photo_crop(box):
    """Part of the real picture, its pixels from the top-left."""
    x0, y0, x1, y1 = box
    return PHOTO_PX[PHOTO_H - y1:PHOTO_H - y0, x0:x1].copy()


def render_tex(color, n=256, stains=0.06):
    v = 0.97 + 0.05 * noise(n, n, 8) + 0.02 * RNG.random((n, n)) - stains * np.clip(noise(n, n, 12) - 0.6, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def railing_tex(w=512, h=128):
    """White railing, 2.5 m x 1.1 m: flat bars every 10 cm, two rails, spikes."""
    xx = np.arange(w)[None, :] / w * 2.5 * np.ones((h, 1))
    yy = np.arange(h)[:, None] / h * 1.1 * np.ones((1, w))
    bx = xx % 0.10
    a = np.zeros((h, w))
    a[(bx < 0.025) & (yy < 1.0)] = 1
    a[(yy >= 1.0) & (np.abs(bx - 0.012) < 0.03 * (1.1 - yy) / 0.1)] = 1
    a[(np.abs(yy - 0.08) < 0.02) | (np.abs(yy - 0.9) < 0.02)] = 1
    return np.ones((h, w, 3)) * 0.9, a


def flag_tex(w=300, h=200):
    """Morocco: red, a green five-pointed star outline."""
    rgb = np.ones((h, w, 3)) * np.array([0.76, 0.07, 0.10])
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy, r = w / 2, h / 2, h * 0.32
    pts = [(cx + r * math.sin(2 * math.pi * k / 5), cy + r * math.cos(2 * math.pi * k / 5)) for k in range(5)]
    for k in range(5):
        (x0, y0), (x1, y1) = pts[k], pts[(k + 2) % 5]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        rgb[np.hypot(xx - x0 - t * dx, yy - y0 - t * dy) < h * 0.025] = (0.0, 0.38, 0.20)
    return rgb


def grille_tex(w=256, h=320):
    """Dark iron grille over a window behind the arches, 1.4 m x 1.8 m."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.20, 0.17, 0.14]) * (0.8 + 0.3 * yy[..., None])
    bars = ((xx * 14) % 1 < 0.18) | ((yy * 10) % 1 < 0.12)
    rgb[bars] = (0.12, 0.10, 0.09)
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
            cut = nodes.new('ShaderNodeMath')
            cut.operation = 'ROUND'                       # exported as a cut-out (alphaMode MASK)
            m.node_tree.links.new(t.outputs['Alpha'], cut.inputs[0])
            m.node_tree.links.new(cut.outputs[0], b.inputs['Alpha'])
    return m


CREAM = (0.93, 0.88, 0.72)       # from the pictures
WHITE = (0.92, 0.92, 0.89)
grass = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg'))
grass.pack()
TEX_SIZE = {'shade': (4.0, 4.0), 'cream': (4.0, 4.0), 'white': (4.0, 4.0), 'roof': (6.0, 6.0), 'pavers': (4.0, 4.0), 'lawn': (4.0, 4.0),
            'railing': (2.5, 1.1)}
MATS = {
    'cream': mat('annexe_cream', (1, 1, 1), 0.85, tex=image('annexe_cream', render_tex(CREAM)), decal=True),   # two-sided: the arches' fills
    'white': mat('annexe_white', (1, 1, 1), 0.85, tex=image('annexe_white', render_tex(WHITE, stains=0.1))),
    'roof': mat('annexe_roof', (1, 1, 1), 0.95, tex=image('annexe_roof', render_tex((0.62, 0.60, 0.57)))),
    'pavers': mat('annexe_pavers', (1, 1, 1), 0.9, tex=image('annexe_pavers', render_tex((0.72, 0.70, 0.66))), decal=True),
    'lawn': mat('annexe_lawn', (1, 1, 1), 0.95, tex=grass, decal=True),
    'railing': mat('annexe_railing', (1, 1, 1), 0.5, 0.3, tex=image('annexe_railing', *railing_tex()), alpha=True),
    'grille': mat('annexe_grille', (1, 1, 1), 0.6, 0.3, tex=image('annexe_grille', grille_tex()), decal=True),
    'sign': mat('annexe_sign', (1, 1, 1), 0.8, tex=image('annexe_sign', photo_crop((290, 338, 880, 436))), decal=True),
    'vent': mat('annexe_vent', (1, 1, 1), 0.8, tex=image('annexe_vent', crop((1068, 800, 1112, 935))), decal=True),
    'flag': mat('annexe_flag', (1, 1, 1), 0.8, tex=image('annexe_flag', flag_tex()), decal=True),
    'metal': mat('annexe_metal', (0.55, 0.57, 0.6), 0.4, 0.7),
    'shade': mat('annexe_shade', (1, 1, 1), 0.9, tex=image('annexe_shade', render_tex((0.80, 0.68, 0.36))), decal=True),   # ochre porch, as on the photo
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
ONE = ((0, 0), (1, 0), (1, 1), (0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


# Frame along the street: s from the hotel to the corner, d into the plot
_t = np.array(FRONT_E) - np.array(FRONT_W)
LENGTH = float(np.linalg.norm(_t))
T = _t / LENGTH
N = np.array([T[1], -T[0]])
if np.dot(np.array(BACK_W) - np.array(FRONT_W), N) < 0: N = -N
Tb, Nb = G(*(np.array(FRONT_W) + T)) - G(*FRONT_W), G(*(np.array(FRONT_W) + N)) - G(*FRONT_W)


def L(s, d, h=0.0):
    p = np.array(FRONT_W) + T * s + N * d
    return G(p[0], p[1], h)


def box(key, origin, a, b, c):
    bm = meshes[key]
    pts = [origin + a * i + b * j + c * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def lbox(key, s0, s1, d0, d1, h0, h1):
    box(key, L(s0, d0, h0), Tb * (s1 - s0), Nb * (d1 - d0), UP * (h1 - h0))


def quad(key, a, b, c, d, uv=None):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    if uv:
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def front(key, s0, s1, d, h0, h1):
    """Picture facing the street (-N), left to right = s0 to s1."""
    quad(key, L(s0, d, h0), L(s1, d, h0), L(s1, d, h1), L(s0, d, h1), ONE)


def side(d_, s, d0, d1, h0, h1, key):
    """Picture on the east side (+T) of a block, at s."""
    quad(key, L(s, d0, h0), L(s, d1, h0), L(s, d1, h1), L(s, d0, h1), ONE)


# --- Garden wall along the sidewalk -------------------------------------------------------
WALL_END = 8.6
lbox('white', 0.0, 1.4, 0.0, 0.6, 0, 2.6)                       # pillar against the hotel
lbox('white', 1.4, WALL_END, 0.0, 0.35, 0, 1.45)                # low white wall
lbox('white', 1.4, WALL_END, -0.05, 0.4, 1.45, 1.55)            # its coping


def railing(s0, s1, h0):
    for s in np.arange(s0, s1 - 0.1, 2.5):
        e = min(s + 2.5, s1)
        quad('railing', L(s, 0.17, h0), L(e, 0.17, h0), L(e, 0.17, h0 + 1.1), L(s, 0.17, h0 + 1.1),
             ((0, 0), ((e - s) / 2.5, 0), ((e - s) / 2.5, 1), (0, 1)))
        lbox('white', s - 0.05, s + 0.05, 0.12, 0.22, h0, h0 + 1.1)


railing(1.4, WALL_END, 1.55)
for s in (2.0, 5.0):                                            # panels standing out of the wall
    lbox('white', s, s + 2.2, -0.04, 0.0, 0.15, 1.35)

# --- Cream volumes with cornices, behind the garden ------------------------------------------
for s0, s1, d0, h in ((2.5, 7.0, 3.5, 5.2), (6.2, 10.6, 2.2, 4.8)):
    lbox('cream', s0, s1, d0, 15.0, 0, h)
    lbox('cream', s0 - 0.3, s1 + 0.3, d0 - 0.3, 15.0, h, h + 0.4)          # cornice
    lbox('roof', s0, s1, d0, 15.0, h + 0.4, h + 0.42)
lbox('cream', 8.6, 10.6, 0.0, 2.2, 0, 3.6)                      # small block on the sidewalk, vent grille
lbox('cream', 8.4, 10.8, -0.2, 2.2, 3.6, 3.9)
front('vent', 9.0, 10.2, -0.01, 0.9, 3.2)

# --- The entrance: arches, names, steps, flag ---------------------------------------------------
A0, A1 = 10.8, 21.6                   # the block
PORCH = 2.2                           # depth of the porch behind the arches
TOP = 7.8
BAND = (4.7, 7.5)                     # the names
lbox('cream', A0, A1, PORCH, 15.0, 0, TOP)                       # the building behind the porch
lbox('cream', A0, A1, 0.0, PORCH, 4.4, TOP)                      # over the arches
lbox('cream', A0 - 0.2, A1 + 0.2, -0.2, 15.0, TOP, TOP + 0.35)   # cornice
lbox('roof', A0, A1, 0.0, 15.0, TOP + 0.35, TOP + 0.37)
front('sign', A0 + 0.2, A1 - 0.2, -0.01, BAND[0], BAND[1])
# four square pillars, three round arches between them
P = 0.7
span = (A1 - A0 - 4 * P) / 3
for k in range(4):
    s = A0 + k * (P + span)
    lbox('cream', s, s + P, 0.0, 0.6, 0, 4.4)
    lbox('white', s - 0.05, s + P + 0.05, -0.05, 0.65, 0, 0.5)   # foot
for k in range(3):
    s0 = A0 + P + k * (P + span)
    r = span / 2
    spring = 4.4 - 0.25 - r                                       # the arch's top 25 cm under the band
    cx = s0 + r
    ring = [(cx + r * math.cos(math.pi * i / 12), spring + r * math.sin(math.pi * i / 12)) for i in range(13)]
    bm = meshes['cream']
    for (s1, h1), (s2, h2) in zip(ring, ring[1:]):                # fill above the curve, in the front plane
        bm.faces.new([bm.verts.new(L(s1, 0.0, h1)), bm.verts.new(L(s2, 0.0, h2)), bm.verts.new(L(s2, 0.0, 4.4)),
                      bm.verts.new(L(s1, 0.0, 4.4))][::-1])
    lbox('cream', s0, s0 + span, 0.0, 0.6, 4.4 - 0.01, 4.4)
    front('grille', cx - 0.8, cx + 0.8, PORCH - 0.02, 0.6, 3.0)  # door and windows behind their grilles
front('shade', A0, A1, PORCH - 0.01, 0.45, 4.4)                # the porch, in the shade
quad('shade', L(A0, 0.6, 4.39), L(A1, 0.6, 4.39), L(A1, PORCH, 4.39), L(A0, PORCH, 4.39))
lbox('pavers', A0 - 1.0, A1 + 0.3, -0.05, PORCH, 0, 0.45)       # porch floor
for i in range(3):                                               # steps down to the sidewalk
    lbox('pavers', A0 - 1.0, A1 + 0.3, -0.05 - 0.4 * (i + 1), -0.05 - 0.4 * i, 0, 0.45 - 0.15 * (i + 1))
pole = L(A1 - 2.0, 3.0, TOP + 0.37)
box('metal', pole - Vector((0.04, 0.04, 0)), Vector((0.08, 0, 0)), Vector((0, 0.08, 0)), UP * 4.5)
fl = pole + UP * 4.4
quad('flag', fl, fl - Tb * 2.1, fl - Tb * 2.1 - UP * 1.4, fl - UP * 1.4, ((0, 1), (1, 1), (1, 0), (0, 0)))

# --- White railing with a palm -----------------------------------------------------------------
B0 = 24.4
lbox('white', A1, B0, 0.0, 0.35, 0, 0.6)
railing(A1, B0, 0.6)
lbox('cream', A1, B0, 4.0, 15.0, 0, 4.0)                         # the yard's back, simple
# --- The rest of the plot, simple: the garden, the ground ----------------------------------------
lbox('cream', 10.6, A0, 6.0, 15.0, 0, 5.0)
bm = meshes['lawn']
bm.faces.new([bm.verts.new(L(s, d, 0.04)) for s, d in ((1.4, 0.4), (WALL_END, 0.4), (WALL_END, 2.2), (6.2, 2.2), (6.2, 3.5), (1.4, 3.5))])
bm.faces.new([bm.verts.new(L(s, d, 0.04)) for s, d in ((A1, 0.4), (B0, 0.4), (B0, 4.0), (A1, 4.0))])
bm = meshes['pavers']
bm.faces.new([bm.verts.new(L(s, d, 0.02)) for s, d in ((0, 0), (B0, 0), (B0, 15.0), (0, 15.0))])

# --- Trees, written for the game -------------------------------------------------------------
PROPS = []
def put(kind, s, d):
    p = np.array(FRONT_W) + T * s + N * d
    PROPS.append([kind, round(float(p[0]), 2), 0.0, round(float(p[1]), 2), 0.0])


put('ficus_free', 9.6, -1.4)                                    # the tree before the entrance
put('palm_free', 23.0, 1.8)                                     # the palm behind the railing
for s in (3.0, 6.0):
    put('palm_small_free', s, 2.0)                              # bushes over the garden wall


# --- Mesh objects and export ------------------------------------------------------------------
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
FLAT = ('pavers', 'lawn')
DECALS = ('sign', 'vent', 'grille', 'flag', 'railing', 'shade')
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('annexe_' + key)
    if key in FLAT:
        for f in bm.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    elif key not in DECALS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('annexe_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')

base = os.path.splitext(out)[0]
json.dump(PROPS, open(base + '.props.json', 'w'))
def game_of(s, d):
    p = np.array(FRONT_W) + T * s + N * d
    return [round(float(p[0]), 2), round(float(p[1]), 2)]


zone = [game_of(0, 0), game_of(B0, 0), game_of(B0, 15.0), game_of(0, 15.0)]      # up to the railing's end
json.dump({'_doc': 'tools/build_annexe_melliber.py: the city buildings it replaces', 'replace': [zone]},
          open(base + '.json', 'w'), indent=1)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'props', len(PROPS), 'origin', ORIGIN_X, ORIGIN_Z)
