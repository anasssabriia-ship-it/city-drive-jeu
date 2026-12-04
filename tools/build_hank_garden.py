"""The seafront garden north of the annexe of the Préfecture Casa-Anfa (El
Hank), on its plan (tools/plan_hank_garden.py, tools/hank_garden.json) and
the user's pictures (tools/reality/sources/hank_garden/, textures by
tools/prep_hank_garden_tex.py):
  - the new seafront: the promenade's irregular stones out to the moved
    coast, its edge a concrete wall with rocks below it;
  - the garden: a lawn in a kerb, its walks, a low hedge along the road;
  - the stepped seats (marche.jpeg): six wide concrete steps down to the
    promenade, a grassed bank behind them up from the garden, their ends
    white walls with graffiti (marche_side.png) and a railing on top;
  - the public toilets (toilette_publique.jpeg): a white box under a thin
    roof slab reaching out over its front of perforated white panels, a
    concrete bench wall, a stone bench and a concrete barrier before it;
  - the car park: asphalt with two rows of stalls, kerbed but on the road;
  - the playground (air_de_jeux.jpeg): navy rubber floor with green
    patches, swings (grey A-frames with orange and green panels), slide
    towers (purple slides).
Palms, trees and lamps are props (<out>.props.json).

    blender -b --python tools/build_hank_garden.py -- assets/hank_garden.glb

Writes <out>.glb (game coordinates: a landmark anchored at the origin),
<out>.props.json and <out>.json (replace, noTrees).
"""
import sys, os, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
PLAN = json.load(open('tools/hank_garden.json'))
TEX = os.path.abspath('assets/hank_garden')
RNG = np.random.default_rng(17)
UP = Vector((0, 0, 1))
DN = np.array(PLAN['frame']['north'])          # along the road, north
EN = np.array(PLAN['frame']['east'])           # toward the sea
O = np.array(PLAN['frame']['origin'])

Y_PAVE = 0.15        # the promenade (the road's sidewalk: 0.2)
Y_LAWN = 0.30
Y_PARK = 0.17
Y_PLAY = 0.19

bpy.ops.wm.read_factory_settings(use_empty=True)


def G(x, z, y=0.0):
    """Game (x, z) and height to Blender."""
    return Vector((x, -z, y))


def UVP(u, v):
    """The plan's frame (u north along the road, v toward the sea) to game (x, z)."""
    p = O + u * DN + v * EN
    return float(p[0]), float(p[1])


