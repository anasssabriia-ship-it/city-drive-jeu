"""The El Hank pretreatment station (the red area of tools/reality/sources/
elhank_station_map.png): seen from the street there is nothing but its
fence, so only that is built, after the picture of its gate (tools/reality/
sources/elhank_station_gate.png): black iron railings with spear tops on a
low white kerb, a thick hedge behind them, and on boulevard de la Corniche
(where its access road leaves it) the gate between two white piers capped
with green glazed tiles, the station's name board behind it.

    blender -b --python tools/build_elhank_station.py -- assets/elhank_station.glb

Writes <out>.glb (meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z),
Blender x = game x, Blender y = -game z) and <out>.json (the station's
grounds: roads closed to the traffic).
"""
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
# The fence line, game (x, z), going round: from the roundabout up the road
# to the padel club (its sidewalk's back), across south of the basketball
# courts to the sea, along the shore (a few m in), down to the corniche at
# the lawns, and back along the corniche's sidewalk
# (its north side 18 m further south than first drawn, as on the satellite view:
# the basketball courts and the Atlantique Club north of it, tools/plan_atlantique.py)
# (2026-11-24, tracé #3 : « le mur dépasse le trottoir, il faut le retracer ») : l'angle (-1561, -259) ramené sur le trait de
# l'utilisateur (-1534.9, -241.6) -> (-1564.2, -266.6) -> (-1583.4, -310.8) ; le côté du portail suit ce trait.
OUTLINE = [(-1564.2, -266.6), (-1586.6, -319.3), (-1617.0, -379.0), (-1628.3, -401.5),
           (-1588.8, -421.5), (-1546.0, -416.0), (-1540.5, -408.0), (-1538.5, -393.0), (-1536.5, -378.0),
           (-1527.0, -363.0), (-1504.0, -347.0), (-1484.5, -333.0), (-1463.5, -318.0),
           (-1474.0, -207.0), (-1494.0, -219.0), (-1532.0, -239.0), (-1548.1, -252.8)]
GATE_EDGE, GATE_AT, GATE_W = 15, None, 6.6          # on the corniche, where the access road comes out
GATE_C = (-1541.5, -247.1)                            # (2026-11-24 : sur le côté retracé)
ORIGIN_X, ORIGIN_Z = -1540.0, -320.0
KERB_H, RAIL_H, POST = 0.4, 2.1, 2.5                 # kerb, railings over it, posts every
HEDGE_IN, HEDGE_H = 1.2, 2.6

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(9)


def noise(n, m, cells):
    g = RNG.random((cells, cells))
    def axis(k):
        x = np.arange(k) * cells / k
        i = x.astype(int)
        f = x - i
        return i, (i + 1) % cells, f * f * (3 - 2 * f)
    iy, jy, fy = axis(n); ix, jx, fx = axis(m)
    a = g[iy][:, ix] * (1 - fx)[None, :] + g[iy][:, jx] * fx[None, :]
    b = g[jy][:, ix] * (1 - fx)[None, :] + g[jy][:, jx] * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


