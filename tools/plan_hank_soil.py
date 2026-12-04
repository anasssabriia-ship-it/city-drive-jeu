"""The waste grounds of El Hank (bare soil, tools/build_hank_courts.py) fitted
to the streets: the user's zones (drawn on the satellite views,
tools/reality/sources/ibno_hazm/west_map.png and fanzone_map.png, fitted to
the game) grown to the sidewalks' back edge and never beyond (the roads,
their sidewalks and the footways of tools/street_mask.py 'kinds':
assets/hank_mask.npz), the car parks inside them covered, the pitches and
courts left out; their corners rounded (arcs, not points); LA palms on the
sidewalks all around them, every ~9 m.

    python3 tools/plan_hank_soil.py <hank_mask.npz> <out.json>

Writes {zones: [[[x, z]...]...] (each a closed outline), palms: [[x, z]...]}.
"""
import sys, json, math
import numpy as np
from scipy import ndimage
from skimage import measure, draw

mask_path, out = sys.argv[1:3]
m = np.load(mask_path)
G, (X0, Z0) = m['grid'], m['origin']
H, W = G.shape
RES = 1.0                 # m a cell
GROW = 14.0               # m the user's zones are grown by, up to the sidewalks
ROUND = 7.0               # m: the corners' radius
GAP = 4.0                 # m left between two zones side by side (the path between the fan zones)
PALM_STEP = 9.0

ZONES = [
    [(-2168.6, -236.7), (-2130.7, -270.8), (-2026.2, -280.3), (-2026.1, -224.8), (-2005.4, -208.6), (-2073.1, -145.1)],
    [(-2066.1, -514.5), (-2037.6, -556.4), (-1871.2, -645.4), (-1828.8, -626.9), (-1840.0, -541.4), (-1818.0, -337.2), (-1943.4, -311.6), (-2042.2, -340.4)],
    [(-1822.8, -625.6), (-1685.5, -568.6), (-1691.5, -491.3), (-1655.1, -372.9), (-1797.8, -344.2), (-1814.0, -497.5)],
]
# the car park south-east of the fan zones (the user's green zone), fitted the same way
ZONES.append([(-1801.2, -337.3), (-1656.5, -365.4), (-1625.4, -274.7), (-1663.4, -249.6), (-1772.3, -268.7)])
KINDS = ['soil', 'concrete', 'concrete', 'parking']
# what the soil must leave out: the pitches' and courts' grounds (game rectangles: cx, cz, angle deg, length, width)
pitches = json.load(open('tools/hank_pitches.json'))
KEEP_OUT = [(p['center'][0], p['center'][1], p['angle'], p['size'][0] + 12, p['size'][1] + 12) for p in pitches]
KEEP_OUT += [(-2009.0, -272.0, 0, 22, 12), (-1983.0, -272.0, 0, 22, 12), (-2012.0, -241.0, 90, 34, 21), (-1991.0, -241.0, 90, 34, 21)]


def cells(poly):
    rr, cc = draw.polygon([(z - Z0) / RES for x, z in poly], [(x - X0) / RES for x, z in poly], (H, W))
    out_ = np.zeros((H, W), bool); out_[rr, cc] = True
    return out_