def image(name, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32); px[:, :, :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


_tints = {}


def tinted(img, color):
    """A copy of an image in a color (the glTF export keeps no color node
    between a texture and the material)."""
    key = (img.name, tuple(round(c, 3) for c in color))
    if key not in _tints:
        w, h = img.size
        px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
        # (its average brought to the color, its detail kept: the concrete scan is dark)
        mean = px[:, :, :3].reshape(-1, 3).mean(0)
        px[:, :, :3] = np.clip(px[:, :, :3] / np.maximum(mean, 1e-3) * np.array(color, np.float32), 0, 1)
        t = bpy.data.images.new(img.name + '_%02x%02x%02x' % tuple(int(c * 255) for c in color), w, h)
        t.pixels.foreach_set(px.ravel())
        if w > 1024: t.scale(1024, 1024 * h // w)
        t.pack()
        _tints[key] = t
    return _tints[key]


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = tinted(tex, color) if tuple(color) != (1, 1, 1) else tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    """A face; uvs given (one a point), or world-planar ones (tile meters a
    texture repeat); want: the side it faces (turned over if needed)."""
    bm = bm_of(key)
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if want is not None and f.normal.dot(want) < 0:
        f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            else:
                h = Vector((n.x, n.y, 0)).normalized() if (n.x or n.y) else Vector((1, 0, 0))
                uv = (c.x * -h.y + c.y * h.x, c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]
    return f


def flat(key, poly, y, tile, up=True):
    """A flat outline [[x, z], ...] at height y (seen from above)."""
    bm = bm_of(key)
    vs = [bm.verts.new(G(x, z, y)) for x, z in poly]
    f = bm.faces.new(vs)
    f.normal_update()
    if (f.normal.z < 0) == up: f.normal_flip()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops: l[lay].uv = (l.vert.co.x / tile, l.vert.co.y / tile)
    return f


def box(key, c, sx, sy, sz, rot=0.0, tile=1.0):
    """A box on its foot c (Blender), sx along rot, sy across, sz up."""
    R = Matrix.Rotation(rot, 4, 'Z')
    vs = [c + R @ Vector(((i - 0.5) * sx, (j - 0.5) * sy, k * sz)) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        face(key, [vs[i] for i in f], tile=tile)


def beam(key, a, b, w, d=None, tile=1.0):
    """A square bar from a to b (Blender points), w x d thick."""
    d = d or w
    ax = (b - a); L = ax.length; ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    pts = [a + side * (i - 0.5) * w + up * (j - 0.5) * d for j in (0, 1) for i in (0, 1)]
    ends = [[p for p in pts], [p + ax * L for p in pts]]
    q = (0, 1, 3, 2)
    face(key, [ends[0][i] for i in q][::-1], tile=tile); face(key, [ends[1][i] for i in q], tile=tile)
    for k in range(4):
        i, j = q[k], q[(k + 1) % 4]
        face(key, [ends[0][i], ends[0][j], ends[1][j], ends[1][i]], tile=tile)


def cyl(key, c, r, h, seg=12, r_top=None):
    r_top = r if r_top is None else r_top
    bm = bm_of(key)
    lo = [bm.verts.new(c + Vector((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), 0))) for i in range(seg)]
    hi = [bm.verts.new(c + Vector((r_top * math.cos(2 * math.pi * i / seg), r_top * math.sin(2 * math.pi * i / seg), h))) for i in range(seg)]
    for i in range(seg):
        bm.faces.new([lo[i], lo[(i + 1) % seg], hi[(i + 1) % seg], hi[i]])
    bm.faces.new(hi)
    bm.loops.layers.uv.verify()


# --- Materials -----------------------------------------------------------------------------------
MATS['pave'] = mat('hg_pave', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'paving.jpg')))
concrete = load(os.path.abspath('assets/textures/concrete/concrete.jpg'))
MATS['steps'] = mat('hg_steps', (0.70, 0.62, 0.48), 0.9, tex=concrete)             # the seats' warm concrete (marche.jpeg)
MATS['seawall'] = mat('hg_seawall', (0.50, 0.48, 0.45), 0.95, tex=concrete)
MATS['kerb'] = mat('hg_kerb', (0.62, 0.61, 0.58), 0.9, tex=concrete)
MATS['rock'] = mat('hg_rock', (0.30, 0.28, 0.25), 0.95, tex=concrete)
grass = load(os.path.abspath('assets/textures/road/grass.jpg'))
MATS['lawn'] = mat('hg_lawn', (1, 1, 1), 0.95, tex=grass)
MATS['walk'] = mat('hg_walk', (0.62, 0.58, 0.52), 0.9, tex=concrete)
MATS['hedge'] = mat('hg_hedge', (1, 1, 1), 0.9, tex=load(os.path.abspath('assets/villas/tex/hedge.jpg')))
MATS['side'] = mat('hg_side', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'side_wall.jpg')))
MATS['rail'] = mat('hg_rail', (0.72, 0.73, 0.74), 0.45, 0.7, cull=False)
MATS['panels'] = mat('hg_panels', (1, 1, 1), 0.7, tex=load(os.path.join(TEX, 'toilet_panels.jpg')))
MATS['plaster'] = mat('hg_plaster', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'plaster.jpg')))
MATS['fascia'] = mat('hg_fascia', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'fascia.jpg')))
MATS['white'] = mat('hg_white', (0.78, 0.78, 0.76), 0.85, tex=concrete)
MATS['sign'] = mat('hg_sign', (0.10, 0.55, 0.75), 0.4)
MATS['parking'] = mat('hg_parking', (1, 1, 1), 0.85, tex=load(os.path.abspath('assets/textures/concrete/parking.jpg')))
MATS['soil'] = mat('hg_soil', (0.36, 0.28, 0.20), 0.95)
# the playground's colors (air_de_jeux.jpeg)
MATS['pole'] = mat('hg_pole', (0.62, 0.64, 0.66), 0.4, 0.7, cull=False)
MATS['orange'] = mat('hg_orange', (0.92, 0.36, 0.08), 0.5, cull=False)
MATS['green'] = mat('hg_green', (0.38, 0.82, 0.12), 0.5, cull=False)
MATS['purple'] = mat('hg_purple', (0.30, 0.18, 0.62), 0.35, cull=False)
MATS['red'] = mat('hg_red', (0.80, 0.08, 0.08), 0.5, cull=False)
MATS['chain'] = mat('hg_chain', (0.55, 0.55, 0.55), 0.4, 0.8, cull=False)