def image(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def bars_tex(w=256, h=512, spear=True, tall=1.0):
    """Railings, one tile 1.0 m wide x RAIL_H: square black bars every 0.125 m,
    their spear tips over the top rail, a rail near the foot (alpha: the bars)."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    bar = (xx * 8) % 1 < 0.16
    top = 0.93
    a = (bar & (yy < top)).astype(np.float32)
    if spear:
        t = (yy - top) / (1 - top)                                   # 0..1 up the tip
        ux = ((xx * 8) % 1) / 0.16 - 0.5                             # -0.5..0.5 across a bar (and beyond)
        a[(yy >= top) & (np.abs(((xx * 8 + 0.08) % 1) - 0.08) < 0.12 * (1 - t))] = 1
    a[(np.abs(yy - 0.86) < 0.012)] = 1                               # upper rail
    a[(np.abs(yy - 0.06) < 0.012)] = 1                               # lower rail
    rgb = np.zeros((h, w, 3)) + 0.035 + 0.02 * noise(h, w, 16)[..., None]
    return image('st_bars', rgb, a)


def render_tex(color, n=256, dirt=0.06):
    g = 0.5 * noise(n, n, 8) + 0.3 * noise(n, n, 32) + 0.2 * RNG.random((n, n))
    run = np.clip(noise(1, n, 24)[0][None, :] - 0.62, 0, 1) * 3 * noise(n, n, 3)
    v = 1.0 + 0.04 * (g - 0.5) - dirt * run
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def hedge_tex(n=256):
    g = noise(n, n, 40) * 0.5 + noise(n, n, 12) * 0.35 + RNG.random((n, n)) * 0.15
    rgb = np.stack([0.08 + 0.12 * g, 0.20 + 0.20 * g, 0.06 + 0.08 * g], -1)
    return rgb


def tiles_tex(n=256):
    """Green glazed roof tiles (the piers' caps): rows of half-round tiles."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    row = (yy * 6) % 1
    col = ((xx * 6 + (np.floor(yy * 6) % 2) * 0.5) % 1)
    shade = 0.65 + 0.35 * np.sin(col * math.pi) * (0.6 + 0.4 * row)
    rgb = np.stack([0.08 * shade, 0.42 * shade, 0.30 * shade], -1) + 0.05 * (RNG.random((n, n, 1)) - 0.5)
    return rgb


def board_tex():
    """The name board: white, a blue logo, the station's name."""
    w, h = 512, 256
    rgb = np.ones((h, w, 3)) * 0.95
    yy, xx = np.mgrid[0:h, 0:w]
    for k in range(5):                                              # the logo: a fan of blue and green leaves
        a = math.radians(200 + k * 35)
        cx, cy = 420, 120
        d = np.abs((xx - cx) * math.sin(a) - (yy - cy) * math.cos(a))
        along = (xx - cx) * math.cos(a) + (yy - cy) * math.sin(a)
        leaf = (d < 7) & (along > 8) & (along < 55)
        rgb[leaf] = (0.05, 0.35, 0.65) if k % 2 else (0.25, 0.6, 0.3)
    rgb[190:200, 40:470] = (0.05, 0.3, 0.6)
    return rgb


def mat(name, color, rough, metal=0.0, tex=None, cutout=False, cull=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = cull and not cutout
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = tex
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if cutout:
            r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            nt.links.new(t.outputs['Alpha'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Alpha'])
    return m


MATS = {
    'bars': mat('st_bars', (1, 1, 1), 0.5, 0.6, tex=bars_tex(), cutout=True),
    'iron': mat('st_iron', (0.03, 0.03, 0.035), 0.45, 0.7),
    'kerb': mat('st_kerb', (1, 1, 1), 0.85, tex=image('st_kerb', render_tex((0.92, 0.92, 0.90)))),
    'pier': mat('st_pier', (1, 1, 1), 0.85, tex=image('st_pier', render_tex((0.95, 0.95, 0.93), dirt=0.03))),
    'tiles': mat('st_tiles', (1, 1, 1), 0.3, tex=image('st_tiles', tiles_tex())),
    'hedge': mat('st_hedge', (1, 1, 1), 0.9, tex=image('st_hedge', hedge_tex())),
    'board': mat('st_board', (1, 1, 1), 0.6, tex=image('st_board', board_tex())),
    'grey': mat('st_grey', (0.75, 0.75, 0.74), 0.6, 0.3),
    # (2026-11-21, l'utilisateur : la clôture à côté des terrains de basket -> le mur aux motifs de verdure, seule la porte
    # reste) enduit à la chaux, chaperon et panneau végétal du mur de cafe_vagues / go_slow
    'enduit': mat('st_enduit', (1, 1, 1), 0.9, tex=bpy.data.images.load(os.path.abspath('assets/cemetery_parts/wall.png'))),
    'chaperon': mat('st_chaperon', (1, 1, 1), 0.85, tex=bpy.data.images.load(os.path.abspath('assets/cemetery_parts/coping.png'))),
    # (2026-11-23, l'utilisateur : « la porte doit cacher ce qui est derrière ») vantaux pleins en bronze sombre (portail du Cabestan)
    'portail': mat('st_portail', (1, 1, 1), 0.45, 0.6, tex=bpy.data.images.load(os.path.abspath('assets/cabestan/gate_dark.jpg'))),
    'vegetal': mat('st_vegetal', (1, 1, 1), 0.95, tex=bpy.data.images.load(os.path.abspath('assets/cascade_amenagement/mur_vegetal.jpg')), cull=False),
}
TEX = {'kerb': (3, 3), 'pier': (2, 2), 'hedge': (3, 3), 'tiles': (1.2, 1.2), 'enduit': (9, 3.1), 'chaperon': (2, 0.2), 'portail': (1.6, 1.6)}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def box(key, o, a, b, c):
    bm = meshes[key]
    vs = [bm.verts.new(o + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def quad(key, p, uv):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(q) for q in p])
    lay = bm.loops.layers.uv.verify()
    for l, q in zip(f.loops, uv): l[lay].uv = q


def pyramid(key, base, s, h):
    bm = meshes[key]
    p = [base + Vector((dx, dy, 0)) for dx, dy in ((-s, -s), (s, -s), (s, s), (-s, s))]
    v = [bm.verts.new(q) for q in p] + [bm.verts.new(base + UP * h)]
    for i in range(4): bm.faces.new((v[i], v[(i + 1) % 4], v[4]))
    bm.faces.new(v[3::-1])


pts = [G(x, z) for x, z in OUTLINE]
centre = sum(pts, Vector()) / len(pts)
gc = G(*GATE_C)


MUR_H, MUR_E = 2.8, 0.45                                            # (2026-11-21) mur végétal à la place de la clôture
VEG_H = MUR_H - 0.25; VEG_L = VEG_H * 2216 / 416                    # (proportions de mur_vegetal.jpg)


def railing(a, b):
    """(2026-11-21) Mur enduit, chaperon, panneau végétal côté extérieur, de a à b (à la place de muret + barreaux + haie)."""
    t = b - a; L = t.length
    if L < 0.05: return
    t.normalize()
    n = Vector((t.y, -t.x, 0))
    if n.dot(centre - a) < 0: n = -n                                # vers l'intérieur
    box('enduit', a - n * (MUR_E / 2) - UP * 0.3, t * L, n * MUR_E, UP * (MUR_H + 0.3))
    box('chaperon', a - n * (MUR_E / 2 + 0.08) - t * 0.04 + UP * MUR_H, t * (L + 0.08), n * (MUR_E + 0.16), UP * 0.18)
    s0 = (a - pts[0]).length                                         # (continuité approximative du motif)
    o = a - n * (MUR_E / 2 + 0.03)
    quad('vegetal', [o, o + t * L, o + t * L + UP * VEG_H, o + UP * VEG_H],
         [(s0 / VEG_L, 0), ((s0 + L) / VEG_L, 0), ((s0 + L) / VEG_L, 1), (s0 / VEG_L, 1)])


for i, a in enumerate(pts):
    b = pts[(i + 1) % len(pts)]
    if i == GATE_EDGE:                                               # the gap for the gate
        t = (b - a).normalized()
        s = (gc - a).dot(t)
        railing(a, a + t * (s - GATE_W / 2 - 0.6))
        railing(a + t * (s + GATE_W / 2 + 0.6), b)
    else:
        railing(a, b)

# --- The gate: two white piers capped with green tiles, two iron leaves ----------------------------
a, b = pts[GATE_EDGE], pts[(GATE_EDGE + 1) % len(pts)]
t = (b - a).normalized(); n = Vector((t.y, -t.x, 0))
if n.dot(centre - a) < 0: n = -n
for side in (-1, 1):
    p = gc + t * side * (GATE_W / 2 + 0.6)
    box('pier', p - t * 0.6 - n * 0.6, t * 1.2, n * 1.2, UP * 2.9)
    box('pier', p - t * 0.7 - n * 0.7 + UP * 2.9, t * 1.4, n * 1.4, UP * 0.15)
    pyramid('tiles', p + UP * 3.05, 0.85, 0.6)
    pyramid('tiles', p + UP * 3.65, 0.12, 0.25)                      # the finial
# (2026-11-24, tracé #3 : « la porte doit être reconstruite, revenir à la même porte qui était sur Godot ») : les deux
# vantaux à barreaux de la version Godot (tools/promenade_hassan2/build_elhank_station.py.avant_20261121)
for side in (-1, 1):
    p0 = gc + t * side * 0.02
    p1 = gc + t * side * (GATE_W / 2)
    a0, a1 = (p0, p1) if side > 0 else (p1, p0)
    quad('bars', [a0 + UP * 0.05, a1 + UP * 0.05, a1 + UP * 2.75, a0 + UP * 2.75],
         [(0, 0), (GATE_W / 2, 0), (GATE_W / 2, 1), (0, 1)])
    box('iron', p0 - t * 0.04 - n * 0.04, t * 0.08, n * 0.08, UP * 2.6)
    box('iron', a0 + UP * 1.3 - n * 0.03, a1 - a0, n * 0.06, UP * 0.08)
# the name board behind, on two posts
bp = gc + n * 9.0 + t * 3.0
for s in (-1.6, 1.6):
    box('grey', bp + t * s - Vector((0.06, 0.06, 0)), Vector((0.12, 0, 0)), Vector((0, 0.12, 0)), UP * 5.6)
quad('board', [bp - t * 2.1 - n * 0.08 + UP * 4.0, bp + t * 2.1 - n * 0.08 + UP * 4.0, bp + t * 2.1 - n * 0.08 + UP * 6.0, bp - t * 2.1 - n * 0.08 + UP * 6.0],
     [(0, 0), (1, 0), (1, 1), (0, 1)])
box('grey', bp - t * 2.2 + UP * 3.95, t * 4.4, n * 0.06, UP * 2.1)


# --- Export ---------------------------------------------------------------------------------------
def planar_uvs(bm, su, sv):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
        nn = f.normal
        if abs(nn.z) > 0.7:
            for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            tt = Vector((-nn.y, nn.x, 0)).normalized()
            for l in f.loops: l[uv].uv = (l.vert.co.dot(tt) / su, l.vert.co.z / sv)


coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('st_' + key)
    if key not in ('bars', 'board'): bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX: planar_uvs(bm, *TEX[key])
    bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('st_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
base = os.path.splitext(out)[0]
json.dump({'_doc': 'tools/build_elhank_station.py: the station grounds (closed to the traffic)',
           'replace': [[list(p) for p in OUTLINE]], 'closedRoads': [[list(p) for p in OUTLINE]]}, open(base + '.json', 'w'), indent=1)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces)
