"""Builds the underpass (trémie) of boulevard Zerktouni in front of the
Mövenpick hotel: the two central lanes go down in a cutting, under a side
street, along an open stretch, under the boulevard Hassan II crossing, and
up again; the side lanes stay at street level. Look from a video of the
boulevard: dark asphalt with a double center line, concrete retaining walls,
a curb painted yellow and a beige concrete balustrade (posts and two rails)
along the open parts, a lit ceiling under the crossings.

Path and covered parts from OpenStreetMap (ways tagged cutting / tunnel),
moved onto the game's boulevard (+27 m x, -13 m z: the city map is a little
off there). Writes the model (game coordinates, placed as a landmark) and a
JSON for the game: path, floor height along it, open parts to cut out of the
city ground (convex quads), half width.

Usage: blender -b --python tools/build_underpass.py -- <out.glb> <out.json> [<config.json>]

A config (another underpass) overrides: path, covered, depth, ramps
([start, end] m, 0: no ramp), half, lanes (lane line offsets), divider
(central barrier), oculus ({at: m along the path, radius}: a round light well
through the covered part, open to the sky), end_wall (the tunnel ends in a
dark wall where the model stops), name; oculi (several wells), yellow
(sodium light: yellow lamps, warm-lit covered parts), road_texture (the
floor in the city's asphalt), arches (an arched portal at each end of the
covered parts), traffic (false: the city's traffic stays on the streets
above).
"""
import bpy, bmesh, sys, os, math, json, tempfile
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
out_glb, out_json = args[:2]
CONF = json.load(open(args[2])) if len(args) > 2 else {}
tmp = tempfile.mkdtemp()

PATH = [[527.1, 2224.3], [569.5, 2253.4], [576.3, 2257.3], [583.6, 2260.8], [592.2, 2264.9], [600.8, 2268.4],
        [609.3, 2271.6], [618.1, 2274.8], [626.8, 2277.3], [636.0, 2279.7], [731.8, 2297.9], [760.4, 2303.5],
        [831.7, 2317.7], [882.1, 2327.3], [950.6, 2341.9], [1077.9, 2366.8], [1151.3, 2380.7]]
COVERED = [(221.0, 250.0), (374.0, 444.0)]   # m along the path (OSM tunnel parts)
DEPTH = 6.0          # floor below the street (5 m clear under the crossings)
RAMP = 150.0         # m of ramp at each end
HALF = 4.5           # half width between the walls (2 lanes + shoulders)
RAMPS = (RAMP, RAMP)
LANES = (-3.75, 3.75)  # edge lines
DIVIDER = False
OCULUS = None
END_WALL = False
NAME = 'underpass'
if CONF:
    PATH, COVERED, DEPTH = CONF['path'], [tuple(c) for c in CONF['covered']], CONF['depth']
    RAMPS, HALF, LANES = tuple(CONF['ramps']), CONF['half'], tuple(CONF['lanes'])
    DIVIDER, OCULUS, END_WALL = CONF.get('divider', False), CONF.get('oculus'), CONF.get('end_wall', False)
    NAME = CONF.get('name', NAME)
OCULI = CONF.get('oculi', [OCULUS] if OCULUS else [])
YELLOW = CONF.get('yellow', False)
ARCHES = CONF.get('arches', False)
WALL = 0.5           # wall / curb thickness
CURB_H = 0.25        # curb on the walls, above the street
CEILING = -1.0       # underside of the crossings
STREET = 0.04        # street surface
STEP = 1.0           # m between cross sections

# --- Path: resampled, smoothed ---------------------------------------------------------------
P = np.array(PATH, float)
for _ in range(3):  # Chaikin, ends kept
    Q = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
    Q.append(P[-1])
    P = np.array(Q)
seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
cum = np.concatenate([[0], np.cumsum(seg)])
L = cum[-1]
S = np.linspace(0, L, int(L / STEP) + 1)
C = np.stack([np.interp(S, cum, P[:, 0]), np.interp(S, cum, P[:, 1])], 1)
T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
N = np.stack([-T[:, 1], T[:, 0]], 1)   # left of the direction of travel (x, z)
# The OSM lengths are along the raw path: scale the covered parts to the smoothed one
raw = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(PATH), axis=0), axis=1))])
k = L / raw[-1]
covered = [(a * k, b * k) for a, b in COVERED]
oculi = [(C[int(np.argmin(np.abs(S - o['at'] * k)))], o['radius']) for o in OCULI]