# --- The seafront: the promenade's stones out to the new coast, the sea wall, rocks ------------------
LAND = PLAN['land']
flat('pave', LAND, Y_PAVE, 6.0)
# the sea wall: the land's edge where it meets the sea (the moved coast, beyond the old one)
SH = [np.array(p) for p in PLAN['shore']]


def near_shore(p, d=2.5):
    p = np.array(p)
    for a, b in zip(SH, SH[1:]):
        ab = b - a; t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1)
        if np.linalg.norm(a + t * ab - p) < d: return True
    return False


def inside_land(p):
    x, z = p; r = False
    for (x1, z1), (x2, z2) in zip(LAND, LAND[1:] + LAND[:1]):
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: r = not r
    return r


ring = LAND + [LAND[0]]
for (x0, z0), (x1, z1) in zip(ring, ring[1:]):
    mid = ((x0 + x1) / 2, (z0 + z1) / 2)
    if not near_shore(mid): continue
    face('seawall', [G(x0, z0, Y_PAVE), G(x1, z1, Y_PAVE), G(x1, z1, -1.6), G(x0, z0, -1.6)], tile=3.0)
    face('seawall', [G(x1, z1, Y_PAVE), G(x0, z0, Y_PAVE), G(x0, z0, -1.6), G(x1, z1, -1.6)], tile=3.0)
# rocks along it: the user's rock model, laid by tools/build_hank_point.py (ROCKS: the
# drawn boulders instead, three rows sinking into the sea)
ROCKS = False
rock_count = 0
for a, b in (zip(SH, SH[1:]) if ROCKS else ()):
    ab = b - a; L = np.linalg.norm(ab); t_ = ab / L
    out_ = np.array([t_[1], -t_[0]])
    mid = (a + b) / 2
    if inside_land(mid + out_ * 3.0): out_ = -out_          # (outward: into the sea)
    for row, (off, y, r0) in enumerate(((1.0, -0.2, 1.1), (2.8, -0.7, 1.3), (4.8, -1.2, 1.5))):
        s = RNG.uniform(0, 1.2)
        while s < L:
            r = r0 * RNG.uniform(0.7, 1.25)
            c = a + t_ * s + out_ * (off + RNG.uniform(-0.5, 0.5))
            me = bpy.data.meshes.new('r'); bmr = bmesh.new()
            bmesh.ops.create_icosphere(bmr, subdivisions=1, radius=1.0)
            for v in bmr.verts:
                v.co = Vector((v.co.x * r * RNG.uniform(0.85, 1.25), v.co.y * r * RNG.uniform(0.85, 1.25), v.co.z * r * 0.62 * RNG.uniform(0.8, 1.2)))
            rot = Matrix.Rotation(RNG.uniform(0, 6.28), 4, 'Z')
            bmesh.ops.transform(bmr, matrix=Matrix.Translation(G(c[0], c[1], y + RNG.uniform(-0.15, 0.15))) @ rot, verts=bmr.verts)
            dst = bm_of('rock'); lay = dst.loops.layers.uv.verify()
            vmap = {v: dst.verts.new(v.co) for v in bmr.verts}
            for f in bmr.faces:
                nf = dst.faces.new([vmap[v] for v in f.verts])
                for l in nf.loops: l[lay].uv = ((l.vert.co.x + l.vert.co.z) / 2.0, (l.vert.co.y + l.vert.co.z) / 2.0)
            bmr.free(); bpy.data.meshes.remove(me)
            rock_count += 1
            s += r * RNG.uniform(1.3, 1.7)

# --- The garden ------------------------------------------------------------------------------------
GARDEN = PLAN['garden']
flat('lawn', GARDEN, Y_LAWN, 4.0)
gring = GARDEN + [GARDEN[0]]
for (x0, z0), (x1, z1) in zip(gring, gring[1:]):
    a, b = G(x0, z0), G(x1, z1)
    L = (b - a).length
    if L < 0.05: continue
    # the kerb round it: its outer face from the promenade up to the lawn, a little rim
    face('kerb', [a + UP * Y_PAVE, b + UP * Y_PAVE, b + UP * (Y_LAWN + 0.06), a + UP * (Y_LAWN + 0.06)], tile=2.0)
    face('kerb', [b + UP * Y_PAVE, a + UP * Y_PAVE, a + UP * (Y_LAWN + 0.06), b + UP * (Y_LAWN + 0.06)], tile=2.0)
