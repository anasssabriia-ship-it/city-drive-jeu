"""The roundabout by the Megarama, as the user's picture
tools/reality/sources/models9/rond_point_megarama.jpeg (Gemini image,
2026-10-25): on its lawn (the map's: island of r 15.4 m at CENTER) the city's
« we CASA blanca » in 3D letters (red « we CASA » under its red arc, green
« blanca ») facing the Megarama, the Moroccan flag on a 7 m mast and the
blue roundabout sign; its grove of tall Washingtonias and the low palms at
their feet are the game's own trees (<out>.props.json).

    blender -b --python tools/build_rond_point_megarama.py -- assets/rond_point_megarama.glb

Writes <out>.glb (game coordinates: a landmark at the origin), <out>.props.json
(the palms: src/main.js extraProps) and <out>.json (replace, noTrees: the
map's trees on the island).
"""
import sys, os, math, json
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
CENTER = np.array([-3233.61, 987.12])     # the island (circle fitted to the map's lawn, tile_-4_-1)
R_LAWN = 15.4
MEGARAMA = np.array([-3235.7, 935.7])
face = (MEGARAMA - CENTER) / np.linalg.norm(MEGARAMA - CENTER)   # (the letters face it)
side = np.array([-face[1], face[0]])                               # (along the letters, left to right seen from it)
if np.dot(side, [1, 0]) < 0: side = -side
# (2026-11-24, tracé #17 de l'utilisateur : « wecasablanca doit être orienté comme marqué et plus grand ») : les lettres
# suivent le trait (-3225.5, 975.0) -> (-3218.9, 993.8), côté est de la pelouse, face vers l'extérieur, x1,6
K_LETTRES = 1.6
TRAIT = np.array([[-3225.5, 975.0], [-3218.9, 993.8]])
s_side = (TRAIT[1] - TRAIT[0]) / np.linalg.norm(TRAIT[1] - TRAIT[0])
s_face = np.array([s_side[1], -s_side[0]])
if np.dot(s_face, TRAIT.mean(0) - CENTER) < 0: s_face = -s_face


def V(p, z):
    return Vector((float(p[0]), float(-p[1]), float(z)))


def mat(name, color, rough=0.5, metal=0.0, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


RED, GREEN = mat('wecasa_rouge', srgb('#c9231d'), 0.4), mat('wecasa_vert', srgb('#1f8a3c'), 0.4)


# --- « we CASA blanca »: extruded letters standing on the lawn -------------------------------------
def text(body, size, mat_, x_off):
    cu = bpy.data.curves.new('t_' + body, 'FONT'); cu.body = body
    cu.size = size; cu.extrude = 0.15; cu.offset = 0.012; cu.bevel_depth = 0.008
    o = bpy.data.objects.new('t_' + body, cu); scene.collection.objects.link(o)
    o.data.materials.append(mat_)
    bpy.context.view_layer.update()
    w = max((Vector(c)).x for c in o.bound_box) - min((Vector(c)).x for c in o.bound_box)
    o.location.x = x_off
    return o, w


parts = []
x = 0.0
for body, size, m in (('we', 1.15, RED), ('CASA', 1.25, RED), ('blanca', 1.3, GREEN)):
    o, w = text(body, size * K_LETTRES, m, x)
    parts.append((o, x, w))
    x += w + (0.35 if body != 'we' else 0.12) * K_LETTRES
total = x - 0.35 * K_LETTRES
# the arc over « CASA »: a half ring, red
o_casa, x_casa, w_casa = parts[1]
bm = bmesh.new()
ra, thick = w_casa / 2 + 0.15 * K_LETTRES, 0.13 * K_LETTRES
seg = 24
for i in range(seg):
    a0, a1 = math.pi * i / seg, math.pi * (i + 1) / seg
    pts = []
    for a in (a0, a1):
        for rr in (ra, ra + thick):
            pts.append((x_casa + w_casa / 2 + rr * math.cos(a), 0.9 * K_LETTRES + rr * math.sin(a) * 0.55))
    q = [pts[0], pts[2], pts[3], pts[1]]
    lo = [bm.verts.new((px, py, 0.0)) for px, py in q]
    hi = [bm.verts.new((px, py, 0.09)) for px, py in q]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for j in range(4): bm.faces.new((lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4], hi[j]))
me = bpy.data.meshes.new('wecasa_arc'); bm.to_mesh(me); bm.free(); me.materials.append(RED)
arc = bpy.data.objects.new('wecasa_arc', me); scene.collection.objects.link(arc)
# all of it stood up (text lies in x, y; extruded along z): x along `side`, up, its face toward the Megarama
sign_root = bpy.data.objects.new('wecasa', None); scene.collection.objects.link(sign_root)
for o in [p[0] for p in parts] + [arc]: o.parent = sign_root
# (lisible depuis l'extérieur : première pose vue à l'envers depuis la route -> tournée de 180°)
base = TRAIT.mean(0) - s_face * 1.0 + s_side * total / 2
xa = Vector((-s_side[0], s_side[1], 0)); up = Vector((0, 0, 1)); za = Vector((-s_face[0], s_face[1], 0))
M = Matrix((xa, up, za)).transposed().to_4x4()
M.translation = V(base, 0.05)
sign_root.matrix_world = M
# (a low plinth under the letters, grass-green concrete edge)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * (total + 0.6) + total / 2, v.co.y * 0.12 + 0.06 - 0.05, v.co.z * 0.5 - 0.05))
me = bpy.data.meshes.new('wecasa_socle'); bm.to_mesh(me); bm.free(); me.materials.append(mat('wecasa_socle', srgb('#d9d6cf'), 0.85))
plinth = bpy.data.objects.new('wecasa_socle', me); scene.collection.objects.link(plinth); plinth.parent = sign_root

