"""Lays out the école Mohamed Ibn Abdellah on its block between boulevard
Sidi Mohammed Ben Abdellah and the street behind (west of the mosque
roundabout), with the pieces of tools/prepare_lycee_ibn_abdellah_kit.py
(the generated model of a part of the school, cut as it is):

- all around the block, on the sidewalks' inner edge (the user's map
  capture, the city tiles' sidewalks), the model's planters with their stone
  wall, shrubs and trees, one after the other as a fence;
- inside, the model's building repeated along the block, its long side
  along the boulevard; one of them, across the block, keeps its blue and
  pink stair at its end facing the boulevard (seen from the corniche).

The city tiles' buildings in the block are removed (replace zone). Writes
assets/lycee_ibn_abdellah/layout.json (items [kind, x, y, z, yaw], drawn by
src/kitLayout.js) and assets/lycee_ibn_abdellah/zone.json.

    python3 tools/build_lycee_ibn_abdellah.py
"""
import json, math, os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'lycee_ibn_abdellah')
SCALE = 40.0                       # as in the kit
FENCE_LEN = (0.258 + 0.5) * SCALE  # a planter's length (30.3 m)
BODY = (18.8, -0.5 * SCALE, 0.258 * SCALE)   # width, z0, z1 of a building with its planters
STAIRS_Z1 = 0.5 * SCALE            # the stair's far end
INSET = 0.3                        # fence's outer face from the sidewalk's edge

# Block outline: the sidewalks' inner edge (city tiles) inside the zone of the
# capture; north side along the boulevard, from the east end
BOULEVARD = [(-67.8, -159.0), (-79.5, -155.5), (-109.0, -147.5), (-122.2, -140.5), (-153.8, -115.0), (-182.5, -100.2),
             (-209.2, -82.5), (-234.0, -72.5), (-270.8, -47.0), (-290.0, -34.5), (-324.0, -11.8), (-376.0, 4.5)]
WEST = [(-376.0, 4.5), (-378.2, 25.2), (-373.0, 50.2)]
SOUTH = [(-373.0, 50.2), (-365.5, 48.2), (-261.0, -6.2), (-203.0, -29.5), (-168.2, -45.8), (-56.0, -98.2)]
EAST = [(-56.0, -98.2), (-59.2, -130.5), (-67.8, -159.0)]
SIDES = [BOULEVARD, WEST, SOUTH, EAST]
POLY = np.array([p for s in SIDES for p in s[:-1]])
# For the city's buildings: the outline as drawn on the capture, with the bump
# of the south side
ZONE = [(-67.8, -159.0), (-79.5, -155.5), (-109.0, -147.5), (-122.2, -140.5), (-153.8, -115.0), (-182.5, -100.2),
        (-209.2, -82.5), (-234.0, -72.5), (-270.8, -47.0), (-290.0, -34.5), (-324.0, -11.8), (-376.0, 4.5),
        (-378.2, 25.2), (-373.0, 50.2), (-365.5, 48.2), (-261.0, -6.2), (-253.2, -4.8), (-243.2, 2.8), (-238.0, 2.8),
        (-229.0, -11.8), (-212.0, -25.2), (-203.0, -29.5), (-191.8, -25.0), (-168.2, -45.8), (-66.0, -95.8),
        (-56.0, -98.2), (-59.2, -130.5)]


def inside(p, poly=POLY):
    x, z = p
    c = False
    for (x0, z0), (x1, z1) in zip(poly, np.roll(poly, -1, 0)):
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            c = not c
    return c


def yaw_of(d):
    """Yaw turning the piece's +z onto direction d (x, z)."""
    return math.atan2(d[0], d[1])


def at_chord(line, start, length):
    """Index and point on the polyline, from (segment i, point p), at straight
    distance `length`, or None past its end."""
    i, p = start
    for j in range(i, len(line) - 1):
        a, b = np.array(line[j], float), np.array(line[j + 1], float)
        if np.linalg.norm(b - p) < length: continue
        # |a + t (b - a) - p| = length, t in [0, 1]
        d = b - a; f = a - p
        A, B, C = d @ d, 2 * f @ d, f @ f - length ** 2
        t = (-B + math.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A)
        return j, a + d * max(t, 0)
    return None