# its walks: 2.4 m wide strips over the lawn
for w in PLAN['walks']:
    pts = [np.array(p) for p in w]
    for a, b in zip(pts, pts[1:]):
        t_ = (b - a) / np.linalg.norm(b - a); n_ = np.array([-t_[1], t_[0]]) * 1.2
        quadp = [a - n_, b - n_ + t_ * 1.0, b + n_ + t_ * 1.0, a + n_]
        flat('walk', [list(p) for p in quadp], Y_LAWN + 0.02, 3.0)
# a low hedge along the road side (gaps at the walks)
west_edge = [p for p in GARDEN]
xs = [UVP(u, 2.4) for u in np.arange(4, 138, 0.1)]
run = []
walk_u = [45.5, 100.5]
for u in np.arange(4, 138, 3.0):
    if any(abs(u - w) < 3.5 for w in walk_u): continue
    a = G(*UVP(u, 3.6)); b = G(*UVP(u + 3.0, 3.6))
    rot = math.atan2(b.y - a.y, b.x - a.x)
    box('hedge', (a + b) / 2 + UP * Y_LAWN, 3.05, 1.1, 0.9 + 0.15 * RNG.random(), rot, tile=1.6)

# --- The stepped seats -------------------------------------------------------------------------------
(ax_, az_), (bx_, bz_) = PLAN['steps']
A, B = np.array([ax_, az_]), np.array([bx_, bz_])
T = (B - A) / np.linalg.norm(B - A); LEN = float(np.linalg.norm(B - A))
S = np.array([-T[1], T[0]])
if np.dot(S, EN) < 0: S = -S                           # down the steps: toward the sea
NSTEP, RISE, TREAD = 6, 0.40, 0.85
TOP = Y_PAVE + NSTEP * RISE                            # 2.55 m
PLAT, BANK = 3.0, 7.0                                  # the top's walk, the grassed bank behind


SV = Vector((S[0], -S[1], 0))                          # (Blender) down the steps
TV = Vector((T[0], -T[1], 0))


def SP(t, s, y):
    p = A + T * t + S * s
    return G(p[0], p[1], y)


# profile across (s, height of the surface), from the garden's lawn to the promenade
PROF = [(-PLAT - BANK, Y_LAWN), (-PLAT, TOP), (0.0, TOP)]
for i in range(NSTEP):
    PROF += [(i * TREAD, TOP - (i + 1) * RISE), ((i + 1) * TREAD, TOP - (i + 1) * RISE)]
for (s0, y0), (s1, y1) in zip(PROF, PROF[1:]):
    key = 'lawn' if s1 <= -PLAT + 1e-6 else 'steps'
    if abs(s1 - s0) > 1e-6:          # treads, the top, the bank
        face(key, [SP(0, s0, y0), SP(LEN, s0, y0), SP(LEN, s1, y1), SP(0, s1, y1)], tile=2.5 if key == 'steps' else 4.0, want=UP)
    else:                            # risers
        face('steps', [SP(0, s0, y0), SP(LEN, s0, y0), SP(LEN, s1, y1), SP(0, s1, y1)], tile=2.5, want=SV)
# the ends: white walls with graffiti, the profile's outline raised 0.5 m, a railing on top
for t, sgn in ((0.0, -1), (LEN, 1)):
    top = [(s, y + 0.5) for s, y in PROF]
    smax = PROF[-1][0]
    bottom_s0, bottom_s1 = PROF[0][0], smax
    for (s0, y0), (s1, y1) in zip(top, top[1:]):
        for dt in (0.0, sgn * 0.3):
            q = [SP(t + dt, s0, Y_PAVE - 0.05), SP(t + dt, s1, Y_PAVE - 0.05), SP(t + dt, s1, y1), SP(t + dt, s0, y0)]
            # (the picture over the wall: 5 m x 2.5 m a repeat; outer face away from the steps)
            face('side', q, uvs=[(s0 / 5.0, 0), (s1 / 5.0, 0), (s1 / 5.0, (y1 - Y_PAVE) / 2.5), (s0 / 5.0, (y0 - Y_PAVE) / 2.5)],
                 want=TV * (sgn if dt != 0.0 else -sgn))
        face('white', [SP(t, s0, y0), SP(t + sgn * 0.3, s0, y0), SP(t + sgn * 0.3, s1, y1), SP(t, s1, y1)], tile=1.0, want=UP + SV * 0.01)
    # the railing on the top part: posts and two rails, 1.0 m
    for s in np.arange(-PLAT - BANK + 0.3, 0.01, 0.13):
        y = np.interp(s, [p[0] for p in PROF], [p[1] for p in PROF]) + 0.5
        beam('rail', SP(t + sgn * 0.15, s, y), SP(t + sgn * 0.15, s, y + 1.0), 0.03)
    for h in (0.05, 1.0):
        pts = [(s, np.interp(s, [p[0] for p in PROF], [p[1] for p in PROF]) + 0.5 + h) for s in (-PLAT - BANK + 0.3, -PLAT, 0.0)]
        for (s0, y0), (s1, y1) in zip(pts, pts[1:]):
            beam('rail', SP(t + sgn * 0.15, s0, y0), SP(t + sgn * 0.15, s1, y1), 0.05)
