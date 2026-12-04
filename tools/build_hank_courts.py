"""The sports grounds in front of the Collège Ibno Hazm (El Hank, along the
corniche, either side of rue de Granville), after the user's satellite view
(tools/reality/sources/ibno_hazm/sports_map.png, fitted to the game:
game x = -1785 + (px - 565) * 0.458, z = -280 + (py - 105) * 0.458): the
padel courts (blue turf, glass back walls, mesh sides), the basketball
courts (blue hard court, white lines, hoops on posts), the
volleyball court (sand-coloured court, net), each fenced; the
football pitches are tools/build_pitches.py's (tools/hank_pitches.json).
All in game coordinates (a landmark anchored at the origin).

    blender -b --python tools/build_hank_courts.py -- assets/hank_courts.glb

Writes <out>.glb and <out>.json (the map's buildings there removed).
"""
import sys, os, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
RNG = np.random.default_rng(41)
UP = Vector((0, 0, 1))
Y0 = 0.19                         # courts' surface above the ground (over the lawn, 0.13)

# (kind, game center x, z, angle of the long side from +x toward +z (deg), length, width)
COURTS = [
    ('padel', -2009.0, -272.0, 0.0, 20.0, 10.0), ('padel', -1983.0, -272.0, 0.0, 20.0, 10.0),
    ('basket', -2012.0, -241.0, 90.0, 28.0, 15.0), ('basket', -1991.0, -241.0, 90.0, 28.0, 15.0),
    ('volley', -1660.0, -200.0, 0.0, 18.0, 9.0),
    ('basket', -1662.0, -171.0, 90.0, 28.0, 15.0),
]
# the Atlantique Club's padel courts (tools/plan_atlantique.py)
ATL = json.load(open('tools/atlantique.json'))
COURTS += [tuple(c) for c in ATL['courts']]
MARGIN = {'padel': 0.0, 'basket': 2.0, 'volley': 3.0}     # run-off around the lines, inside the fence
FENCE_H = {'padel': 4.0, 'basket': 4.0, 'volley': 3.0}

bpy.ops.wm.read_factory_settings(use_empty=True)


def image(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            r = m.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0]); m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


def grain(h, w, k=0.06):
    return 1 + k * (RNG.random((h, w)) - 0.5)


PPM = 24                                   # texture pixels per meter


def court_tex(kind, L, W, m):
    """The court's surface, (L + 2m) x (W + 2m) m, its lines drawn to scale (row 0 at the bottom)."""
    TL, TW = L + 2 * m, W + 2 * m
    w, h = int(TL * PPM), int(TW * PPM)
    yy, xx = np.mgrid[0:h, 0:w] / PPM - np.array([m, m])[:, None, None]     # meters from the lines' corner
    X, Y = xx, yy
    if kind == 'padel':
        rgb = np.ones((h, w, 3)) * np.array([0.16, 0.34, 0.62]) * grain(h, w)[..., None]
        line = lambda d: np.abs(d) < 0.025
        lines = line(X - L / 2) | line(Y - W / 2) & (np.abs(X - L / 2) < 6.95) | line(np.abs(X - L / 2) - 6.95)
        lines |= (X < 0.05) | (X > L - 0.05) | (Y < 0.05) | (Y > W - 0.05)
    elif kind == 'basket':
        inside = (X >= 0) & (X <= L) & (Y >= 0) & (Y <= W)
        rgb = np.where(inside[..., None], np.array([0.16, 0.34, 0.62]), np.array([0.12, 0.26, 0.48])) * grain(h, w)[..., None]   # (all blue, as on the satellite view)
        d = lambda v: np.abs(v) < 0.05
        lines = (d(X) | d(X - L)) & (Y >= 0) & (Y <= W) | (d(Y) | d(Y - W)) & (X >= 0) & (X <= L) | d(X - L / 2) & (Y >= 0) & (Y <= W)
        r = np.hypot(X - L / 2, Y - W / 2); lines |= d(r - 1.8)
        for end in (0.0, L):
            ex = np.abs(X - end)
            key = (ex <= 5.8) & (np.abs(Y - W / 2) <= 2.45)
            lines |= key & ((d(ex - 5.8)) | d(np.abs(Y - W / 2) - 2.45))
            r3 = np.hypot(ex - 1.575, Y - W / 2)
            lines |= d(r3 - 6.75) & (ex > 1.575) | (np.abs(Y - W / 2) > 6.6) & (np.abs(Y - W / 2) < 6.7) & (ex < 1.575)
            lines |= d(np.hypot(ex - 5.8, Y - W / 2) - 1.8) & (ex > 5.8)
        # worn: the paint lighter where the players run
        wear = np.exp(-((X - L / 2) ** 2 / (L * L * 0.1) + (Y - W / 2) ** 2 / (W * W * 0.2)))
        rgb = rgb * (1 + 0.08 * wear)[..., None]
    else:   # volley
        rgb = np.ones((h, w, 3)) * np.array([0.16, 0.34, 0.62]) * grain(h, w)[..., None]
        inside = (X >= 0) & (X <= L) & (Y >= 0) & (Y <= W)
        rgb[~inside] = np.array([0.12, 0.26, 0.48])
        d = lambda v: np.abs(v) < 0.04
        lines = ((d(X) | d(X - L)) & (Y >= 0) & (Y <= W)) | ((d(Y) | d(Y - W)) & (X >= 0) & (X <= L))
        lines |= (d(X - L / 2) | d(X - L / 2 + 3) | d(X - L / 2 - 3)) & (Y >= 0) & (Y <= W)
    rgb[lines] = (0.93, 0.93, 0.92)
    return rgb


