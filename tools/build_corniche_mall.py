"""The corniche from the green cross past the hotel Val d'Anfa's roundabout to the Aksal mall, as the
user's reference sheet (2026-11-02, tools/reality/sources/corniche_mall_reference.png), along the
boulevard's sea side (tools/plan_corniche_mall.py: the curb, the way to the sea, the shore, the gaps):

  from the curb toward the sea (the sheet's typical section):
    1.50 m lawn: date palms (src/props.js palm_date: tools/prepare_plantcatalog.py) every 10 m, the tall
         black street lamps between them;
    2.50 m blue resin cycle lane, white edges, a white bicycle and arrow painted every 40 m;
    1.50 m lawn: date palms (half a step on), a clipped hedge along the promenade's side;
    8.00 m grey concrete pavers (narrower where the sea is near: down to 3 m, none under), black
         light bollards along the hedge, stone benches facing the land, a hedge with pink oleander
         along the sea side; every ~170 m the white slatted arch pergola (16 m long, 3.5 m high,
         posts, stone benches under it).
  Nothing where a road crosses (the plan's gaps).

    python3 tools/plan_corniche_mall.py tools/corniche_mall_plan.json
    blender -b --python tools/build_corniche_mall.py -- assets/corniche_mall

Writes <out>/chunk_<k>.glb (400 m each, game coordinates: landmarks at the origin), <out>/palmiers.props.json
(src/main.js extraProps) and <out>/zone.json (replace, noTrees, clearProps: the map's buildings, trees and
street props on the band gone).
"""
import sys, os, json, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
PLAN = json.load(open('tools/corniche_mall_plan.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
C = np.array(PLAN['curb']); NS = np.array(PLAN['sea']); SH = np.array(PLAN['shore'])
GAPS = PLAN['gaps']
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
L = float(S[-1])
END = min([g[0] for g in GAPS if g[1] >= L - 1] + [L])            # (the last gap runs to the end: stop there)
rng = np.random.default_rng(1102)
CHUNK = 400.0
print('CORNICHE MALL %.0f m, built to %.0f' % (L, END))

# --- the section (v: m from the curb toward the sea) -------------------------------------------------------
V_LAWN1 = (0.0, 1.5); V_LANE = (1.5, 4.0); V_LAWN2 = (4.0, 5.5); V_PROM0 = 5.5
PROM_MAX, PROM_MIN, SEA_HEDGE = 8.0, 3.0, 1.2
Z = 0.16                                                         # (the sidewalk's top)


def idx(u):
    u = min(max(u, 0), L)
    i = min(int(np.searchsorted(S, u, side='right') - 1), len(C) - 2)
    return i, (u - S[i]) / max(1e-9, S[i + 1] - S[i])


def lerp(A, u):
    i, f = idx(u)
    return A[i] * (1 - f) + A[i + 1] * f


def P(u, v):
    n = lerp(NS, u); n /= np.linalg.norm(n)
    return lerp(C, u) + n * v


def shore(u):
    return float(np.interp(u, S, SH_s))


SH_s = np.array([SH[max(0, i - 10):i + 11].min() for i in range(len(SH))])     # (the nearest sea around)


def prom_w(u):
    """The paved promenade's width: 8 m, less where the sea is near (the oleander hedge and 0.5 m kept)."""
    w = min(PROM_MAX, shore(u) - V_PROM0 - SEA_HEDGE - 0.5)
    return w if w >= PROM_MIN else 0.0


PW = np.array([prom_w(u) for u in S])
PW = np.array([PW[max(0, i - 6):i + 7].min() for i in range(len(PW))])         # (no sudden steps)


def W(u):
    return float(np.interp(u, S, PW))


def in_gap(u, pad=0.0):
    return u > END - pad or any(a - pad <= u <= b + pad for a, b in GAPS)


def V(p, z):
    return Vector((float(p[0]), float(-p[1]), float(z)))


def tangent(u):
    t = P(u + 0.5, 0) - P(u - 0.5, 0); t /= np.linalg.norm(t)
    return t, np.array([-t[1], t[0]]) * np.sign(np.dot(np.array([-t[1], t[0]]), lerp(NS, u)))


# --- materials -------------------------------------------------------------------------------------------------
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, color=None, image=None, rough=0.9, metal=0.0, emit=None, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = image if isinstance(image, bpy.types.Image) else bpy.data.images.load(os.path.abspath(image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    elif color: b.inputs['Base Color'].default_value = (*srgb(color), 1)
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit), 1); b.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = cull
    return m


def tinted(path, color, name, keep=0.6):
    """An image's grain on a colour, baked in (glTF drops a multiply node): saved as <out>/<name>.jpg."""
    img = bpy.data.images.load(os.path.abspath(path)); w, h = img.size
    a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., :3]
    lum = a.mean(2, keepdims=True); rel = lum / max(1e-3, float(lum.mean()))
    c = np.array(srgb(color))
    rgb = np.clip(c[None, None, :] * (1 + keep * (rel - 1)), 0, 1)
    new = bpy.data.images.new(name, w, h); new.pixels[:] = np.dstack([rgb, np.ones((h, w, 1), np.float32)]).ravel()
    new.filepath_raw = os.path.abspath(os.path.join(out, name + '.jpg')); new.file_format = 'JPEG'; new.save()
    bpy.data.images.remove(img)
    return new


def pavers(name, px=1024, size=2.4):
    """The sheet's grey concrete pavers: 20 x 10 cm in running bond, three greys, thin joints, some grain:
    <out>/<name>.jpg, size m a tile."""
    r = np.random.default_rng(7)
    k = px / size
    y, x = np.mgrid[0:px, 0:px] / k
    row = np.floor(y / 0.1).astype(int)
    col = np.floor(x / 0.2 + 0.5 * (row % 2)).astype(int)
    tone = r.choice([0.50, 0.56, 0.62, 0.68], size=(row.max() + 2, col.max() + 3), p=[0.25, 0.35, 0.25, 0.15])
    g = tone[row, col % tone.shape[1]] + r.normal(0, 0.025, (px, px))
    fy = (y / 0.1) % 1; fx = (x / 0.2 + 0.5 * (row % 2)) % 1
    joint = (np.minimum(fy, 1 - fy) < 0.06) | (np.minimum(fx, 1 - fx) < 0.03)
    g = np.where(joint, 0.36, g)
    rgb = np.clip(np.dstack([g * 1.0, g * 0.99, g * 0.96]), 0, 1).astype(np.float32)
    img = bpy.data.images.new(name, px, px); img.pixels[:] = np.dstack([rgb, np.ones((px, px, 1), np.float32)]).ravel()
    img.filepath_raw = os.path.abspath(os.path.join(out, name + '.jpg')); img.file_format = 'JPEG'; img.save()
    return img


def oleander(name, px=512, size=0.9):
    """Oleander in bloom, as on the sheet: the hedge picture's leaves, darker, under many pink flower heads
    (five-petal blossoms in clusters, two pinks, light hearts): <out>/<name>.jpg, size m a tile."""
    r = np.random.default_rng(11)
    img = bpy.data.images.load(os.path.abspath('assets/villas/tex/hedge.jpg')); img.scale(px, px)
    a = np.array(img.pixels[:], np.float32).reshape(px, px, 4)[..., :3] * 0.95; bpy.data.images.remove(img)
    yy, xx = np.mgrid[0:px, 0:px]
    for _ in range(130):                                             # (clusters)
        cy, cx = r.uniform(0, px, 2)
        pink = np.array(srgb(['#e2577e', '#f07fa0', '#d94a72', '#f59ab5'][r.integers(4)]))
        for _ in range(r.integers(5, 11)):                           # (blossoms in it)
            by, bx = cy + r.normal(0, 14), cx + r.normal(0, 14)
            rad = r.uniform(4.5, 7.5)
            dy = (yy - by + px / 2) % px - px / 2; dx = (xx - bx + px / 2) % px - px / 2   # (tileable)
            d = np.hypot(dy, dx); ang = np.arctan2(dy, dx)
            petal = d < rad * (0.75 + 0.25 * np.cos(5 * ang + r.uniform(0, 6.28)))
            shade = np.clip(1.1 - 0.35 * d / rad, 0.6, 1.1)[..., None]
            a = np.where(petal[..., None], pink * shade, a)
            a = np.where((d < rad * 0.22)[..., None], np.array(srgb('#f7e6c9')), a)
    new = bpy.data.images.new(name, px, px); new.pixels[:] = np.dstack([np.clip(a, 0, 1), np.ones((px, px, 1), np.float32)]).ravel()
    new.filepath_raw = os.path.abspath(os.path.join(out, name + '.jpg')); new.file_format = 'JPEG'; new.save()
    return new


M = {
    'gazon': material('cm_gazon', image='assets/textures/road/grass.jpg', rough=0.95),
    # (2026-11-02: the user's picture's resin, a greyish teal blue: picked #5f8796, given as #599baf so it shows so under the game's light)
    'piste': material('cm_piste_bleue', image=tinted('assets/textures/road/asphalt.jpg', '#599baf', 'piste_bleue', keep=0.2), rough=0.8),
    'blanc': material('cm_peinture', '#f4f4f0', rough=0.6),
    'bordure': material('cm_bordure', image='assets/textures/sidewalk/curb_grey.jpg', rough=0.85),
    'paves': material('cm_paves', image=pavers('paves'), rough=0.85),
    'haie': material('cm_haie', image='assets/villas/tex/hedge.jpg', rough=0.95, cull=False),
    'terre': material('cm_terre', '#5b4a3a', rough=1.0),
    'metal_blanc': material('cm_pergola', '#f2f2ee', rough=0.4, metal=0.3, cull=False),
    'banc': material('cm_banc', image='assets/villas/tex/white.jpg', rough=0.8, cull=False),
    'noir': material('cm_noir', '#1c1e21', rough=0.45, metal=0.6),
    'lumiere': material('cm_lumiere', '#fff6e0', rough=0.3, emit='#fff1d0'),
}
KEYS = list(M)


class Chunks:
    """One bmesh per (chunk, material); u decides the chunk."""
    def __init__(self):
        self.bm = {}

    def get(self, u, key):
        k = (min(int(u // CHUNK), int(END // CHUNK)), key)
        if k not in self.bm:
            bm = bmesh.new(); bm.loops.layers.uv.verify(); self.bm[k] = bm
        return self.bm[k]


CH = Chunks()


def face(u, key, pts, uvs=None, scale=2.0):
    bm = CH.get(u, key); uvl = bm.loops.layers.uv.active
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for l, p, i in zip(f.loops, pts, range(len(pts))):
        l[uvl].uv = uvs[i] if uvs else (p.x / scale, p.y / scale)
    return f


def strip(key, u0, u1, v0, v1, z, step=1.0, scale=2.0, along=False):
    """A flat strip from v0(u) to v1(u) at z (callables or numbers); world UVs, or along u (along=True: u, v)."""
    f0 = v0 if callable(v0) else (lambda u, c=v0: c)
    f1 = v1 if callable(v1) else (lambda u, c=v1: c)
    us = list(np.arange(u0, u1, step)) + [u1]
    for a, b in zip(us, us[1:]):
        if in_gap((a + b) / 2) or b - a < 1e-3: continue
        q = [P(a, f0(a)), P(b, f0(b)), P(b, f1(b)), P(a, f1(a))]
        pts = [V(p, z) for p in q]
        uvs = [(a / scale, f0(a) / scale), (b / scale, f0(b) / scale), (b / scale, f1(b) / scale), (a / scale, f1(a) / scale)] if along else None
        f = face((a + b) / 2, key, pts, uvs, scale)
        f.normal_update()
        if f.normal.z < 0: f.normal_flip()


def side(key, u0, u1, v, z0, z1, step=1.0, scale=2.0, out=1):
    """A vertical band along v(u) from z0 to z1 (its face toward +v if out > 0)."""
    fv = v if callable(v) else (lambda u, c=v: c)
    us = list(np.arange(u0, u1, step)) + [u1]
    for a, b in zip(us, us[1:]):
        if in_gap((a + b) / 2) or b - a < 1e-3: continue
        pa, pb = P(a, fv(a)), P(b, fv(b))
        pts = [V(pa, z0), V(pb, z0), V(pb, z1), V(pa, z1)] if out < 0 else [V(pb, z0), V(pa, z0), V(pa, z1), V(pb, z1)]
        uvs = [(a / scale, z0 / scale), (b / scale, z0 / scale), (b / scale, z1 / scale), (a / scale, z1 / scale)]
        if out > 0: uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
        face((a + b) / 2, key, pts, uvs)


def box(u, key, c, t, n, along, across, z0, z1, scale=1.0):
    """A box centred on c (game x, z), its sides along t and n."""
    cs = [c + t * along / 2 + n * across / 2, c - t * along / 2 + n * across / 2, c - t * along / 2 - n * across / 2, c + t * along / 2 - n * across / 2]
    lo = [V(q, z0) for q in cs]; hi = [V(q, z1) for q in cs]
    face(u, key, lo[::-1], scale=scale); face(u, key, hi, scale=scale)
    for k in range(4):
        a, b = k, (k + 1) % 4
        w = float(np.linalg.norm(cs[b] - cs[a]))
        face(u, key, [lo[a], lo[b], hi[b], hi[a]], [(0, z0 / scale), (w / scale, z0 / scale), (w / scale, z1 / scale), (0, z1 / scale)])


def cylinder(u, key, c, z0, z1, r0, r1=None, seg=10):
    r1 = r0 if r1 is None else r1
    bm = CH.get(u, key)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=z1 - z0, matrix=Matrix.Translation(V(c, (z0 + z1) / 2)))


ends = [0.0] + [x for g in GAPS for x in g] + [END]
print('GAPS', GAPS)

# --- ground: lawns, the lane, the promenade, kerbs ------------------------------------------------------------
strip('gazon', 0, END, V_LAWN1[0] + 0.12, V_LAWN1[1], Z + 0.01, scale=3.0)
strip('bordure', 0, END, V_LAWN1[0], V_LAWN1[0] + 0.12, Z + 0.04)              # (the kerb on the road)
side('bordure', 0, END, V_LAWN1[0], 0.0, Z + 0.04, out=-1)
strip('bordure', 0, END, V_LANE[0] - 0.12, V_LANE[0] + 0.05, Z + 0.025)
strip('piste', 0, END, V_LANE[0] + 0.05, V_LANE[1] - 0.05, Z + 0.02, scale=3.0)
strip('bordure', 0, END, V_LANE[1] - 0.05, V_LANE[1] + 0.12, Z + 0.025)
for a_, b_ in ((V_LANE[0] + 0.18, V_LANE[0] + 0.30), (V_LANE[1] - 0.30, V_LANE[1] - 0.18)):   # (its white edge lines)
    strip('blanc', 0, END, a_, b_, Z + 0.024)
strip('gazon', 0, END, V_LAWN2[0] + 0.12, V_LAWN2[1], Z + 0.01, scale=3.0)
prom_end = lambda u: V_PROM0 + W(u)
strip('bordure', 0, END, V_PROM0 - 0.05, V_PROM0 + 0.1, Z + 0.025)
strip('paves', 0, END, V_PROM0 + 0.1, prom_end, Z + 0.02, scale=2.4, along=True)
# the sea-side bed of the oleander hedge, its kerb down to the ground past it
strip('terre', 0, END, prom_end, lambda u: prom_end(u) + SEA_HEDGE, Z + 0.015)
side('bordure', 0, END, lambda u: prom_end(u) + SEA_HEDGE, -0.3, Z + 0.015)

# --- the painted bicycle and arrow on the lane, every 40 m, both ways (white) -------------------------------------
def paint(u, shape, mid, flip):
    """shape: rings and segments in (along, across) m around the lane's middle at u."""
    t, n = tangent(u)
    if flip: t = -t
    c = P(u, mid); z = Z + 0.026

    def seg(a, b, w=0.06):
        a, b = np.array(a, float), np.array(b, float)
        d = b - a; ln = np.linalg.norm(d); d /= ln; m = np.array([-d[1], d[0]])
        q = [a - m * w / 2, b - m * w / 2, b + m * w / 2, a + m * w / 2]
        face(u, 'blanc', [V(c + t * x + n * y, z) for x, y in q])

    for kind, *a in shape:
        if kind == 'ring':
            (cx, cy), r = a
            k = 16
            for i in range(k):
                t0, t1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
                seg((cx + r * math.cos(t0), cy + r * math.sin(t0)), (cx + r * math.cos(t1), cy + r * math.sin(t1)), 0.07)
        elif kind == 'seg': seg(*a)
        elif kind == 'tri':
            face(u, 'blanc', [V(c + t * x + n * y, z) for x, y in a[0]])


# (seen from the rider, the bicycle across the lane: along u is "up" on the sheet)
BIKE = [('ring', (-0.55, 0.0), 0.32), ('ring', (0.55, 0.0), 0.32), ('seg', (-0.55, 0.0), (-0.1, 0.0)), ('seg', (-0.1, 0.0), (0.25, 0.35)),
        ('seg', (-0.55, 0.0), (-0.2, 0.35)), ('seg', (-0.2, 0.35), (0.25, 0.35)), ('seg', (-0.1, 0.0), (-0.25, 0.45)),
        ('seg', (-0.38, 0.45), (-0.12, 0.45)), ('seg', (0.25, 0.35), (0.55, 0.0)), ('seg', (0.25, 0.35), (0.2, 0.55)), ('seg', (0.1, 0.55), (0.32, 0.55))]
ARROW = [('seg', (-0.35, 0.0), (0.3, 0.0), 0.12), ('tri', [(0.3, -0.22), (0.3, 0.22), (0.65, 0.0)])]
mid = (V_LANE[0] + V_LANE[1]) / 2
for k, u in enumerate(np.arange(20.0, END - 5, 40.0)):
    if in_gap(u, 3): continue
    for flip, dv in ((False, -0.6), (True, 0.6)):
        # the bicycle lies along the lane (wheels along u), the arrow 2 m ahead of it
        paint(u, BIKE, mid + dv, flip)
        paint(u + (2.0 if not flip else -2.0), ARROW, mid + dv, flip)

# --- palms, lamps -----------------------------------------------------------------------------------------------
props = []
pole = M['noir']
for k, u in enumerate(np.arange(5.0, END - 2, 10.0)):
    if in_gap(u, 2.0): continue
    p = P(u, 0.75); props.append(['palm_date_free', round(float(p[0]), 2), Z, round(float(p[1]), 2), round(float(rng.uniform(0, 6.28)), 3)])
    if not in_gap(u + 5, 2.0):
        p = P(u + 5, 4.75); props.append(['palm_date_free', round(float(p[0]), 2), Z, round(float(p[1]), 2), round(float(rng.uniform(0, 6.28)), 3)])
    # (round lawn under each palm's foot: a ring of soil)
for u in np.arange(10.0, END - 2, 30.0):
    if in_gap(u, 2.0): continue
    t, n = tangent(u)
    c = P(u, 0.75)
    cylinder(u, 'noir', c, Z, Z + 0.5, 0.16, 0.13)
    cylinder(u, 'noir', c, Z + 0.5, Z + 9.0, 0.1, 0.065)
    box(u, 'noir', c - n * 0.8, t, n, 0.08, 1.7, Z + 8.9, Z + 8.98)          # (its arm over the road)
    box(u, 'noir', c - n * 1.6, t, n, 0.3, 0.7, Z + 8.8, Z + 9.0)
    box(u, 'lumiere', c - n * 1.6, t, n, 0.24, 0.6, Z + 8.79, Z + 8.8)

# --- the hedge along the promenade's land side, the bollards, the benches, the oleander hedge on the sea side ------------
NOISE = lambda u, s: 0.08 * math.sin(u * 1.7 + s) + 0.05 * math.sin(u * 4.3 + 2 * s)


def hedge(u0, u1, v0, v1, h, seed, key='haie'):
    """A clipped hedge: a box from v0(u) to v1(u), h tall (its top a little uneven), leafy texture."""
    f0 = v0 if callable(v0) else (lambda u, c=v0: c)
    f1 = v1 if callable(v1) else (lambda u, c=v1: c)
    us = list(np.arange(u0, u1, 1.0)) + [u1]
    for a, b in zip(us, us[1:]):
        if in_gap((a + b) / 2, 0.5): continue
        ha, hb = Z + h + NOISE(a, seed), Z + h + NOISE(b, seed)
        q0 = [P(a, f0(a) - 0.05), P(b, f0(b) - 0.05), P(b, f1(b) + 0.05), P(a, f1(a) + 0.05)]
        face((a + b) / 2, key, [V(q0[0], ha), V(q0[1], hb), V(q0[2], hb), V(q0[3], ha)],
             [(a / 1.6, f0(a) / 1.6), (b / 1.6, f0(b) / 1.6), (b / 1.6, f1(b) / 1.6), (a / 1.6, f1(a) / 1.6)])
        for pa, pb, za, zb in ((q0[0], q0[1], ha, hb), (q0[3], q0[2], ha, hb)):      # (its two long sides)
            face((a + b) / 2, key, [V(pa, Z), V(pb, Z), V(pb, zb), V(pa, za)],
                 [(a / 1.6, 0), (b / 1.6, 0), (b / 1.6, (zb - Z) / 1.6), (a / 1.6, (za - Z) / 1.6)])
        if in_gap(a - 1, 0.5) or a == us[0]:
            face(a, key, [V(q0[3], Z), V(q0[0], Z), V(q0[0], ha), V(q0[3], ha)])
        if in_gap(b + 1, 0.5) or b == us[-1]:
            face(b, key, [V(q0[1], Z), V(q0[2], Z), V(q0[2], hb), V(q0[1], hb)])


# the two green walls (2026-11-02, the user: made of the Ixora model's leaves): 2 m pieces of hedge, src/props.js
# hedge_low / hedge_high (tools/build_hedge_ixora.py), one every 1.9 m along each, turned with it
for kind, vf in (('hedge_low_free', lambda u: V_LAWN2[1] - 0.55), ('hedge_high_free', lambda u: prom_end(u) + 0.62)):
    for u in np.arange(1.0, END - 0.9, 1.9):
        if in_gap(u, 0.9): continue
        t, n = tangent(u)
        p = P(u, vf(u))
        props.append([kind, round(float(p[0]), 2), Z, round(float(p[1]), 2), round(float(math.atan2(-t[1], t[0])), 4)])


def blob(u, key, c, rx, rz, z0, seed):
    """A round flowering clump (oleander): a squashed sphere, lumpy."""
    bm = CH.get(u, key); uvl = bm.loops.layers.uv.active
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    r_ = np.random.default_rng(seed)
    for v in res['verts']:
        d = v.co.normalized()
        k = 1 + 0.18 * math.sin(d.x * 5 + seed) * math.cos(d.y * 4 + seed) + 0.1 * r_.uniform(-1, 1)
        v.co = Vector((c[0] + d.x * rx * k, -c[1] + d.y * rx * k, z0 + rz * (0.55 + 0.55 * d.z) * k))
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.smooth = True
        for l in f.loops: l[uvl].uv = ((l.vert.co.x + l.vert.co.y) / 0.9, l.vert.co.z / 0.9)


# (the flowering shrubs over the sea-side hedge, as on the sheet: PlantCatalog's Ixora with pink-red flower heads,
# src/props.js bush_ixora: tools/prepare_plantcatalog.py; two by two every ~4 m, some gaps, standing in the hedge)
for k, u in enumerate(np.arange(2.0, END - 1, 4.2)):
    if in_gap(u, 1.5) or rng.random() < 0.2: continue
    v = prom_end(u) + SEA_HEDGE / 2
    for j in range(1 + int(rng.random() < 0.6)):
        p = P(u + float(rng.uniform(-1.0, 1.0)), v + float(rng.uniform(-0.15, 0.15)))
        props.append(['bush_ixora_free', round(float(p[0]), 2), round(Z + 0.3 + float(rng.uniform(0, 0.15)), 2), round(float(p[1]), 2), round(float(rng.uniform(0, 6.28)), 3)])
for u in np.arange(4.0, END - 1, 8.0):                                           # (the bollards, along the land-side hedge)
    if in_gap(u, 1.5) or W(u) < PROM_MIN: continue
    t, n = tangent(u)
    c = P(u, V_PROM0 + 0.45)
    box(u, 'noir', c, t, n, 0.16, 0.16, Z + 0.02, Z + 0.95)
    box(u, 'lumiere', c, t, n, 0.17, 0.17, Z + 0.72, Z + 0.86)

# --- the pergolas (the sheet's detail: 16 m long, 3.5 m high, white slats across, posts), benches -------------------
PERG = []
u = 90.0
while u < END - 20:
    ok = all(not in_gap(x, 4) and W(x) >= 7.5 for x in np.arange(u - 9, u + 9, 1.0))
    if ok: PERG.append(u); u += 170.0
    else: u += 10.0
SPAN, RISE, PW_ = 16.0, 3.5, 5.6


def arch_h(x):
    """Height of the arch x m from its middle (an ellipse's top: the sheet's profile)."""
    return RISE * math.sqrt(max(0.0, 1 - (x / (SPAN / 2)) ** 2))


for uc in PERG:
    t, n = tangent(uc)
    vm = V_PROM0 + W(uc) / 2 + 0.3
    c = P(uc, vm)
    # two arched beams (flat bars 0.18 x 0.08), one each side, along u
    for s_ in (-1, 1):
        prev = None
        for x in np.linspace(-SPAN / 2, SPAN / 2, 33):
            p = c + t * x + n * s_ * PW_ / 2
            q = (p, Z + arch_h(x))
            if prev:
                (a, za), (b, zb) = prev, q
                d = np.array([b[0] - a[0], b[1] - a[1]]); ln = float(np.linalg.norm(d))
                face(uc, 'metal_blanc', [V(a - n * 0.04, za), V(b - n * 0.04, zb), V(b - n * 0.04, zb + 0.18), V(a - n * 0.04, za + 0.18)])
                face(uc, 'metal_blanc', [V(b + n * 0.04, zb), V(a + n * 0.04, za), V(a + n * 0.04, za + 0.18), V(b + n * 0.04, zb + 0.18)])
                face(uc, 'metal_blanc', [V(a - n * 0.04, za + 0.18), V(b - n * 0.04, zb + 0.18), V(b + n * 0.04, zb + 0.18), V(a + n * 0.04, za + 0.18)])
            prev = q
    # the slats across, every 0.45 m along the arch (0.12 wide, 0.04 thick)
    for x in np.arange(-SPAN / 2 + 0.6, SPAN / 2 - 0.3, 0.45):
        z = Z + arch_h(x) + 0.18
        p = c + t * x
        box(uc, 'metal_blanc', p, t, n, 0.12, PW_ + 0.6, z, z + 0.04)
    # the posts: three pairs, under the arch
    for x in (-4.6, 0.0, 4.6):
        for s_ in (-1, 1):
            p = c + t * x + n * s_ * PW_ / 2
            box(uc, 'metal_blanc', p, t, n, 0.12, 0.12, Z, Z + arch_h(x) + 0.05)
    # benches under it, along its middle
    for x in (-5.0, 0.0, 5.0):
        p = c + t * x
        box(uc, 'banc', p, t, n, 2.0, 0.6, Z + 0.02, Z + 0.47)
print('PERGOLAS', len(PERG), [round(x) for x in PERG])

# (benches along the oleander hedge, facing the land, every 25 m, not by the pergolas)
for u in np.arange(12.0, END - 2, 25.0):
    if in_gap(u, 3) or W(u) < 5 or any(abs(u - q) < 12 for q in PERG): continue
    t, n = tangent(u)
    box(u, 'banc', P(u, prom_end(u) - 0.55), t, n, 1.9, 0.55, Z + 0.02, Z + 0.46)

# --- export, chunk by chunk ------------------------------------------------------------------------------------------
total = 0
for k_ in sorted({k for k, _ in CH.bm}):
    objs = []
    for (k, key), bm in list(CH.bm.items()):
        if k != k_: continue
        me = bpy.data.meshes.new(f'cm{k}_{key}'); bm.to_mesh(me); bm.free()
        me.materials.append(M[key])
        o = bpy.data.objects.new(f'cm{k}_{key}', me); scene.collection.objects.link(o); objs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    path = os.path.join(out, f'chunk_{k_}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
    n_ = sum(len(o.data.polygons) for o in objs); total += n_
    print('CHUNK', k_, n_, 'faces', os.path.getsize(path) // 1000, 'kB')
    for o in objs: bpy.data.objects.remove(o)
print('CORNICHE MALL written', total, 'faces')

json.dump(props, open(os.path.join(out, 'palmiers.props.json'), 'w'))
polys = []
for u0 in np.arange(0, END, 10.0):
    u1 = min(END, u0 + 10.0)
    if in_gap((u0 + u1) / 2): continue
    ring = [P(u0, -0.1), P(u1, -0.1), P(u1, prom_end(u1) + SEA_HEDGE + 0.3), P(u0, prom_end(u0) + SEA_HEDGE + 0.3)]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
cuts = []
for u0 in np.arange(0, END, 10.0):
    u1 = min(END, u0 + 10.0)
    if in_gap((u0 + u1) / 2): continue
    ring = [P(u0, 0.05), P(u1, 0.05), P(u1, prom_end(u1) + SEA_HEDGE), P(u0, prom_end(u0) + SEA_HEDGE)]
    cuts.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
json.dump({'_doc': 'tools/build_corniche_mall.py: the corniche to the Aksal mall, its band (the map\'s buildings, trees and street props there gone; its ground and sidewalk cut out under it)',
           'replace': polys, 'noTrees': True, 'clearProps': polys, 'cut': cuts,
           'chunks': [f'chunk_{k}.glb' for k in sorted({k for k, _ in CH.bm})],
           # (for tools/build_dunes_mall.py: the band's sea edge every metre, from the curb's start to its end
           # [u, x, z, m from it to the sea], and the gaps in u)
           'sea_edge': [[round(float(u), 1), *[round(float(c), 2) for c in P(u, prom_end(u) + SEA_HEDGE)],
                         round(float(shore(u) - prom_end(u) - SEA_HEDGE), 1)] for u in np.arange(0, L, 1.0)],
           'gaps': GAPS, 'end': END}, open(os.path.join(out, 'zone.json'), 'w'), indent=1)
print('PROPS', len(props))