# under the bank: its outer face toward the garden (a low concrete edge)
face('kerb', [SP(0, -PLAT - BANK, Y_PAVE), SP(0, -PLAT - BANK, Y_LAWN + 0.05), SP(LEN, -PLAT - BANK, Y_LAWN + 0.05), SP(LEN, -PLAT - BANK, Y_PAVE)], tile=2.0)

# --- The public toilets -------------------------------------------------------------------------------
TO = PLAN['toilets']
C = np.array(TO['center']); F = np.array(TO['front']); Rt = np.array([-F[1], F[0]])
W_, D_, H_ = TO['width'], TO['depth'], 3.0


def TP(a, b, y):
    """a along the front (its width), b toward the front, from the center."""
    p = C + Rt * a + F * b
    return G(p[0], p[1], y)


Y0 = Y_PAVE
FRONT = TP(0, 1, 0) - TP(0, 0, 0)
corners = [(-W_ / 2, -D_ / 2), (W_ / 2, -D_ / 2), (W_ / 2, D_ / 2), (-W_ / 2, D_ / 2)]
# walls: the front (b = +D/2) of panels between plaster piers, the others plaster
PANEL_A0, PANEL_A1 = -W_ / 2 + 1.2, -W_ / 2 + 1.2 + 6.6     # 6 panels (two repeats of the picture's three)
for (a0, b0), (a1, b1) in zip(corners, corners[1:] + corners[:1]):
    front = abs(b0 - D_ / 2) < 1e-6 and abs(b1 - D_ / 2) < 1e-6
    if not front:
        L = math.hypot(a1 - a0, b1 - b0)
        out_ = TP((a0 + a1) / 2, (b0 + b1) / 2, 0) - TP(0, 0, 0)
        face('plaster', [TP(a0, b0, Y0 - 0.2), TP(a1, b1, Y0 - 0.2), TP(a1, b1, H_ + Y0), TP(a0, b0, H_ + Y0)],
             uvs=[(0, 0), (L / 1.6, 0), (L / 1.6, (H_ + 0.2) / 2.4), (0, (H_ + 0.2) / 2.4)], want=out_)
        continue
    # (the front runs from a = +W/2 to -W/2: seen from outside, left to right is -W/2 .. +W/2)
    segs = [(-W_ / 2, PANEL_A0, 'plaster'), (PANEL_A0, PANEL_A1, 'panels'), (PANEL_A1, W_ / 2, 'plaster')]
    for s0, s1, key in segs:
        if key == 'panels':
            face('panels', [TP(s0, D_ / 2, Y0), TP(s1, D_ / 2, Y0), TP(s1, D_ / 2, Y0 + 2.4), TP(s0, D_ / 2, Y0 + 2.4)],
                 uvs=[(0, 0), (2, 0), (2, 1), (0, 1)], want=FRONT)
            face('plaster', [TP(s0, D_ / 2, Y0 + 2.4), TP(s1, D_ / 2, Y0 + 2.4), TP(s1, D_ / 2, Y0 + H_), TP(s0, D_ / 2, Y0 + H_)],
                 uvs=[(0, 0.75), (2.0, 0.75), (2.0, 1), (0, 1)], want=FRONT)
        else:
            face('plaster', [TP(s0, D_ / 2, Y0 - 0.2), TP(s1, D_ / 2, Y0 - 0.2), TP(s1, D_ / 2, Y0 + H_), TP(s0, D_ / 2, Y0 + H_)],
                 uvs=[(0, 0), ((s1 - s0) / 1.6, 0), ((s1 - s0) / 1.6, 1.33), (0, 1.33)], want=FRONT)