def in_oculus(p):
    return any(np.linalg.norm(np.asarray(p) - c) < r for c, r in oculi)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def floor_at(s):
    a = smooth(s / RAMPS[0]) if RAMPS[0] else 1.0
    b = smooth((L - s) / RAMPS[1]) if RAMPS[1] else 1.0
    return -DEPTH * min(a, b)


def is_covered(s):
    return any(a <= s <= b for a, b in covered)


F = np.array([floor_at(s) for s in S])
print(f'path {L:.0f} m, covered {[(round(a), round(b)) for a, b in covered]}')

# --- Materials ------------------------------------------------------------------------------
rng = np.random.default_rng(3)


def image(name, rgb, alpha=None):
    h, w = rgb.shape[:2]
    a = np.ones((h, w, 1)) if alpha is None else alpha[..., None]
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    img.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), a], 2).astype(np.float32).ravel())
    path = os.path.join(tmp, name + '.jpg')
    img.filepath_raw = path; img.file_format = 'JPEG'; img.save()
    return bpy.data.images.load(path)


def material(name, color=None, tex=None, rough=0.85, metal=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    if tex is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = tex
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = 4.0
    return m


def blur(a, r):
    for axis in (0, 1):
        a = sum(np.roll(a, d, axis) for d in range(-r, r + 1)) / (2 * r + 1)
    return a


# Fresh dark asphalt, 4 m tile
n = blur(rng.random((512, 512)), 1) * 0.6 + blur(rng.random((512, 512)), 6) * 0.4
asphalt = np.stack([0.13 + 0.06 * n] * 3, 2) * np.array([1.0, 0.96, 0.90])   # warm: the sky light is blue
M_ASPHALT = material('underpass_asphalt', tex=image('underpass_asphalt', asphalt), rough=0.9)
WARM = np.array([1.0, 0.82, 0.50]) if YELLOW else np.ones(3)      # sodium light in the covered parts
if CONF.get('road_texture'):
    road = bpy.data.images.load(os.path.abspath(CONF['road_texture']))
    rp = np.array(road.pixels[:], np.float32).reshape(road.size[1], road.size[0], 4)[:, :, :3]
    M_ASPHALT = material('underpass_road', tex=road, rough=0.85)
    M_ASPHALT_IN = material('underpass_road_lit', tex=image('underpass_road_lit', rp * WARM * 0.8), rough=0.85)
else:
    M_ASPHALT_IN = material('underpass_asphalt_lit', tex=image('underpass_asphalt_lit', asphalt * WARM), rough=0.9)
# Retaining wall: light concrete, panel joints every 2.5 m (tile 5 m x 5 m)
n = blur(rng.random((512, 512)), 2) * 0.5 + blur(rng.random((512, 512)), 12) * 0.5
wall = np.stack([0.40 + 0.08 * n] * 3, 2) * np.array([1.0, 0.98, 0.94])
xs = np.arange(512)
wall[:, (xs % 256) < 3] *= 0.6
wall[(xs % 512) < 3, :] *= 0.75
M_WALL = material('underpass_wall', tex=image('underpass_wall', wall), rough=0.95)
# Under the crossings: darker (no sky light reaches there)
M_TUNNEL = material('underpass_tunnel_wall', tex=image('underpass_tunnel_wall', wall * (0.75 * WARM if YELLOW else 0.45)), rough=0.95)
M_CEIL = material('underpass_ceiling', color=tuple(np.array((0.16, 0.16, 0.16)) * (1.6 * WARM if YELLOW else 1)), rough=0.95)
M_PORTAL = material('underpass_portal', color=(0.78, 0.74, 0.66), rough=0.8)
M_BEIGE = material('underpass_balustrade', color=(0.74, 0.66, 0.50), rough=0.7)
M_YELLOW = material('underpass_curb_paint', color=(0.90, 0.72, 0.10), rough=0.6)
M_LINE = material('underpass_marking', color=(0.92, 0.92, 0.90), rough=0.7)
M_LAMP = material('underpass_lamp', color=(1, 0.8, 0.4) if YELLOW else (1, 1, 1), emit=(1.0, 0.72, 0.25) if YELLOW else (1.0, 0.95, 0.85))

# --- Geometry builders ----------------------------------------------------------------------
verts, faces, mats, uvs = [], [], [], []
MATS = [M_ASPHALT, M_WALL, M_CEIL, M_BEIGE, M_YELLOW, M_LINE, M_LAMP, M_TUNNEL, M_ASPHALT_IN, M_PORTAL]


def B(x, z, y):
    """Game (x, y up, z south) -> Blender (x, -z, y)."""
    return (float(x), float(-z), float(y))


def quad(p, mat, uv=None):
    i = len(verts)
    verts.extend(p)
    faces.append((i, i + 1, i + 2, i + 3))
    mats.append(MATS.index(mat))
    uvs.append(uv or [(0, 0), (1, 0), (1, 1), (0, 1)])


def point(i, off):
    return C[i] + N[i] * off


def strip(i0, i1, off_a, off_b, ya, yb, mat, u_scale=4.0, v_from_y=False):
    """Band along the path between sections i0..i1: from lateral offset a at
    height ya(i) to offset b at height yb(i) (functions of the section)."""
    for i in range(i0, i1):
        j = i + 1
        pa0, pb0, pa1, pb1 = point(i, off_a), point(i, off_b), point(j, off_a), point(j, off_b)
        if v_from_y:
            uv = [(S[i] / u_scale, ya(i) / u_scale), (S[i] / u_scale, yb(i) / u_scale),
                  (S[j] / u_scale, yb(j) / u_scale), (S[j] / u_scale, ya(j) / u_scale)]
        else:
            uv = [(off_a / u_scale, S[i] / u_scale), (off_b / u_scale, S[i] / u_scale),
                  (off_b / u_scale, S[j] / u_scale), (off_a / u_scale, S[j] / u_scale)]
        quad([B(*pa0, ya(i)), B(*pb0, yb(i)), B(*pb1, yb(j)), B(*pa1, ya(j))], mat, uv)


def box(center, d, w, h, y0, mat):
    """Box at center (x, z) aligned with direction d (unit, x z), length w
    along d, depth along the normal, height h from y0."""
    c = np.array(center); d = np.array(d); nrm = np.array([-d[1], d[0]])
    corners = [c + d * sx * w / 2 + nrm * sz * h[1] / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lo, hi = y0, y0 + h[0]
    bot = [B(*p, lo) for p in corners]
    top = [B(*p, hi) for p in corners]
    quad([top[0], top[1], top[2], top[3]], mat)
    for a in range(4):
        b = (a + 1) % 4
        quad([bot[a], bot[b], top[b], top[a]], mat)


n_sec = len(S)
open_ranges = []
start = None
for i in range(n_sec):
    if not is_covered(S[i]) and start is None: start = i
    if (is_covered(S[i]) or i == n_sec - 1) and start is not None:
        open_ranges.append((start, i)); start = None
cov_ranges = []
start = None
for i in range(n_sec):
    if is_covered(S[i]) and start is None: start = i
    if (not is_covered(S[i]) or i == n_sec - 1) and start is not None:
        cov_ranges.append((max(0, start - 1), i)); start = None

floor = lambda i: F[i]
# Floor and markings (the city's road texture: along the path, a band per half)
for i in range(n_sec - 1):
    mat = M_ASPHALT_IN if is_covered(S[i]) else M_ASPHALT
    if CONF.get('road_texture'):
        for a, b in ((-HALF, 0.0), (0.0, HALF)):
            j = i + 1
            uv = [(S[i] / 16.2, 0 if a < 0 else 1), (S[i] / 16.2, 1 if a < 0 else 0), (S[j] / 16.2, 1 if a < 0 else 0), (S[j] / 16.2, 0 if a < 0 else 1)]
            quad([B(*point(i, a), F[i]), B(*point(i, b), F[i]), B(*point(j, b), F[j]), B(*point(j, a), F[j])], mat, uv)
    else:
        strip(i, i + 1, -HALF, HALF, floor, floor, mat, 4.0)
lift = lambda i: F[i] + 0.012
for off in LANES:
    strip(0, n_sec - 1, off - 0.075, off + 0.075, lift, lift, M_LINE)
if DIVIDER:
    # central concrete barrier (New Jersey profile, simplified), lane lines beside it
    for i in range(0, n_sec - 1):
        for (oa, ya), (ob, yb) in (((-0.3, 0.0), (-0.12, 0.85)), ((-0.12, 0.85), (0.12, 0.85)), ((0.12, 0.85), (0.3, 0.0))):
            j = i + 1
            q = [B(*point(i, oa), F[i] + ya), B(*point(i, ob), F[i] + yb), B(*point(j, ob), F[j] + yb), B(*point(j, oa), F[j] + ya)]
            quad(q[::-1], M_WALL)
    for off in CONF.get('dashes', (-1.6, 1.6)):   # dashed lines between the two lanes of each way
        for i in range(0, n_sec - 1, 6):
            strip(i, min(i + 3, n_sec - 1), off - 0.06, off + 0.06, lift, lift, M_LINE)
else:
    for off in (-0.12, 0.12):
        strip(0, n_sec - 1, off - 0.06, off + 0.06, lift, lift, M_LINE)
# Walls (inner faces) up to the curb (open) or the ceiling (covered)
top = lambda i: CEILING if is_covered(S[i]) else STREET + CURB_H
for side in (-1, 1):
    a, b = (HALF, HALF) if side > 0 else (-HALF, -HALF)
    for i0, i1 in [(0, n_sec - 1)]:
        for i in range(i0, i1):
            j = i + 1
            pi, pj = point(i, side * HALF), point(j, side * HALF)
            ti, tj = top(i), top(j)
            q = [B(*pi, F[i]), B(*pj, F[j]), B(*pj, tj), B(*pi, ti)]
            if side > 0: q = [q[1], q[0], q[3], q[2]]
            uv = [(S[i] / 5, F[i] / 5), (S[j] / 5, F[j] / 5), (S[j] / 5, tj / 5), (S[i] / 5, ti / 5)]
            if side > 0: uv = [uv[1], uv[0], uv[3], uv[2]]
            quad(q, M_TUNNEL if is_covered(S[i]) and is_covered(S[j]) else M_WALL, uv)
# Curbs on the walls along the open parts: top, and the street side painted yellow
curb_top = lambda i: STREET + CURB_H
street = lambda i: STREET - 0.05
for i0, i1 in open_ranges:
    for side in (-1, 1):
        inner, outer = side * HALF, side * (HALF + WALL)
        if side > 0: strip(i0, i1, inner, outer, curb_top, curb_top, M_WALL, 5.0)
        else: strip(i0, i1, outer, inner, curb_top, curb_top, M_WALL, 5.0)
        # street side, facing out
        for i in range(i0, i1):
            j = i + 1
            pi, pj = point(i, outer), point(j, outer)
            q = [B(*pi, street(i)), B(*pj, street(j)), B(*pj, curb_top(j)), B(*pi, curb_top(i))]
            if side < 0: q = [q[1], q[0], q[3], q[2]]
            quad(q, M_YELLOW)
# Ceilings, lamps and portal beams under the crossings
for i0, i1 in cov_ranges:
    ceil = lambda i: CEILING
    for i in range(i0, i1):
        if in_oculus(C[i]) or in_oculus(C[i + 1]): continue     # open to the sky there
        strip(i, i + 1, HALF, -HALF, ceil, ceil, M_CEIL, 5.0)
    for i in range(i0 + 3, i1 - 2, 6):
        if in_oculus(C[i]): continue
        for off in ((-HALF + 1.5, HALF - 1.5) if DIVIDER else (0,)):
            box(point(i, off), T[i], 1.2, (0.06, 0.25), CEILING - 0.06, M_LAMP)
    ends = ((i0, -1), (i1, 1))
    if END_WALL and i1 == n_sec - 1:
        # the tunnel goes on: a dark wall where the model stops
        a, b = point(i1, -HALF - WALL), point(i1, HALF + WALL)
        quad([B(*b, F[i1]), B(*a, F[i1]), B(*a, CEILING), B(*b, CEILING)], M_CEIL)
        ends = ((i0, -1),)
    for i, facing in ends:
        a, b = point(i, -HALF - WALL), point(i, HALF + WALL)
        q = [B(*a, CEILING), B(*b, CEILING), B(*b, STREET + 0.01), B(*a, STREET + 0.01)]
        if facing > 0: q = [q[1], q[0], q[3], q[2]]
        quad(q, M_WALL)
        if ARCHES:
            # arched portal: a concrete face 0.5 m out from the tunnel's end,
            # its opening square up to 2.2 m under the ceiling, then an arch
            out = facing * 0.5                                   # toward the open cutting
            spring, top = F[i] + 2.6, CEILING - 0.15
            n_arc = 16
            arc = [(-HALF + 0.2 + (2 * HALF - 0.4) * (0.5 - 0.5 * math.cos(math.pi * t / n_arc)),
                    spring + (top - spring) * math.sin(math.pi * t / n_arc)) for t in range(n_arc + 1)]
            base = C[i] + T[i] * out
            P2 = lambda off, y: B(*(base + N[i] * off), y)
            # the face: between the opening's outline and the top edge (street level + 0.4)
            top_y = STREET + 0.4
            outline = [(-HALF - WALL, F[i]), (-HALF + 0.2, F[i]), (-HALF + 0.2, spring)] + arc[1:-1] + [(HALF - 0.2, spring), (HALF - 0.2, F[i]), (HALF + WALL, F[i])]
            for (o0, y0), (o1, y1) in zip(outline, outline[1:]):
                q = [P2(o0, y0), P2(o1, y1), P2(o1, top_y), P2(o0, top_y)]
                quad(q, M_PORTAL); quad(q[::-1], M_PORTAL)        # both faces (seen from the cutting and from above)
            # the arch's soffit, back to the tunnel's end
            for (o0, y0), (o1, y1) in zip(arc, arc[1:]):
                q = [P2(o0, y0), P2(o1, y1), B(*(C[i] + N[i] * o1), y1), B(*(C[i] + N[i] * o0), y0)]
                quad(q, M_PORTAL); quad(q[::-1], M_PORTAL)
            # a cornice on top
            box(C[i] + T[i] * out, N[i], 2 * (HALF + WALL) + 0.6, (0.35, 0.9), top_y, M_PORTAL)
            # the hood: the roof goes on over the ramp in a half circle (as on
            # the aerial views), a white fascia and rim along its curved edge
            R = HALF + WALL
            n_h = 24
            ring = [C[i] + N[i] * (R * math.cos(math.pi * t / n_h)) + T[i] * (facing * R * math.sin(math.pi * t / n_h)) for t in range(n_h + 1)]
            for p0, p1 in zip(ring, ring[1:]):
                c0 = C[i]
                quad([B(*c0, STREET + 0.03), B(*p0, STREET + 0.03), B(*p1, STREET + 0.03), B(*c0, STREET + 0.03)][::(1 if facing > 0 else -1)], M_WALL)
                quad([B(*c0, CEILING), B(*p0, CEILING), B(*p1, CEILING), B(*c0, CEILING)][::(-1 if facing > 0 else 1)], M_CEIL)
                f = [B(*p0, CEILING - 0.6), B(*p1, CEILING - 0.6), B(*p1, STREET + 0.5), B(*p0, STREET + 0.5)]
                quad(f, M_PORTAL); quad(f[::-1], M_PORTAL)
                q0, q1 = C[i] + (p0 - C[i]) * (R - 0.45) / R, C[i] + (p1 - C[i]) * (R - 0.45) / R
                quad([B(*p0, STREET + 0.5), B(*p1, STREET + 0.5), B(*q1, STREET + 0.5), B(*q0, STREET + 0.5)][::(1 if facing > 0 else -1)], M_PORTAL)
                quad([B(*q0, STREET + 0.03), B(*q1, STREET + 0.03), B(*q1, STREET + 0.5), B(*q0, STREET + 0.5)][::(-1 if facing > 0 else 1)], M_PORTAL)
# Balustrade on the curbs (open parts, not on the first and last meters)
for i0, i1 in open_ranges:
    lo = max(i0, 8) if i0 == 0 else i0 + 1
    hi = min(i1, n_sec - 9) if i1 == n_sec - 1 else i1 - 1
    for side in (-1, 1):
        off = side * (HALF + WALL / 2)
        for i in range(lo, hi + 1, 2):
            box(point(i, off), T[i], 0.16, (1.05, 0.22), STREET + CURB_H, M_BEIGE)
        for i in range(lo, hi, 2):
            j = min(i + 2, hi)
            c = (point(i, off) + point(j, off)) / 2
            d = point(j, off) - point(i, off); ln = np.linalg.norm(d)
            if ln < 0.1: continue
            for y in (0.55, 1.12):
                box(c, d / ln, ln, (0.1, 0.12), STREET + CURB_H + y, M_BEIGE)

# The light well: a round concrete shaft from the tunnel's ceiling up to the
# ground, a curb around it at the top
for (cx, cz), r in oculi:
    n_seg = 48
    for k2 in range(n_seg):
        a0, a1 = 2 * math.pi * k2 / n_seg, 2 * math.pi * (k2 + 1) / n_seg
        p0 = (cx + r * math.cos(a0), cz + r * math.sin(a0)); p1 = (cx + r * math.cos(a1), cz + r * math.sin(a1))
        q0 = (cx + (r + 0.5) * math.cos(a0), cz + (r + 0.5) * math.sin(a0)); q1 = (cx + (r + 0.5) * math.cos(a1), cz + (r + 0.5) * math.sin(a1))
        quad([B(*p1, CEILING), B(*p0, CEILING), B(*p0, STREET + 0.35), B(*p1, STREET + 0.35)], M_WALL,
             [(a1 * r / 5, CEILING / 5), (a0 * r / 5, CEILING / 5), (a0 * r / 5, 0.07), (a1 * r / 5, 0.07)])   # inner face
        quad([B(*p0, STREET + 0.35), B(*q0, STREET + 0.35), B(*q1, STREET + 0.35), B(*p1, STREET + 0.35)], M_WALL)  # rim top
        quad([B(*q0, STREET - 0.05), B(*q1, STREET - 0.05), B(*q1, STREET + 0.35), B(*q0, STREET + 0.35)], M_WALL)  # rim outside

me = bpy.data.meshes.new('underpass')
me.from_pydata(verts, [], faces)
for m in MATS: me.materials.append(m)
for f, mi in zip(me.polygons, mats): f.material_index = mi
layer = me.uv_layers.new()
for f, uv in zip(me.polygons, uvs):
    for li, (u, v) in zip(f.loop_indices, uv): layer.data[li].uv = (u, v)
o = bpy.data.objects.new(NAME, me)
bpy.context.scene.collection.objects.link(o)
print('faces', len(faces))
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out_glb, export_format='GLB', export_yup=True, use_selection=True)

# --- Data for the game ---------------------------------------------------------------------------
cut = []
for i0, i1 in open_ranges:
    for i in range(i0, i1):
        j = i + 1
        w = HALF + WALL - 0.05
        # one convex quad per section (slightly overlapping the next)
        q = [point(i, -w) - T[i] * 0.02, point(j, -w) + T[j] * 0.02, point(j, w) + T[j] * 0.02, point(i, w) - T[i] * 0.02]
        cut.append([[round(float(x), 2), round(float(z), 2)] for x, z in q])
for (cx, cz), r in oculi:
    cut.append([[round(cx + (r - 0.02) * math.cos(2 * math.pi * k2 / 48), 2), round(cz + (r - 0.02) * math.sin(2 * math.pi * k2 / 48), 2)] for k2 in range(48)])
json.dump({
    'path': [[round(float(x), 2), round(float(z), 2)] for x, z in C[::2]],
    'floor': [round(float(f), 3) for f in F[::2]],
    'step': STEP * 2,
    'half': HALF,
    'traffic': CONF.get('traffic', True),
    'cut': cut,
    'bounds': [float(C[:, 0].min() - 12), float(C[:, 0].max() + 12), float(C[:, 1].min() - 12), float(C[:, 1].max() + 12)],
}, open(out_json, 'w'))
print('written', out_glb, out_json, len(cut), 'cut quads')
