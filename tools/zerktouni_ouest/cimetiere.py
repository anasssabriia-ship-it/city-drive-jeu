"""(2026-12-04, tools/zerktouni_ouest) COPIE GÉNÉRALISÉE de tools/build_cemetery.py pour le cimetière #4 de l'utilisateur
(« exactement comme le cimetière qu'on a fait ») : contour quelconque (non convexe, déjà en retrait du trottoir) lu dans
CASA_CIM_JSON {"contour": [[x, z], ...] (m du jeu), "porte": [indice du côté, position 0..1]} ; mêmes mur, chaperon,
portail, tombes, mausolées, arbustes. Origine = centre du contour (écrite dans <out>.json).
    blender -b --python tools/zerktouni_ouest/cimetiere.py -- <out.glb> assets/cemetery_parts
Ancien en-tête :
Builds the El Hank cemetery, the block between boulevard de la Corniche,
avenue Mehdi Ben Barka and the two streets at its sides (the area marked
on tools/reality/sources/cemetery_map.png), after a picture of its wall
(tools/reality/sources/cemetery_wall.jpeg): a tall white rendered wall,
weathered and chipped, all round it, a coping on top, a green iron gate on
avenue Mehdi Ben Barka. Inside, what shows over the wall: white and grey
tombs, small mausoleums with pitched roofs and crosses, shrubs and
bougainvillea; the palms and trees are props (extraProps).

The wall's texture is a piece of the picture straightened (PIL, first):

    python3 tools/build_cemetery.py --prep assets/cemetery_parts
    blender -b --python tools/build_cemetery.py -- assets/cemetery.glb assets/cemetery_parts

Writes <out>.glb (meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z),
Blender x = game x, Blender y = -game z) and <out>.props.json (its trees).
"""
import sys, os, math, json
import numpy as np

PICTURE = os.path.abspath('tools/reality/sources/cemetery_wall.jpeg')

if sys.argv[1:2] == ['--prep']:
    from PIL import Image
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    pic = Image.open(PICTURE).convert('RGB')
    # a straight stretch of the wall seen from above the street (no one in
    # front of it): its corners on the picture, straightened to 10 m x 4.6 m
    quad = [(1008, 962), (1008, 1245), (1645, 1461), (1645, 1126)]   # top-left, bottom-left, bottom-right, top-right
    rect = pic.transform((1024, 410), Image.QUAD, sum(quad, ()), Image.BICUBIC)
    face = np.asarray(rect.crop((0, 62, 1024, 410)), np.float32)
    # tiles along the wall: the ends cross-faded with the other end
    n = 96
    a = np.linspace(0, 1, n)[None, :, None]
    face[:, :n] = face[:, :n] * a + face[:, -n:] * (1 - a)
    face = face[:, :-n]
    Image.fromarray(face.clip(0, 255).astype(np.uint8)).save(f'{out}/wall.png')
    rect.crop((0, 30, 1024, 62)).save(f'{out}/coping.png')
    print('prepared', out)
    sys.exit()

import bpy, bmesh
from mathutils import Vector

out, PARTS = sys.argv[sys.argv.index('--') + 1:][:2]

# The block (inside the sidewalks), game (x, z), read off the city tiles:
# north (corniche / west street), east (corniche / east street), south, west
_CIM = json.load(open(os.environ['CASA_CIM_JSON']))
BLOCK = [tuple(p) for p in _CIM['contour']]
INSET = 0.0                     # (contour déjà en retrait)
WALL_H, WALL_T = 4.4, 0.45
ORIGIN_X, ORIGIN_Z = sum(p[0] for p in BLOCK) / len(BLOCK), sum(p[1] for p in BLOCK) / len(BLOCK)

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(41)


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