# --- Flag and roundabout sign ------------------------------------------------------------------------


def image(name, w, h, fn):
    im = bpy.data.images.new(name, w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    px = fn(xx / w, yy / h).astype(np.float32)
    im.pixels.foreach_set(np.dstack([px, np.ones((h, w, 1), np.float32)]).ravel()); im.pack()
    return im


def flag_px(u, v):
    """Red, the green pentagram outline in the middle (u right, v up)."""
    lin = np.array(srgb('#c1272d')); g = np.array(srgb('#006233'))
    out_ = np.ones(u.shape + (3,)) * lin
    cx, cy, rr = 0.5, 0.5, 0.21
    star = [(cx + rr * math.sin(2 * math.pi * k * 2 / 5), cy + rr * math.cos(2 * math.pi * k * 2 / 5)) for k in range(5)]
    X, Y = u, v * (2 / 3) / (2 / 3)
    on = np.zeros(u.shape, bool)
    for (x1, y1), (x2, y2) in zip(star, star[1:] + star[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = np.clip(((X - x1) * dx + (Y - y1) * dy) / (dx * dx + dy * dy), 0, 1)
        on |= np.hypot(X - x1 - t * dx, (Y - y1 - t * dy) * 1.5) < 0.018
    out_[on] = g
    return out_


def sign_px(u, v):
    """Blue disc, a white border, three white arrows round the middle."""
    blue = np.array(srgb('#1e5fae')); white = np.ones(3)
    r = np.hypot(u - 0.5, v - 0.5); a = np.arctan2(v - 0.5, u - 0.5)
    o = np.ones(u.shape + (3,)) * blue
    o[r > 0.47] = white
    ring = (r > 0.2) & (r < 0.28) & ((a * 3 / (2 * math.pi)) % 1 < 0.72)
    o[ring] = white
    for k in range(3):
        ang = 2 * math.pi * k / 3 + 2 * math.pi * 0.72 / 3
        hx, hy = 0.5 + 0.24 * math.cos(ang), 0.5 + 0.24 * math.sin(ang)
        o[np.hypot(u - hx, v - hy) < 0.075] = white
    o[r > 0.5] = white
    return o


flag_im = image('drapeau', 240, 160, flag_px)
sign_im = image('panneau_giratoire', 128, 128, sign_px)
steel = mat('mat_mat', srgb('#e8e8e8'), 0.35, 0.6)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
flag_at = CENTER + face * 6.0 + side * 3.5
sign_at = CENTER + face * (R_LAWN - 1.5) + side * (total / K_LETTRES / 2 + 1.8)
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.06, radius2=0.04, depth=7.0, matrix=Matrix.Translation(V(flag_at, 3.5)))
bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.04, radius2=0.04, depth=2.4, matrix=Matrix.Translation(V(sign_at, 1.2)))
me = bpy.data.meshes.new('mats'); bm.to_mesh(me); bm.free(); me.materials.append(steel)
poles = bpy.data.objects.new('mats', me); scene.collection.objects.link(poles)


def plate(name, at, w, h, z, im, normal):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    t = np.array([-normal[1], normal[0]])
    c = [at - t * w / 2, at + t * w / 2]
    f = bm.faces.new([bm.verts.new(V(c[0], z)), bm.verts.new(V(c[1], z)), bm.verts.new(V(c[1], z + h)), bm.verts.new(V(c[0], z + h))])
    for l, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[uvl].uv = uv
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = mat(name, (1, 1, 1), 0.6, image=im); m.use_backface_culling = False
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


plate('drapeau', flag_at + side * 1.25, 2.4, 1.6, 5.2, flag_im, face)
plate('panneau_giratoire', sign_at + face * 0.05, 0.7, 0.7, 2.0, sign_im, face)

# (the letters as meshes: glTF has no text)
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in bpy.data.objects if o.type == 'FONT']:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    m = bpy.data.objects.new(o.name, me); scene.collection.objects.link(m)
    m.parent = o.parent; m.matrix_parent_inverse = o.matrix_parent_inverse.copy(); m.matrix_basis = o.matrix_basis.copy()
    bpy.data.objects.remove(o)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True)
print('ROND-POINT written', out, 'letters %.1f m' % total)

# --- The grove: tall Washingtonias in a loose cluster, low palms at their feet --------------------------
rng = np.random.default_rng(11)
props, placed = [], []
while len(placed) < 19:
    r = 8.5 * math.sqrt(rng.random()); a = rng.random() * 2 * math.pi
    p = CENTER - face * 1.5 + np.array([r * math.cos(a), r * math.sin(a)])
    if any(np.linalg.norm(p - q) < 2.2 for q in placed): continue
    placed.append(p)
    props.append(['palm_la_tall_free' if rng.random() < 0.55 else 'palm_la_free', round(float(p[0]), 2), 0.0, round(float(p[1]), 2), 0.0])
for k in range(5):
    a = 2 * math.pi * k / 5 + 0.4
    p = CENTER - face * 1.5 + np.array([5.5 * math.cos(a), 5.5 * math.sin(a)])
    props.append(['palm_small_free', round(float(p[0]), 2), 0.0, round(float(p[1]), 2), 0.0])
base = os.path.splitext(out)[0]
json.dump(props, open(base + '.props.json', 'w'))
circle = [[round(float(CENTER[0] + R_LAWN * math.cos(a)), 2), round(float(CENTER[1] + R_LAWN * math.sin(a)), 2)] for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
json.dump({'_doc': 'tools/build_rond_point_megarama.py: the roundabout by the Megarama, its own palms', 'replace': [circle], 'noTrees': True},
          open(base + '.json', 'w'), indent=1)
print('PALMS', len(props))