# its sign, beside the panels
box('sign', TP(PANEL_A1 - 0.45, D_ / 2 + 0.02, Y0 + 1.9), 0.4, 0.04, 0.3, math.atan2(-Rt[1], Rt[0]))
# the roof slab: 0.35 m, reaching 2.6 m over the front, 0.4 m elsewhere
ra0, ra1, rb0, rb1 = -W_ / 2 - 0.4, W_ / 2 + 0.4, -D_ / 2 - 0.4, D_ / 2 + 2.6
yr0, yr1 = Y0 + H_, Y0 + H_ + 0.35
rc = [(ra0, rb0), (ra1, rb0), (ra1, rb1), (ra0, rb1)]
face('white', [TP(a, b, yr1) for a, b in rc], tile=3.0, want=UP)
face('white', [TP(a, b, yr0) for a, b in rc], tile=3.0, want=-UP)
for (a0, b0), (a1, b1) in zip(rc, rc[1:] + rc[:1]):
    L = math.hypot(a1 - a0, b1 - b0)
    face('fascia', [TP(a0, b0, yr0), TP(a1, b1, yr0), TP(a1, b1, yr1), TP(a0, b0, yr1)], uvs=[(0, 0), (L / 12.0, 0), (L / 12.0, 1), (0, 1)],
         want=TP((a0 + a1) / 2, (b0 + b1) / 2, 0) - TP((ra0 + ra1) / 2, (rb0 + rb1) / 2, 0))
# a slim column under the slab's far corner (as in the picture)
cyl('white', TP(W_ / 2 + 0.1, D_ / 2 + 2.3, Y0), 0.14, H_, 10)
# before it: the paved square, a concrete bench wall and a stone bench, a barrier
bw_rot = math.atan2(-Rt[1], Rt[0])
box('white', TP(1.5, D_ / 2 + 6.0, Y_PAVE), 6.0, 0.28, 1.05, bw_rot, tile=2.0)
box('kerb', TP(2.2, D_ / 2 + 5.4, Y_PAVE + 0.38), 4.2, 0.6, 0.1, bw_rot, tile=2.0)
for a in (0.4, 2.2, 4.0):
    box('kerb', TP(a, D_ / 2 + 5.4, Y_PAVE), 0.35, 0.5, 0.38, bw_rot, tile=2.0)
box('white', TP(-3.8, D_ / 2 + 5.6, Y_PAVE), 1.2, 0.6, 0.25, bw_rot, tile=2.0)   # (its stone seat end)
# a concrete barrier (jersey): its section narrowing upward
jc = TP(8.5, D_ / 2 + 6.5, Y_PAVE)
for k, (w, h0, h1) in enumerate(((0.6, 0.0, 0.25), (0.25, 0.25, 0.85))):
    box('white', jc + UP * h0, 2.0, w, h1 - h0, bw_rot, tile=2.0)
# palm pits on the square (the palms are props)
for a, b in ((-7.0, D_ / 2 + 8.0), (5.0, D_ / 2 + 9.5)):
    cyl('kerb', TP(a, b, Y_PAVE), 0.75, 0.04, 16)
    cyl('soil', TP(a, b, Y_PAVE + 0.04), 0.68, 0.005, 16)

# --- The car park -------------------------------------------------------------------------------------
PK = PLAN['parking']
bm = bm_of('parking')
vs = [bm.verts.new(G(x, z, Y_PARK)) for x, z in PK]
f = bm.faces.new(vs); f.normal_update()
if f.normal.z < 0: f.normal_flip()
lay = bm.loops.layers.uv.verify()
for l in f.loops:
    x, z = l.vert.co.x, -l.vert.co.y
    r = np.array([x, z]) - O
    u, v = float(r @ DN), float(r @ EN)
    l[lay].uv = (u / 2.5, (v - 1.75) / 16.0)