def rect(cx, cz, ang, L, Wd):
    a = math.radians(ang); u = (math.cos(a), math.sin(a)); v = (-u[1], u[0])
    return [(cx + u[0] * s * L / 2 + v[0] * t * Wd / 2, cz + u[1] * s * L / 2 + v[1] * t * Wd / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def disk(r):
    k = int(r / RES)
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return x * x + y * y <= k * k


road = G == 1
side = G == 2
foot = G == 4
# the sidewalks along the streets (not the ones inside the car parks: those are covered)
street_side = side & ndimage.binary_dilation(road, disk(6.0))
# every street, sidewalk, parking aisle and footway drawn on the map: the zones stop at them
forbidden = ndimage.binary_dilation(G > 0, disk(0.6))
for r in KEEP_OUT: forbidden |= cells(rect(*r))
# the car park covers the map's own parking aisles and their kerbs: only the
# street's curb sidewalk (right along the road) stays out
forbidden_park = forbidden

grown = []
for poly in ZONES:
    c = cells(poly)
    d = ndimage.distance_transform_edt(~c) * RES
    grown.append(d)
D = np.stack(grown)
near = D.argmin(0)
dmin = D.min(0)
second = np.sort(D, 0)[1]
zones_out, palms = [], []
def near_road(p, r=0.8):
    """A road (or a parking aisle) cell within r m of p: no palm there."""
    i, j = int((p[1] - Z0) / RES), int((p[0] - X0) / RES)
    k = int(math.ceil(r))
    win = G[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1]
    return bool(((win == 1) | (win == 3)).any())


def palms_along(pts, z):
    """LA palms on the street sidewalk outside the outline pts (of the zone z), every PALM_STEP m."""
    seg = [np.array(p) for p in pts] + [np.array(pts[0])]
    acc = 0.0
    for a, b in zip(seg, seg[1:]):
        L_ = np.linalg.norm(b - a)
        t = (b - a) / max(L_, 1e-6)
        s = (PALM_STEP - acc) % PALM_STEP
        while s < L_:
            p = a + t * s
            n_ = np.array([-t[1], t[0]])
            for sign in (1, -1):
                hit = None
                for dd in np.arange(0.5, 8.0, 0.5):
                    q = p + n_ * sign * dd
                    i, j = int((q[1] - Z0) / RES), int((q[0] - X0) / RES)
                    if not (0 <= i < H and 0 <= j < W) or z[i, j]: break
                    if G[i, j] == 2:
                        q2 = q + n_ * sign * 1.0          # well on the sidewalk: 1 m past its inner edge
                        i2, j2 = int((q2[1] - Z0) / RES), int((q2[0] - X0) / RES)
                        if 0 <= i2 < H and 0 <= j2 < W and street_side[i2, j2]: hit = q2
                        break
                if hit is not None and not near_road(hit): hit = hit
                elif hit is not None: hit = None
                if hit is not None:
                    if all(math.hypot(hit[0] - x_, hit[1] - z_) > PALM_STEP * 0.6 for x_, z_ in palms):
                        palms.append([round(float(hit[0]), 2), round(float(hit[1]), 2)])
                    break
            s += PALM_STEP
        acc = (acc + L_) % PALM_STEP


for k in range(len(ZONES)):
    park = KINDS[k] == 'parking'
    z = (near == k) & (dmin <= GROW) & ~forbidden
    z &= (second - dmin) > GAP                                          # a path between neighbours
    # rounded corners: opened (the points cut round), closed (the inner corners
    # filled round, never over a street, a sidewalk or a parking aisle)
    r = 2.0 if park else ROUND                                          # (the car park's stalls: narrow strips between its aisles)
    z = ndimage.binary_opening(z, disk(r))
    z = ndimage.binary_closing(z, disk(r * 0.6)) & ~forbidden
    z = ndimage.binary_opening(z, disk(1.5))
    lab, n = ndimage.label(z)
    total = 0
    for c in range(1, n + 1):
        zc = lab == c
        if zc.sum() < (60 if park else 400): continue
        conts = measure.find_contours(np.pad(zc, 1).astype(float), 0.5)
        if len(conts) > 1: print('SOIL zone', k, 'component with', len(conts) - 1, 'hole(s): its outline only')
        cont = measure.approximate_polygon(max(conts, key=len) - 1, tolerance=0.35)
        pts = [(round(X0 + (c_ + 0.5) * RES, 2), round(Z0 + (r_ + 0.5) * RES, 2)) for r_, c_ in cont[:-1]]
        zones_out.append({'kind': KINDS[k], 'outline': pts})
        total += int(zc.sum())
        if not park: palms_along(pts, zc)
    print('SOIL zone', k, KINDS[k], total, 'm2')
# --- The lawn: the rest of the block west of rue de Granville (the pitches,
# courts and track stand on it), up to the sidewalks and the soil, no gap -----
soil_all = np.zeros((H, W), bool)
for zo in zones_out: soil_all |= cells(zo['outline'])
street_only = ndimage.binary_dilation(G > 0, disk(0.6))           # (every drawn street, sidewalk, aisle, path)
free = ~street_only
lab, n = ndimage.label(free)
seed = lab[int((-215 - Z0) / RES), int((-1940 - X0) / RES)]
lawn = (lab == seed) & ~ndimage.binary_dilation(soil_all, disk(0.3))
# (and off the CFMHT's plot, tools/build_cfmht.py)
import os
if os.path.exists('tools/cfmht.json'): lawn &= ~ndimage.binary_dilation(cells(json.load(open('tools/cfmht.json'))['plot']), disk(0.5))
lawn = ndimage.binary_opening(lawn, disk(2.5))
lab2, n2 = ndimage.label(lawn)
lawn = lab2 == (1 + int(np.argmax(ndimage.sum(lawn, lab2, range(1, n2 + 1)))))
cont = max(measure.find_contours(np.pad(lawn, 1).astype(float), 0.5), key=len) - 1
cont = measure.approximate_polygon(cont, tolerance=0.35)
lawns = [[(round(X0 + (c_ + 0.5) * RES, 2), round(Z0 + (r_ + 0.5) * RES, 2)) for r_, c_ in cont[:-1]]]
print('SOIL lawn', len(lawns[0]), 'points', int(lawn.sum()), 'm2')
json.dump({'_doc': 'tools/plan_hank_soil.py: the waste grounds (outlines, game x z), the palms around them, the lawn beside them',
           'zones': zones_out, 'palms': palms, 'lawns': lawns}, open(out, 'w'))
print('SOIL written', out, len(zones_out), 'zones', len(palms), 'palms')