items = []
# --- Fence: planters along each side, chords of one planter's length; the
# last one of a side ends at its corner (over the one before, a little in and up)
kinds = ['fence_a', 'fence_b']
for side in SIDES:
    line = [np.array(p, float) for p in side]
    segs, cur = [], (0, line[0])
    while True:
        nxt = at_chord(line, cur, FENCE_LEN)
        if nxt is None: break
        segs.append((cur[1], nxt[1], 0.0))
        cur = nxt
    if np.linalg.norm(line[-1] - cur[1]) > 2.0:
        end = line[-1]
        d = end - line[-2]; d /= np.linalg.norm(d)
        # back from the corner along the last segment (or a chord of the line)
        back = at_chord(line[::-1], (0, end), FENCE_LEN)
        segs.append((back[1] if back else end - d * FENCE_LEN, end, 1.0))
    for a, b, over in segs:
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        mid = (a + b) / 2
        if not inside(mid + n * 2): n = -n            # n: toward the inside
        # the planter's outer face is its -x side: turn it toward the outside
        yaw = yaw_of(d)
        outer = np.array([-math.cos(yaw), math.sin(yaw)])
        if outer @ n > 0: yaw += math.pi
        c = mid + n * (INSET + 0.05 * over)
        items.append([kinds[len(items) % 2], round(float(c[0]), 2), round(0.03 * over, 2), round(float(c[1]), 2), round(yaw, 4)])
n_fence = len(items)

# --- Buildings along the block's axis ------------------------------------------
A = np.array(BOULEVARD[-1]); B = np.array(BOULEVARD[0])
U = (B - A) / np.linalg.norm(B - A)
V = np.array([-U[1], U[0]])
if V @ np.array([0.0, 1.0]) < 0: V = -V           # V: away from the boulevard (south)
length = np.linalg.norm(B - A)


def span(u):
    """Inside range (v0, v1) of the block across the axis at u."""
    vs = [v for v in np.arange(-80, 80, 0.5) if inside(A + U * u + V * v)]
    return (min(vs), max(vs)) if vs else None


MARGIN = 6.0     # from the fence's line to a building's planters
GAP = 14.0       # between two buildings' gables
STAIRS_U = 268.0  # the copy with the stair, across the block (widest part)


def fits(u0, u1, v0, v1):
    for u in np.arange(u0, u1 + 0.1, 2.0):
        s = span(u)
        if s is None or s[0] > v0 - MARGIN or s[1] < v1 + MARGIN: return False
    return True


# The stair copy: across the block, its stair toward the boulevard
w = BODY[0] / 2
s = span(STAIRS_U)
v_mid = (s[0] + s[1]) / 2
# its length runs from z0 (south end) to the stair's end (north): center it
zc = (BODY[1] + STAIRS_Z1) / 2
center = A + U * STAIRS_U + V * (v_mid + zc)       # model origin: z = 0 is zc before the center
yaw = yaw_of(-V)
assert fits(STAIRS_U - w, STAIRS_U + w, v_mid - (STAIRS_Z1 - BODY[1]) / 2, v_mid + (STAIRS_Z1 - BODY[1]) / 2), span(STAIRS_U)
for kind in ('body', 'stairs'):
    items.append([kind, round(float(center[0]), 2), 0.0, round(float(center[1]), 2), round(yaw, 4)])
taken = [(STAIRS_U - w - GAP, STAIRS_U + w + GAP)]

# The others along the axis (their gables toward the block's ends)
L = BODY[2] - BODY[1]
u = 8.0
while u + L < length:
    u0, u1 = u, u + L
    if any(a < u1 and u0 < b for a, b in taken):
        u += 2.0; continue
    ok = None
    for v in sorted(np.arange(-60, 60, 1.0), key=abs):
        if fits(u0, u1, v - w, v + w): ok = v; break
    if ok is None:
        u += 2.0; continue
    # model z from BODY[1] to BODY[2] along U: origin at u0 - BODY[1]
    o = A + U * (u0 - BODY[1]) + V * ok
    items.append(['body', round(float(o[0]), 2), 0.0, round(float(o[1]), 2), round(yaw_of(U), 4)])
    u = u1 + GAP
print(n_fence, 'planters,', len(items) - n_fence, 'building pieces')

os.makedirs(OUT, exist_ok=True)
json.dump({'_doc': 'tools/build_lycee_ibn_abdellah.py', 'items': items}, open(os.path.join(OUT, 'layout.json'), 'w'))
zone = [[round(x, 1), round(z, 1)] for x, z in ZONE]
json.dump({'_doc': 'tools/build_lycee_ibn_abdellah.py: the school block', 'replace': [zone]},
          open(os.path.join(OUT, 'zone.json'), 'w'))