# its kerb on the three sides off the road
pring = PK + [PK[0]]
for (x0, z0), (x1, z1) in zip(pring, pring[1:]):
    mid = np.array([(x0 + x1) / 2, (z0 + z1) / 2]) - O
    if float(mid @ EN) < 3.0: continue                 # (the road side: open)
    a, b = G(x0, z0), G(x1, z1)
    rot = math.atan2(b.y - a.y, b.x - a.x)
    box('kerb', (a + b) / 2 + UP * (Y_PAVE - 0.05), (b - a).length + 0.2, 0.2, 0.25, rot, tile=2.0)

# --- The playground ----------------------------------------------------------------------------------
PG = PLAN['playground']
xs_ = [p[0] for p in PG]; zs_ = [p[1] for p in PG]
px0, px1, pz0, pz1 = min(xs_), max(xs_), min(zs_), max(zs_)
PPM = 8
w, h = int((px1 - px0) * PPM), int((pz1 - pz0) * PPM)
yy, xx = (np.mgrid[0:h, 0:w] + 0.5) / PPM
rgb = np.ones((h, w, 3)) * np.array([0.10, 0.13, 0.24])
rgb *= (1 + 0.08 * (RNG.random((h, w)) - 0.5))[..., None]
MATS['rubber'] = mat('hg_rubber', (1, 1, 1), 0.95, tex=image('hg_rubber', rgb[::-1]))
bm = bm_of('rubber')
vs = [bm.verts.new(G(x, z, Y_PLAY)) for x, z in PG]
f = bm.faces.new(vs); f.normal_update()
if f.normal.z < 0: f.normal_flip()
lay = bm.loops.layers.uv.verify()
for l in f.loops:
    x, z = l.vert.co.x, -l.vert.co.y
    l[lay].uv = ((x - px0) / (px1 - px0), 1 - (z - pz0) / (pz1 - pz0))
# its rim
gring2 = PG + [PG[0]]
for (x0, z0), (x1, z1) in zip(gring2, gring2[1:]):
    a, b = G(x0, z0), G(x1, z1)
    face('kerb', [a + UP * Y_PAVE, b + UP * Y_PAVE, b + UP * (Y_PLAY + 0.03), a + UP * (Y_PLAY + 0.03)], tile=2.0)
    face('kerb', [b + UP * Y_PAVE, a + UP * Y_PAVE, a + UP * (Y_PLAY + 0.03), b + UP * (Y_PLAY + 0.03)], tile=2.0)


def PGP(u, v, y=Y_PLAY):
    x, z = UVP(u, v)
    return G(x, z, y)


def swing(u, v, along):
    """A swing: two A-frames (grey legs, a green inner leg, an orange panel at the top), a beam, two seats."""
    span, H = 3.4, 2.5
    T2 = np.array([math.cos(along), math.sin(along)])                      # (u, v) direction of the beam
    N2 = np.array([-T2[1], T2[0]])
    for k in (-1, 1):
        cu, cv = np.array([u, v]) + T2 * k * span / 2
        top = PGP(cu, cv, Y_PLAY + H)
        f1 = PGP(*(np.array([cu, cv]) + N2 * 1.1)); f2 = PGP(*(np.array([cu, cv]) - N2 * 1.1))
        beam('pole', f1, top, 0.13); beam('pole', f2, top, 0.13)
        g1 = PGP(*(np.array([cu, cv]) + N2 * 0.75)); g2 = PGP(*(np.array([cu, cv]) - N2 * 0.75))
        beam('green', g1, top - UP * 0.6, 0.22, 0.08); beam('green', g2, top - UP * 0.6, 0.22, 0.08)
        # the orange panel: a triangle between the legs' top parts
        p1 = top + (f1 - top) * 0.55; p2 = top + (f2 - top) * 0.55
        face('orange', [p1, p2, top + UP * 0.25])
        face('orange', [p2, p1, top + UP * 0.25])
    beam('pole', PGP(*(np.array([u, v]) - T2 * span / 2), Y_PLAY + H), PGP(*(np.array([u, v]) + T2 * span / 2), Y_PLAY + H), 0.1)
    for k in (-0.8, 0.8):
        su, sv = np.array([u, v]) + T2 * k
        for d in (-0.22, 0.22):
            a = PGP(*(np.array([su, sv]) + T2 * d), Y_PLAY + H); b = PGP(*(np.array([su, sv]) + T2 * d), Y_PLAY + 0.5)
            beam('chain', a, b, 0.025)
        c = PGP(su, sv, Y_PLAY + 0.45)
        box('red', c, 0.5, 0.25, 0.06, math.atan2((PGP(*(np.array([su, sv]) + T2)) - c).y, (PGP(*(np.array([su, sv]) + T2)) - c).x))