def mesh_tex(w=64, h=64):
    """Chain-link: a diamond mesh (cut-out), 1 m x 1 m."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None] * 16
    a = np.abs(((xx + yy) % 1) - 0.5) > 0.42
    b = np.abs(((xx - yy) % 1) - 0.5) > 0.42
    alpha = (a | b).astype(np.float32)
    return np.ones((h, w, 3)) * 0.45, alpha


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def quad(key, pts, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = bm_of(key)
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    lay = bm.loops.layers.uv.verify()
    for l, q in zip(f.loops, uv): l[lay].uv = q


def box(key, c, sx, sy, sz, rot):
    """A box centered on c (its foot), sx along rot, sy across, sz up."""
    R = Matrix.Rotation(rot, 4, 'Z')
    bm = bm_of(key)
    vs = [bm.verts.new(c + R @ Vector(((i - 0.5) * sx, (j - 0.5) * sy, k * sz))) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


MATS['post'] = mat('hank_post', (0.25, 0.27, 0.28), 0.5, 0.6)
MATS['white'] = mat('hank_white', (0.9, 0.9, 0.88), 0.6)
MATS['board'] = mat('hank_board', (0.92, 0.92, 0.92), 0.4)
MATS['ring'] = mat('hank_ring', (0.85, 0.30, 0.10), 0.4, 0.6)
MATS['glass'] = mat('hank_glass', (0.55, 0.65, 0.68), 0.1, 0.2)
MATS['net'] = mat('hank_net', (1, 1, 1), 0.6, tex=image('hank_net', *mesh_tex()), alpha=True, cull=False)
MATS['vnet'] = mat('hank_vnet', (1, 1, 1), 0.6, tex=image('hank_vnet', *mesh_tex()), alpha=True, cull=False)

for idx, (kind, gx, gz, ang, L, W) in enumerate(COURTS):
    m = MARGIN[kind]
    TL, TW = L + 2 * m, W + 2 * m
    rot = -math.radians(ang)                                     # game +z = Blender -y
    R = Matrix.Rotation(rot, 4, 'Z')
    c = Vector((gx, -gz, 0))
    ax, ay = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))
    corner = lambda u, v, h=Y0: c + ax * (u - TL / 2) + ay * (v - TW / 2) + UP * h
    key = f'surf_{idx}'
    MATS[key] = mat(f'hank_{kind}_{idx}', (1, 1, 1), 0.85, tex=image(f'hank_{kind}_{idx}', court_tex(kind, L, W, m)))
    quad(key, [corner(0, 0), corner(TL, 0), corner(TL, TW), corner(0, TW)])
    box('white', c, TL + 0.4, TW + 0.4, Y0 - 0.01, rot)          # its concrete slab
    # the fence: posts every 2.5 m, chain-link (padel: glass at the ends, mesh on the sides)
    H = FENCE_H[kind]
    for (u0, v0, u1, v1) in ((0, 0, TL, 0), (TL, 0, TL, TW), (TL, TW, 0, TW), (0, TW, 0, 0)):
        Ls = math.hypot(u1 - u0, v1 - v0)
        end = abs(u1 - u0) < 1e-6                                # the short sides
        glass = kind == 'padel' and end
        part = 'glass' if glass else 'net'
        hh = 3.0 if glass else H
        quad(part, [corner(u0, v0, 0), corner(u1, v1, 0), corner(u1, v1, hh), corner(u0, v0, hh)],
             ((0, 0), (Ls, 0), (Ls, hh), (0, hh)))
        if glass: quad('net', [corner(u0, v0, 3.0), corner(u1, v1, 3.0), corner(u1, v1, 4.0), corner(u0, v0, 4.0)], ((0, 0), (Ls, 0), (Ls, 1), (0, 1)))
        k = max(1, round(Ls / 2.5))
        for i in range(k + 1):
            t = i / k
            box('post', corner(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, 0), 0.06, 0.06, H, rot)
    if kind == 'basket':
        for end, sgn in ((m, 1), (m + L, -1)):
            pole = corner(end - sgn * 1.0, TW / 2, 0)
            box('post', pole, 0.15, 0.15, 3.3, rot)
            box('post', pole + ax * sgn * 0.6 + UP * 3.0, 1.2, 0.08, 0.08, rot)
            box('board', corner(end + sgn * 0.0, TW / 2, 2.9), 0.04, 1.8, 1.05, rot)
            box('ring', corner(end + sgn * 0.3, TW / 2, 3.05), 0.45, 0.45, 0.02, rot)
    elif kind == 'padel':
        a, b = corner(TL / 2, 0, 0), corner(TL / 2, TW, 0)
        quad('vnet', [a + UP * 0.0, b, b + UP * 0.92, a + UP * 0.88], ((0, 0), (TW, 0), (TW, 0.9), (0, 0.9)))
        box('post', a, 0.08, 0.08, 1.0, rot); box('post', b, 0.08, 0.08, 1.0, rot)
    else:
        a, b = corner(TL / 2, m - 1.0, 0), corner(TL / 2, TW - m + 1.0, 0)
        box('post', a, 0.1, 0.1, 2.6, rot); box('post', b, 0.1, 0.1, 2.6, rot)
        quad('vnet', [a + UP * 1.5, b + UP * 1.5, b + UP * 2.45, a + UP * 2.45], ((0, 0), (W + 2, 0), (W + 2, 0.95), (0, 0.95)))

# --- The Atlantique Club: its ground, its tall net fence all round, a hedge
# inside it along the road, a lawn and a hedge outside it along the promenade
# (the user's photo from the promenade, atlantique_promenade.png) -----------------------
hedge_img = bpy.data.images.load(os.path.abspath('assets/villas/tex/hedge.jpg')); hedge_img.pack()
MATS['hedge'] = mat('hank_hedge', (1, 1, 1), 0.9, tex=hedge_img)
MATS['club'] = mat('hank_club', (1, 1, 1), 0.9, tex=image('hank_club', np.ones((64, 64, 3)) * np.array([0.30, 0.31, 0.33]) * grain(64, 64, 0.12)[..., None]))
MATS['fence_net'] = mat('hank_fence_net', (1, 1, 1), 0.6, tex=image('hank_fence_net', *mesh_tex()), alpha=True, cull=False)


def flat(key, poly, y, tile):
    bm = bm_of(key)
    f = bm.faces.new([bm.verts.new((x, -z, y)) for x, z in poly])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops: l[lay].uv = (l.vert.co.x / tile, l.vert.co.y / tile)


flat('club', ATL['fence'], 0.12, 4.0)
grass_ = bpy.data.images.get('grass.jpg') or bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg'))
MATS.setdefault('lawn', mat('hank_lawn', (0.92, 0.95, 0.85), 0.95, tex=grass_))
flat('lawn', ATL['lawn_sea'], 0.12, 4.0)
FH = 7.0                                                         # the club's fence: tall nets on poles
pts = ATL['fence'] + [ATL['fence'][0]]
for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
    Ls = math.hypot(x1 - x0, z1 - z0)
    if Ls < 0.1: continue
    a_, b_ = Vector((x0, -z0, 0)), Vector((x1, -z1, 0))
    quad('fence_net', [a_, b_, b_ + UP * FH, a_ + UP * FH], ((0, 0), (Ls, 0), (Ls, FH), (0, FH)))
    rot = math.atan2(b_.y - a_.y, b_.x - a_.x)
    for i in range(max(1, round(Ls / 4.0)) + 1):
        t = i / max(1, round(Ls / 4.0))
        box('post', a_ + (b_ - a_) * t, 0.09, 0.09, FH, rot)


def hedge_line(line, h, d):
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        a_, b_ = Vector((x0, -z0, 0)), Vector((x1, -z1, 0))
        Ls = (b_ - a_).length
        if Ls < 0.1: continue
        rot = math.atan2(b_.y - a_.y, b_.x - a_.x)
        c = (a_ + b_) / 2
        box('hedge', c, Ls + 0.6, d, h * (0.9 + 0.2 * RNG.random()), rot)


hedge_line(ATL['hedge_road'], 1.8, 1.4)
hedge_line(ATL['hedge_sea'], 1.6, 1.6)
_hb = bm_of('hedge'); _hl = _hb.loops.layers.uv.verify()
for f in _hb.faces:
    f.normal_update(); nn = f.normal
    for l in f.loops:
        c = l.vert.co
        l[_hl].uv = ((c.x, c.y) if abs(nn.z) > 0.7 else ((c.x * -nn.y + c.y * nn.x), c.z))
        l[_hl].uv = (l[_hl].uv[0] / 1.6, l[_hl].uv[1] / 1.6)

# --- The grounds west of rue de Granville: grass all around the pitches (the
# satellite view: lawns and worn grass), the « Espace Toro » running track's
# loop south of the small pitches --------------------------------------------------------------
grass = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg')); grass.pack()
MATS['lawn'] = mat('hank_lawn', (0.92, 0.95, 0.85), 0.95, tex=grass)
MATS['track'] = mat('hank_track', (1, 1, 1), 0.95, tex=image('hank_track', np.ones((64, 64, 3)) * np.array([0.62, 0.52, 0.42]) * grain(64, 64, 0.15)[..., None]))
# the lawn: the rest of the block, up to the sidewalks and the soil (tools/plan_hank_soil.py);
# above the map's own ground (its paving showed through), under the courts and pitches
LAWN = json.load(open('tools/hank_soil.json'))['lawns'][0]
bm = bm_of('lawn')
f = bm.faces.new([bm.verts.new((x, -z, 0.13)) for x, z in LAWN])
f.normal_update()
if f.normal.z < 0: f.normal_flip()
lay = bm.loops.layers.uv.verify()
for l in f.loops: l[lay].uv = (l.vert.co.x / 4, l.vert.co.y / 4)
cx, cz, rx, rz, TW_ = -1944.0, -194.0, 58.0, 19.0, 4.0
N = 64
for i in range(N):
    a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
    pts = []
    for a_, r in ((a0, 0), (a1, 0), (a1, 1), (a0, 1)):
        k = (rx + (r - 0.5) * TW_) / rx, (rz + (r - 0.5) * TW_) / rz
        pts.append(Vector((cx + rx * k[0] * math.cos(a_), -(cz + rz * k[1] * math.sin(a_)), 0.16)))
    quad('track', pts, ((0, 0), (1, 0), (1, 1), (0, 1)))

# --- Waste ground: bare soil (« Soil Ground 01 » by joeshu, Sketchfab CC BY 4.0,
# ~/Téléchargements/soil_ground_01.glb: a top view of it baked to a 2048 px
# tile, assets/textures/soil/soil.jpg, 13.87 m), where the user's views show it:
# between the Tora pitch and the padel courts (tools/reality/sources/ibno_hazm/
# west_map.png) and the two « Fan Zones » plots north of the corniche
# (fanzone_map.png); the map's ground, roads and car parks there cut out
SOIL_TILE = 13.87
soil = bpy.data.images.load(os.path.abspath('assets/textures/soil/soil.jpg')); soil.pack()
MATS['soil'] = mat('hank_soil', (1, 1, 1), 0.95, tex=soil)
# the zones fitted to the streets, their corners rounded, the palms around them
# (tools/plan_hank_soil.py): bare soil (west), cracked old concrete (the fan
# zones: « Cracked Concrete Old 3D Scan » by grafi, Sketchfab CC BY 4.0, a top
# view of it baked to assets/textures/concrete/concrete.jpg), a car park
SOILPLAN = json.load(open('tools/hank_soil.json'))
concrete = bpy.data.images.load(os.path.abspath('assets/textures/concrete/concrete.jpg')); concrete.pack()
MATS['concrete'] = mat('hank_concrete', (1, 1, 1), 0.9, tex=concrete)
park = bpy.data.images.load(os.path.abspath('assets/textures/concrete/parking.jpg')); park.pack()
MATS['parking'] = mat('hank_parking', (1, 1, 1), 0.85, tex=park)
TILES = {'soil': SOIL_TILE, 'concrete': 5.0}
SOIL = [z['outline'] for z in SOILPLAN['zones']]


def ground(key, polys, tile, y=0.15):
    """Flat outlines at y, cut in tile cells, each one of the atlas's four tiles (2 x 2), turned."""
    bm = bm_of(key)
    for poly in polys:
        f = bm.faces.new([bm.verts.new((x, -z, y)) for x, z in poly])
        f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    for axis in ((1, 0, 0), (0, 1, 0)):
        k = 0 if axis[0] else 1
        vals = [v.co[k] for v in bm.verts]
        c = math.floor(min(vals) / tile) * tile
        while c < max(vals):
            c += tile
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(axis) * c, plane_no=Vector(axis))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        cc = f.calc_center_median()
        i, j = math.floor(cc.x / tile), math.floor(cc.y / tile)
        h = (i * 73856093) ^ (j * 19349663)
        t_, turn = h % 4, (h // 4) % 4
        for l in f.loops:
            u = min(max(l.vert.co.x / tile - i, 0.0), 1.0); v = min(max(l.vert.co.y / tile - j, 0.0), 1.0)
            for _ in range(turn): u, v = 1 - v, u
            l[lay].uv = ((u + t_ % 2) * 0.5, (v + t_ // 2) * 0.5)


for kind in ('soil', 'concrete'):
    polys = [z['outline'] for z in SOILPLAN['zones'] if z['kind'] == kind]
    if polys: ground(kind, polys, TILES[kind])
# the car park: asphalt, its rows of stalls along its longest side
for z in SOILPLAN['zones']:
    if z['kind'] != 'parking': continue
    pts = z['outline']
    a, b = max(((pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))), key=lambda e: math.dist(e[0], e[1]))
    ang = math.atan2(-(b[1] - a[1]), b[0] - a[0])                       # (Blender: y = -z)
    ux, uy = math.cos(ang), math.sin(ang)
    bm = bm_of('parking')
    f = bm.faces.new([bm.verts.new((x, -zz, 0.21)) for x, zz in pts])     # (over the map's parking kerbs, 0.2: they showed through)
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops:
        X, Y = l.vert.co.x, l.vert.co.y
        l[lay].uv = ((X * ux + Y * uy) / 2.5, (-X * uy + Y * ux) / 16.0)
PROPS = [['palm_la_free' if k % 3 else 'palm_la_tall_free', x, 0.0, z, 0.0] for k, (x, z) in enumerate(SOILPLAN['palms'])]

def convex_hull(pts):
    """Convex hull (the cut zones must be convex)."""
    pts = sorted(pts)
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


coll = bpy.context.scene.collection
for key, bm in meshes.items():
    me = bpy.data.meshes.new('hank_' + key); bm.to_mesh(me); bm.free()
    base = key if key in MATS else key.split('_')[0]
    me.materials.append(MATS[key] if key in MATS else MATS[base])
    coll.objects.link(bpy.data.objects.new('hank_' + key, me))
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
foot = []
for kind, gx, gz, ang, L, W in COURTS:
    m = MARGIN[kind] + 0.5
    a = math.radians(ang); ux, uz = math.cos(a), math.sin(a); vx, vz = -uz, ux
    h, w = (L + 2 * m) / 2, (W + 2 * m) / 2
    foot.append([[round(gx + ux * s * h + vx * t * w, 2), round(gz + uz * s * h + vz * t * w, 2)] for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
soil_zones = [[[x, z] for x, z in p] for p in SOIL]
# the map's street trees standing on the roads here (found in the game): gone (noTrees)
ROAD_TREES = [(-1772.4, -284.5), (-2257.7, -140.4), (-2048.3, -307.1), (-2062.8, -306.1), (-2081.7, -333.0)]
soil_zones += [[[x - 2, z - 2], [x + 2, z - 2], [x + 2, z + 2], [x - 2, z + 2]] for x, z in ROAD_TREES]
# (noTrees: the map's palms and trees on these grounds gone, see src/main.js)
json.dump({'_doc': 'tools/build_hank_courts.py: what the courts and the waste ground replace (their roads closed)',
           'replace': foot + soil_zones + [ATL['fence'], ATL['lawn_sea']], 'closedRoads': soil_zones, 'noTrees': True}, open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
json.dump(PROPS, open(os.path.splitext(out)[0] + '.props.json', 'w'))
print('written', out, sum(len(o.data.polygons) for o in coll.objects), 'faces')
