"""The seafront garden north of the annexe of the Préfecture Casa-Anfa (El
Hank), after the user's satellite view (tools/reality/sources/hank_garden/
map.png, marked: red the garden, yellow the stepped seats, blue the public
toilets, pink a car park, green a playground; 0.458 m a pixel): its plan in
game coordinates, laid along the map's service road west of it.

Positions are measured in a frame along the road: u meters north along it
from the garden's south end, v meters east of its east sidewalk's edge (the
satellite view's road and the game's differ by a few meters: the plan keeps
the satellite's distances from the road). The game's land there is a narrow
strip: the coast is moved out to the satellite view's (v = 80 m), the rocks
of the sea wall beyond. Nothing goes on the road or its sidewalk (the street
mask assets/hank_garden_mask.npz, tools/street_mask.py, with a margin), nor
on the annexe's grounds (tools/build_annexe_casaanfa.py).

    python3 tools/plan_hank_garden.py [preview.png]

Writes tools/hank_garden.json (polygons [[x, z], ...] and props, game
coordinates), read by tools/build_hank_garden.py.
"""
import sys, json, math
import numpy as np
import cv2

# --- The frame along the road ---------------------------------------------------------------
O = np.array([-1670.0, -569.0])                     # the east sidewalk's edge, at the garden's south end
D = np.array([0.24, -1.0]); D /= np.linalg.norm(D)   # north along the road
N = np.array([-D[1], D[0]])                          # east (toward the sea)
if N[0] < 0: N = -N


def P(u, v):
    return O + u * D + v * N


def UV(p):
    r = np.asarray(p) - O
    return float(r @ D), float(r @ N)


def poly(pts):
    return [[round(float(x), 2), round(float(z), 2)] for x, z in (P(u, v) for u, v in pts)]


# --- The annexe's grounds (its plot, tools/build_annexe_casaanfa.py) ------------------------
ANNEXE = json.load(open('assets/annexe_casaanfa.json'))['replace'][0]