def image(name, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def load(name):
    img = bpy.data.images.load(os.path.abspath(f'{PARTS}/{name}.png'))
    img.pack()
    return img


def stone_tex(color, n=256, dirt=0.25):
    g = 0.5 * noise(n, n, 8) + 0.3 * noise(n, n, 32) + 0.2 * RNG.random((n, n))
    v = 0.92 + 0.1 * g - dirt * np.clip(noise(n, n, 6) - 0.55, 0, 1) * 2
    run = np.clip(noise(1, n, 30)[0][None, :] - 0.6, 0, 1) * 2 * noise(n, n, 3)
    v = v - 0.2 * run
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def ground_tex(n=512):
    """Dry earth, gravel and patches of grass, as between the graves."""
    g = noise(n, n, 6)
    grass = np.clip((g - 0.45) * 3, 0, 1)[..., None]
    earth = np.array([0.52, 0.45, 0.36]) * (0.85 + 0.3 * noise(n, n, 48))[..., None]
    green = np.array([0.30, 0.38, 0.18]) * (0.8 + 0.4 * noise(n, n, 40))[..., None]
    return earth * (1 - grass) + green * grass


def mat(name, color, rough, metal=0.0, tex=None, cull=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS = {
    'wall': mat('cm_wall', (1, 1, 1), 0.9, tex=load('wall')),
    'coping': mat('cm_coping', (1, 1, 1), 0.9, tex=load('coping')),
    'ground': mat('cm_ground', (1, 1, 1), 0.95, tex=image('cm_ground', ground_tex())),
    'tomb': mat('cm_tomb', (1, 1, 1), 0.8, tex=image('cm_tomb', stone_tex((0.88, 0.87, 0.84)))),
    'tomb_grey': mat('cm_tomb_grey', (1, 1, 1), 0.85, tex=image('cm_tomb_grey', stone_tex((0.66, 0.65, 0.62), dirt=0.35))),
    'dark': mat('cm_dark', (0.07, 0.07, 0.07), 0.8),
    'iron': mat('cm_iron', (0.10, 0.20, 0.14), 0.5, 0.6),
    'shrub': mat('cm_shrub', (0.17, 0.29, 0.12), 0.9),
    'shrub2': mat('cm_shrub2', (0.24, 0.36, 0.16), 0.9),
    'bougainvillea': mat('cm_bougainvillea', (0.48, 0.16, 0.36), 0.9),
}
TEX = {'wall': (9.0, 4.4), 'coping': (9.0, 0.4), 'ground': (8.0, 8.0), 'tomb': (2.0, 2.0), 'tomb_grey': (2.0, 2.0)}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def box(key, origin, a, b, c):
    bm = meshes[key]
    vs = [bm.verts.new(origin + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def prism(key, origin, a, b, h, ridge):
    """A pitched roof over the rectangle origin + a, b: its ridge along a, ridge m high."""
    bm = meshes[key]
    p = [origin, origin + a, origin + a + b, origin + b]
    r0, r1 = origin + b / 2 + UP * ridge, origin + a + b / 2 + UP * ridge
    v = [bm.verts.new(q + UP * h) for q in p] + [bm.verts.new(r0 + UP * h), bm.verts.new(r1 + UP * h)]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)):
        bm.faces.new([v[i] for i in f])


# --- The wall all round -----------------------------------------------------------------
corners = [G(x, z) for x, z in BLOCK]
NB = len(corners)
c = sum(corners, Vector()) / NB
inner = corners
SENS = 1.0 if sum(inner[i - 1].x * inner[i].y - inner[i].x * inner[i - 1].y for i in range(NB)) > 0 else -1.0   # CCW : +1
def normale_int(a, b):
    t_ = (b - a).normalized(); return Vector((-t_.y, t_.x, 0)) * SENS      # (vers l'intérieur, polygone non convexe)
GATE = (int(_CIM['porte'][0]), float(_CIM['porte'][1]), 4.2)
for i in range(NB):
    a, b = inner[i], inner[(i + 1) % NB]
    t = (b - a); L = t.length; t.normalize()
    n = normale_int(a, b)
    spans = [(0.0, L)]
    if i == GATE[0]:
        g0 = L * GATE[1] - GATE[2] / 2
        spans = [(0.0, g0), (g0 + GATE[2], L)]
    for s0, s1 in spans:
        o = a + t * s0
        # the wall, the face toward the street mapped along it
        box('wall', o, t * (s1 - s0), n * WALL_T, UP * WALL_H)
        box('coping', o - n * 0.08 + UP * WALL_H, t * (s1 - s0), n * (WALL_T + 0.16), UP * 0.18)
    if i == GATE[0]:
        g0 = L * GATE[1] - GATE[2] / 2
        for s in (g0 - 0.7, g0 + GATE[2]):                          # gate piers
            box('wall', a + t * s - n * 0.15, t * 0.7, n * (WALL_T + 0.3), UP * (WALL_H + 0.6))
            box('coping', a + t * (s - 0.1) - n * 0.25 + UP * (WALL_H + 0.6), t * 0.9, n * (WALL_T + 0.5), UP * 0.25)
        for k in range(2):                                          # the two iron leaves, bars
            s = g0 + k * GATE[2] / 2
            box('iron', a + t * s + n * 0.1, t * GATE[2] / 2, n * 0.06, UP * 0.12)
            box('iron', a + t * s + n * 0.1 + UP * 3.3, t * GATE[2] / 2, n * 0.06, UP * 0.12)
            for q in np.arange(0.1, GATE[2] / 2, 0.16):
                box('iron', a + t * (s + q) + n * 0.1, t * 0.03, n * 0.06, UP * 3.5)
        box('dark', a + t * g0 + n * 0.6, t * GATE[2], n * 0.05, UP * 0.01)

# --- Inside -----------------------------------------------------------------------------
bm = meshes['ground']
f = bm.faces.new([bm.verts.new(p + UP * 0.04) for p in inner])
f.normal_update()
if f.normal.z < 0: f.normal_flip()


def inside(p, margin):
    dedans = False
    for i in range(NB):                                            # (point dans le polygone, puis distance aux côtés)
        a, b = inner[i - 1], inner[i]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: dedans = not dedans
    if not dedans: return False
    for i in range(NB):
        a, b = inner[i], inner[(i + 1) % NB]; ab = b - a; u = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        if (p - (a + ab * u)).length < margin: return False
    return True


xs = [p.x for p in inner]; ys = [p.y for p in inner]
axis = (inner[1] - inner[0]).normalized()                         # graves in rows along the corniche side
side = Vector((-axis.y, axis.x, 0))
PROPS = []
ico = bmesh.new()
bmesh.ops.create_icosphere(ico, subdivisions=1, radius=1.0)
ICO = [(v.co.copy()) for v in ico.verts]
ICO_F = [[v.index for v in f_.verts] for f_ in ico.faces]
ico.free()


def blob(key, p, r, h):
    bm = meshes[key]
    k = RNG.uniform(0.75, 1.25, 3)
    vs = [bm.verts.new(p + Vector((q.x * r * k[0], q.y * r * k[1], (q.z + 0.6) * h * k[2]))) for q in ICO]
    for fi in ICO_F: bm.faces.new([vs[i] for i in fi])


for x in np.arange(min(xs), max(xs), 3.0):
    for y in np.arange(min(ys), max(ys), 3.0):
        p = Vector((x, y, 0)) + Vector((RNG.uniform(-0.8, 0.8), RNG.uniform(-0.8, 0.8), 0))
        if not inside(p, 2.5): continue
        r = RNG.random()
        if r < 0.33:                                                # a grave: slab and headstone
            key = 'tomb' if RNG.random() < 0.65 else 'tomb_grey'
            box(key, p, axis * 2.0, side * 0.9, UP * RNG.uniform(0.3, 0.7))
            box(key, p + axis * 1.9, axis * 0.15, side * 0.9, UP * RNG.uniform(1.0, 1.5))
        elif r < 0.39:                                              # a small mausoleum, its roof, a cross
            key = 'tomb' if RNG.random() < 0.5 else 'tomb_grey'
            w, d, h = RNG.uniform(1.8, 2.6), RNG.uniform(2.0, 3.0), RNG.uniform(2.6, 3.6)
            box(key, p, axis * w, side * d, UP * h)
            prism(key, p - axis * 0.1 - side * 0.1, axis * (w + 0.2), side * (d + 0.2), h, RNG.uniform(0.6, 1.0))
            box('dark', p + axis * (w * 0.3) - side * 0.01, axis * (w * 0.4), side * 0.02, UP * 1.9)
            top = p + axis * (w / 2) + side * (d / 2) + UP * (h + 0.8)
            box(key, top - axis * 0.05 - side * 0.05, axis * 0.1, side * 0.1, UP * 0.8)
            box(key, top - axis * 0.25 - side * 0.05 + UP * 0.5, axis * 0.5, side * 0.1, UP * 0.1)
        elif r < 0.58:                                              # shrubs, some bougainvillea
            key = 'bougainvillea' if RNG.random() < 0.05 else ('shrub' if RNG.random() < 0.6 else 'shrub2')
            blob(key, p, RNG.uniform(0.9, 1.8), RNG.uniform(0.9, 2.2))
        elif r < 0.68:                                              # trees: mostly palms, as on the picture
            q = RNG.random()
            if RNG.random() > 0.3: continue                         # (a third of them: not a palm grove)
            kind = 'palm_tall_free' if q < 0.30 else 'palm_free' if q < 0.62 else 'palm_small_free' if q < 0.85 else 'ficus_free'
            PROPS.append((kind, p))

# --- Export ------------------------------------------------------------------------------
def planar_uvs(bm, su, sv):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / su, l.vert.co.z / sv)


coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('cm_' + key)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX: planar_uvs(bm, *TEX[key])
    if key in ('shrub', 'shrub2', 'bougainvillea'):
        for f in bm.faces: f.smooth = True                       # rounded bushes, not facets
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('cm_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')
base = os.path.splitext(out)[0]
json.dump([[k, round(p.x + ORIGIN_X, 2), 0.0, round(-p.y + ORIGIN_Z, 2), round(float(RNG.uniform(-3.14, 3.14)), 2)] for k, p in PROPS],
          open(base + '.props.json', 'w'))
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
json.dump({'origine': [ORIGIN_X, ORIGIN_Z]}, open(out[:-4] + '.json', 'w'))
print('written', out, 'faces', faces, 'trees', len(PROPS), 'origin', ORIGIN_X, ORIGIN_Z)