def tower(u, v, along):
    """A slide tower: a deck on four green posts, orange side panels, a roof, a ladder, a purple slide."""
    T2 = np.array([math.cos(along), math.sin(along)]); N2 = np.array([-T2[1], T2[0]])
    rot = math.atan2((PGP(*(np.array([u, v]) + T2)) - PGP(u, v)).y, (PGP(*(np.array([u, v]) + T2)) - PGP(u, v)).x)
    deck = 1.3
    for i in (-1, 1):
        for j in (-1, 1):
            p = PGP(*(np.array([u, v]) + T2 * i * 0.65 + N2 * j * 0.65))
            box('green', p, 0.14, 0.14, 2.9, rot)
    box('orange', PGP(u, v, Y_PLAY + deck), 1.4, 1.4, 0.08, rot)
    for j in (-1, 1):
        box('orange', PGP(*(np.array([u, v]) + N2 * j * 0.68), Y_PLAY + deck + 0.1), 1.3, 0.05, 0.8, rot)
    box('orange', PGP(u, v, Y_PLAY + 2.9), 1.6, 1.6, 0.06, rot)
    # the ladder (behind), the slide (in front)
    lb = np.array([u, v]) - T2 * 0.7
    for j in (-0.3, 0.3):
        beam('green', PGP(*(lb + N2 * j - T2 * 0.6)), PGP(*(lb + N2 * j), Y_PLAY + deck + 0.9), 0.06)
    for k in range(1, 5):
        t = k / 5
        beam('pole', PGP(*(lb - T2 * 0.6 * (1 - t) + N2 * -0.3), Y_PLAY + (deck + 0.9) * t), PGP(*(lb - T2 * 0.6 * (1 - t) + N2 * 0.3), Y_PLAY + (deck + 0.9) * t), 0.04)
    s0 = np.array([u, v]) + T2 * 0.7
    s1 = s0 + T2 * 2.8
    a0, a1 = PGP(*(s0 - N2 * 0.3), Y_PLAY + deck), PGP(*(s0 + N2 * 0.3), Y_PLAY + deck)
    b0, b1 = PGP(*(s1 - N2 * 0.3), Y_PLAY + 0.3), PGP(*(s1 + N2 * 0.3), Y_PLAY + 0.3)
    face('purple', [a0, b0, b1, a1]); face('purple', [a1, b1, b0, a0])
    for side in (-0.32, 0.32):
        c0, c1 = PGP(*(s0 + N2 * side), Y_PLAY + deck), PGP(*(s1 + N2 * side), Y_PLAY + 0.3)
        face('purple', [c0, c1, c1 + UP * 0.25, c0 + UP * 0.25]); face('purple', [c1, c0, c0 + UP * 0.25, c1 + UP * 0.25])


swing(166.0, 37.0, 0.0)
swing(180.0, 45.0, 0.0)
tower(194.0, 35.0, math.pi / 2)
tower(170.0, 49.0, -math.pi / 2)
# spring riders
for u, v, key in ((186.0, 34.0, 'orange'), (188.5, 50.0, 'green'), (160.0, 44.0, 'red')):
    p = PGP(u, v)
    cyl('chain', p, 0.08, 0.45, 8)
    box(key, p + UP * 0.45, 0.8, 0.3, 0.35, RNG.uniform(0, 3))

# --- Export ----------------------------------------------------------------------------------------------
coll = bpy.context.scene.collection
for key, bm in meshes.items():
    me = bpy.data.meshes.new('hg_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('hg_' + key, me))
for o in coll.objects: o.select_set(True)
# (all opaque: JPEG)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
base = os.path.splitext(out)[0]
json.dump({'_doc': 'tools/build_hank_garden.py: the seafront garden north of the annexe Casa-Anfa (its land over the map: its trees gone)',
           'replace': [LAND], 'noTrees': True}, open(base + '.json', 'w'), indent=1)
json.dump(PLAN['props'] + [['palm_free', *[round(c, 2) for c in (TP(a, b, 0).x, 0.0, -TP(a, b, 0).y)], 0.0] for a, b in ((-7.0, D_ / 2 + 8.0), (5.0, D_ / 2 + 9.5))],
          open(base + '.props.json', 'w'))
print('written', out, sum(len(o.data.polygons) for o in coll.objects), 'faces,', rock_count, 'rocks')