# --- The elements, (u, v) from the satellite view ---------------------------------------------
SHORE_V = 80.0
# the coast: along the promenade, then round the car park's north end back to the map's coast
SHORE = [(-24, SHORE_V), (225, SHORE_V), (238, 74), (250, 58), (259, 36), (265, 12), (268, -12)]
# the garden (red): from the annexe's grounds north to the toilets' square; its east side
# along the promenade, then the stepped seats (yellow) slanting out to the north-east
STEPS_A, STEPS_B = (82.0, 40.0), (133.0, 57.0)        # the seats' top edge (the garden's side), south to north
GARDEN = [(17.5, 40.0), STEPS_A, STEPS_B, (140.0, 57.0), (140.0, 1.5), (0.0, 1.5)]
# the toilets (blue): beside the seats' north end wall, on the garden's side, their front
# in line with the wall's graffiti face (the user's picture: the wall | the toilets)
_T = np.subtract(STEPS_B, STEPS_A) / np.linalg.norm(np.subtract(STEPS_B, STEPS_A))
_S = np.array([-_T[1], _T[0]])                         # across the seats, toward the sea
TOILETS = {'width': 12.0, 'depth': 6.0}
TOILETS['center'] = tuple(np.array(STEPS_B) + _T * (0.3 - TOILETS['depth'] / 2) + _S * -(3.0 + 7.0 + 0.05 + TOILETS['width'] / 2))   # (the seats' top 3 m + bank 7 m)
TOILET_RECT = [tuple(np.array(TOILETS['center']) + _T * a * (TOILETS['depth'] / 2 + 3) + _S * b * (TOILETS['width'] / 2 + 2))
               for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
PARKING = [(152.0, 1.5), (228.0, 1.5), (228.0, 18.0), (152.0, 18.0)]            # two rows of stalls and their lane (16 m)
PLAYGROUND = [(155.0, 28.0), (203.0, 28.0), (206.0, 40.0), (203.0, 55.0), (158.0, 55.0), (154.0, 42.0)]

# --- Rasters (0.5 m) for the checks -----------------------------------------------------------
M = np.load('assets/hank_garden_mask.npz')
grid, (mx0, mz0) = M['grid'], M['origin']
RES = 0.5
X0, Z0 = mx0, mz0
H, W = grid.shape[0] * 2, grid.shape[1] * 2


def raster(polys):
    img = np.zeros((H, W), np.uint8)
    for p in polys:
        pts = np.array([[(x - X0) / RES, (z - Z0) / RES] for x, z in p], np.int32)
        cv2.fillPoly(img, [pts], 1)
    return img.astype(bool)


# (roads, sidewalks, service roads and car parks; the map's footways there are the promenade's)
street = cv2.resize(((grid >= 1) & (grid <= 3)).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
# (the land: up to the roads' edge, and on under the sidewalks' edge by 1 m: they stand
# 5 cm over it and hide it, no gap is left between them and it)
g2_ = cv2.resize(grid, (W, H), interpolation=cv2.INTER_NEAREST)
side_ = cv2.erode((g2_ == 2).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
street_edge = ((g2_ == 1) | (g2_ == 3)) | side_
street = cv2.dilate(street, np.ones((3, 3), np.uint8)).astype(bool)      # 0.5 m margin (the parts on the land)
annexe = cv2.dilate(raster([ANNEXE]).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)

# the land: between the road (west, generous: the street mask cuts it) and the new coast
west = [(268, -12), (268, -30), (-24, -30)]
land_uv = SHORE + west
land = raster([poly(land_uv)]) & ~street_edge & ~annexe
# (the part east of the road, one piece)
n, lab = cv2.connectedComponents(land.astype(np.uint8))
seed = P(120, 40); sx, sz = int((seed[0] - X0) / RES), int((seed[1] - Z0) / RES)
land = lab == lab[sz, sx]


def outline(mask, eps=0.6):
    """The largest piece of a raster, as a polygon (game x, z)."""
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), eps, True)[:, 0, :]
    return [[round(float(X0 + (x + 0.5) * RES), 2), round(float(Z0 + (y + 0.5) * RES), 2)] for x, y in c]


def clipped(pts):
    """A part's (u, v) outline, cut back from the street and the annexe's grounds."""
    # (a cell further off, the steps of the raster smoothed away)
    m = raster([poly(pts)]) & ~street & ~annexe
    return outline(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)), 1.6)


LAND = outline(land, 0.8)


def rounded_part(pts, r):
    """A part's outline (as clipped) with its corners rounded to r m arcs."""
    m = (raster([poly(pts)]) & ~street & ~annexe).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * r / RES) + 1, int(2 * r / RES) + 1))
    m = cv2.morphologyEx(cv2.erode(m, np.ones((5, 5), np.uint8)), cv2.MORPH_OPEN, k)
    pts = [np.array(q) for q in outline(m, 1.2)]
    for _ in range(3):                                   # (its outline smoothed: Chaikin's cuts, closed)
        pts = [q for a, b in zip(pts, pts[1:] + pts[:1]) for q in (a * 0.75 + b * 0.25, a * 0.25 + b * 0.75)]
    return [[round(float(x), 2), round(float(z), 2)] for x, z in pts]

out = {
    '_doc': 'tools/plan_hank_garden.py: the seafront garden north of the annexe Casa-Anfa (game x, z)',
    'frame': {'origin': O.tolist(), 'north': D.tolist(), 'east': N.tolist()},
    'land': LAND,
    'shore': poly(SHORE),
    'garden': clipped(GARDEN),
    'steps': poly([STEPS_A, STEPS_B]),
    'toilets': {'center': poly([TOILETS['center']])[0], 'width': TOILETS['width'], 'depth': TOILETS['depth'],
                'front': [round(float(v), 4) for v in (_T[0] * D + _T[1] * N)]},
    'parking': clipped(PARKING),
    'playground': rounded_part(PLAYGROUND, 5.0),
}

