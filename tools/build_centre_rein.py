"""Builds the corner of boulevard Moulay Youssef and rue de Boukraa, in front
of the Moulay Youssef hospital, for the game, after a picture of it seen from
the boulevard (tools/reality/sources/centre_rein_moulay_youssef.jpeg): the
white eight-floor tower of the Centre du Rein Moulay Youssef (dialysis; red
frame around its entrance, its names on grey boards, a glass corner shop)
and the cream three-floor building beside it (bow windows, a white ground
floor with barred windows), carried on to the corner and along rue de
Boukraa (the area marked on the city map).

The facades seen from the boulevard are the picture's, straightened (a
homography from the corners measured on it); the cream building's added
lengths repeat its middle bays; the faces nobody sees are plain. They stand
on the city map's footprints (tile_0_-1), whose buildings they replace.

Writes:
  <out>.glb    the model (meters, origin on the ground at game (ORIGIN_X,
               ORIGIN_Z): the landmark anchor in src/main.js; Blender x =
               game x, Blender y = -game z)
  <out>.json   the city buildings it replaces ("replace")

    blender -b --python tools/build_centre_rein.py -- assets/centre_rein.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
PICTURE = os.path.abspath('tools/reality/sources/centre_rein_moulay_youssef.jpeg')

# Footprints on the city map, game (x, z)
TOWER = [(58.2, 321.0), (74.8, 316.6), (78.9, 330.2), (61.8, 335.5)]          # NW, NE, SE, SW
CORNER = [(52.4, 299.4), (66.5, 291.7), (74.8, 316.6), (58.2, 321.0)]         # on the corner
BOUKRAA = [(66.5, 291.7), (89.5, 281.7), (95.0, 297.5), (71.8, 306.6)]        # along rue de Boukraa
ORIGIN_X, ORIGIN_Z = CORNER[0]
H_TOWER = 23.0
H_CREAM = 12.1
CHAMFER = 3.0          # the corner on rue de Boukraa, cut
CREAM_W = 14.0         # m of facade the picture shows of the cream building
BAY_W = 7.0            # its middle bays, repeated where it is carried on
# Corners of the facades on the picture (its pixels): top-left, top-right,
# bottom-right, bottom-left as seen from the street
Q_FRONT = [(898, 310), (1652, 30), (1755, 1712), (890, 1662)]
Q_SIDE = [(1652, 30), (1948, 372), (2055, 1622), (1755, 1712)]
Q_CREAM = [(197, 1082), (888, 945), (888, 1658), (156, 1611)]

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(7)


# --- Textures ----------------------------------------------------------------------
def image(name, rgb):
    """numpy (h, w, 3) sRGB 0..1, row 0 at the bottom -> packed Blender image."""
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


_pic = bpy.data.images.load(PICTURE)
PIC_W, PIC_H = _pic.size
PIC = np.array(_pic.pixels[:], np.float32).reshape(PIC_H, PIC_W, 4)[::-1, :, :3]   # row 0 at the top


def homography(src, dst):
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(a))
    return vt[-1].reshape(3, 3)


def rectify(quad, w, h):
    """The picture's quad (top-left, top-right, bottom-right, bottom-left)
    straightened to w x h pixels (bilinear), row 0 at the bottom."""
    hm = homography([(0, 0), (w, 0), (w, h), (0, h)], quad)
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    p = hm @ np.stack([xx.ravel(), yy.ravel(), np.ones(w * h)])
    x, y = np.clip(p[0] / p[2], 0, PIC_W - 1.001), np.clip(p[1] / p[2], 0, PIC_H - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    c = (PIC[y0, x0] * (1 - fx) * (1 - fy) + PIC[y0, x0 + 1] * fx * (1 - fy)
         + PIC[y0 + 1, x0] * (1 - fx) * fy + PIC[y0 + 1, x0 + 1] * fx * fy)
    return c.reshape(h, w, 3)[::-1]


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


def render_tex(color, n=256):
    v = 0.96 + 0.06 * noise(n, n, 8) + 0.03 * RNG.random((n, n))
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


front = rectify(Q_FRONT, 640, 1000)
side = rectify(Q_SIDE, 720, 1000)
cream = rectify(Q_CREAM, 760, 660)
bay = cream[:, int(760 * 0.42):int(760 * 0.42) + int(760 * BAY_W / CREAM_W)]   # two middle bays
CREAM_TINT = cream[int(660 * 0.55):int(660 * 0.75), int(760 * 0.3):int(760 * 0.4)].reshape(-1, 3).mean(0)


def mat(name, img, rough=0.85, color=(1, 1, 1)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    if img is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = img
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS = {
    'front': mat('rein_front', image('rein_front', front)),
    'side': mat('rein_side', image('rein_side', side)),
    'cream': mat('rein_cream', image('rein_cream', cream)),
    'bay': mat('rein_bay', image('rein_bay', bay)),
    'plain': mat('rein_plain', image('rein_plain', render_tex(CREAM_TINT))),
    'white': mat('rein_white', image('rein_white', render_tex((0.86, 0.85, 0.83)))),
    'roof': mat('rein_roof', image('rein_roof', render_tex((0.55, 0.54, 0.52))), 0.95),
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def face(key, p, q, h0, h1, u0=0.0, u1=1.0, center=None):
    """Wall between game points p and q from h0 to h1, facing away from
    `center`; the texture's u runs from u0 to u1 left to right as seen from
    outside, v over the height."""
    p, q = np.array(p), np.array(q)
    t = (q - p) / np.linalg.norm(q - p)
    n = np.array([-t[1], t[0]])
    if np.dot(np.array(center) - p, n) > 0: n = -n
    right = np.array([n[1], -n[0]])                   # the viewer faces -n
    if np.dot(q - p, right) < 0: p, q = q, p
    bm = meshes[key]
    vs = [bm.verts.new(v) for v in (G(*p, h0), G(*q, h0), G(*q, h1), G(*p, h1))]
    f = bm.faces.new(vs)
    lay = bm.loops.layers.uv.verify()
    for l, uv in zip(f.loops, ((u0, 0), (u1, 0), (u1, 1), (u0, 1))): l[lay].uv = uv
    return f


def cap(key, pts, h, scale=6.0):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(G(x, z, h)) for x, z in pts])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops: l[lay].uv = (l.vert.co.x / scale, l.vert.co.y / scale)


def length(p, q):
    return float(np.linalg.norm(np.array(q) - np.array(p)))


# --- The tower ------------------------------------------------------------------------
nw, ne, se, sw = TOWER
c = np.mean(TOWER, axis=0)
face('front', nw, sw, 0, H_TOWER, center=c)                  # on the boulevard
face('side', sw, se, 0, H_TOWER, center=c)                   # the side seen on the picture
face('side', ne, nw, 0, H_TOWER, center=c)                   # above the cream building
face('side', se, ne, 0, H_TOWER, center=c)
cap('roof', TOWER, H_TOWER)
# cornice slab around the roof, standing out
cn = [tuple(c + (np.array(p) - c) * (1 + 0.25 / np.linalg.norm(np.array(p) - c))) for p in TOWER]
for i in range(4):
    face('white', cn[i], cn[(i + 1) % 4], H_TOWER - 0.05, H_TOWER + 0.35, center=c)
cap('white', cn, H_TOWER + 0.35)
cap('white', cn, H_TOWER - 0.05)

# --- The cream building: on the corner and along rue de Boukraa -------------------------
cnw, cne, cse, csw = CORNER
cc = np.mean(CORNER + BOUKRAA, axis=0)
a = np.array(cnw)
west_in = tuple(a + (np.array(csw) - a) / length(cnw, csw) * CHAMFER)    # the corner cut
north_in = tuple(a + (np.array(cne) - a) / length(cnw, cne) * CHAMFER)
# Boulevard: the picture's facade against the tower, middle bays before it
west = length(west_in, csw)
extra = west - CREAM_W
k = west_in + (np.array(csw) - np.array(west_in)) / west * extra
face('bay', west_in, tuple(k), 0, H_CREAM, 0, extra / BAY_W, center=cc)
face('cream', tuple(k), csw, 0, H_CREAM, center=cc)
face('bay', north_in, west_in, 0, H_CREAM, 0, CHAMFER / BAY_W, center=cc)
# Rue de Boukraa: the bays all along
bn = BOUKRAA
for p, q in ((north_in, cne), (bn[0], bn[1])):
    face('bay', p, q, 0, H_CREAM, 0, length(p, q) / BAY_W, center=cc)
# what nobody sees
for p, q in ((bn[1], bn[2]), (bn[2], bn[3]), (bn[3], cse)):
    face('plain', p, q, 0, H_CREAM, center=cc)
face('plain', cse, csw, H_CREAM * 0.0, H_CREAM, center=cc)   # against the tower
roof = [north_in, cne, bn[1], bn[2], bn[3], cse, csw, west_in]
cap('roof', roof, H_CREAM)


# --- Mesh objects and export ------------------------------------------------------------
coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('rein_' + key)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('rein_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True,
                          export_image_format='JPEG', export_jpeg_quality=90)

base = os.path.splitext(out)[0]
zone = [CORNER[0], BOUKRAA[1], BOUKRAA[2], BOUKRAA[3], TOWER[1], TOWER[2], TOWER[3]]
json.dump({'_doc': 'tools/build_centre_rein.py: the city buildings it replaces',
           'replace': [[list(p) for p in zone]]}, open(base + '.json', 'w'), indent=1)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'origin', ORIGIN_X, ORIGIN_Z)