# --- Checks: every part on the land, off the street and the annexe ----------------------------
land_r = raster([LAND])
for key in ('garden', 'parking', 'playground'):
    r = raster([out[key]])
    bad = int((cv2.erode(r.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (street | annexe)).sum())   # (outline rounding: one cell)
    print(f'{key}: {r.sum() * RES * RES:.0f} m2, on the street / annexe: {bad} cells')
    assert bad == 0, key

# --- Props: palms along the promenade, trees and palms in the garden, lamps -------------------
rng = np.random.default_rng(7)
props = []
ok = lambda p: land_r[int((p[1] - Z0) / RES), int((p[0] - X0) / RES)] and not street[int((p[1] - Z0) / RES), int((p[0] - X0) / RES)]
for u in np.arange(-16, 226, 9.0):
    p = P(u, 73.0)
    if ok(p): props.append(['palm_tall_free' if int(u) % 2 else 'palm_free', round(p[0], 2), 0.0, round(p[1], 2), 0.0])
for u in np.arange(-10, 226, 27.0):
    p = P(u, 69.0)
    if ok(p): props.append(['streetlight_free', round(p[0], 2), 0.0, round(p[1], 2), float(math.atan2(-N[0], -N[1]))])
garden_r = raster([out['garden']])
steps_band = raster([poly([(STEPS_A[0] - 3, STEPS_A[1] - 9), (STEPS_B[0] + 2, STEPS_B[1] - 9), (STEPS_B[0] + 2, STEPS_B[1] + 1), (STEPS_A[0] - 3, STEPS_A[1] + 1)])])
toil = raster([poly(TOILET_RECT)])
paths = []   # the garden's walks: (u, v) polylines, 2.4 m wide
WALKS = [[(1, 30), (30, 24), (60, 18), (95, 22), (125, 34), (140, 40)],       # along the garden
         [(45, 1.5), (52, 20), (58, 40)],                                       # across, to the promenade
         [(100, 1.5), (104, 26)]]
for w in WALKS: paths.append(poly(w))
walk_r = np.zeros((H, W), np.uint8)
for w in paths:
    pts = np.array([[(x - X0) / RES, (z - Z0) / RES] for x, z in w], np.int32)
    cv2.polylines(walk_r, [pts], False, 1, thickness=int(3.6 / RES))
walk_r = walk_r.astype(bool)
trees = 0
for _ in range(4000):
    u, v = rng.uniform(0, 140), rng.uniform(2, 57)
    p = P(u, v)
    i, j = int((p[1] - Z0) / RES), int((p[0] - X0) / RES)
    if not garden_r[i, j] or steps_band[i, j] or toil[i, j] or walk_r[i, j]: continue
    if any(math.dist(p, (q[1], q[3])) < (6.5 if q[0].startswith('ficus') else 4.5) for q in props): continue
    kind = 'ficus_free' if rng.random() < 0.55 else ('palm_free' if rng.random() < 0.6 else 'palm_small_free')
    props.append([kind, round(p[0], 2), 0.0, round(p[1], 2), 0.0]); trees += 1
print('garden trees', trees, 'props', len(props))
out['walks'] = paths
out['props'] = props
json.dump(out, open('tools/hank_garden.json', 'w'), indent=1)

if len(sys.argv) > 1:
    img = np.zeros((H, W, 3), np.uint8)
    pal = {1: (90, 90, 90), 2: (200, 200, 200), 3: (150, 120, 160), 4: (220, 200, 150)}
    g2 = cv2.resize(grid, (W, H), interpolation=cv2.INTER_NEAREST)
    img[land_r] = (190, 175, 140)
    for k, col in pal.items(): img[g2 == k] = col[::-1]
    img[annexe] = (60, 60, 200)
    for key, col in (('garden', (60, 160, 60)), ('parking', (200, 80, 220)), ('playground', (40, 130, 40))):
        img[raster([out[key]])] = col[::-1]
    img[walk_r & garden_r] = (180, 210, 225)
    img[steps_band & garden_r] = (40, 200, 230)
    img[toil & garden_r] = (220, 60, 30)
    for q in props:
        x, z = int((q[1] - X0) / RES), int((q[3] - Z0) / RES)
        cv2.circle(img, (x, z), 3 if q[0] != 'streetlight' else 2, (0, 90, 0) if 'ficus' in q[0] else (0, 200, 255) if q[0] == 'streetlight' else (30, 100, 30), -1)
    cv2.imwrite(sys.argv[1], img)
