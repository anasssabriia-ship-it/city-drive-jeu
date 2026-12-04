"""The El Hank point, north and west of the seafront garden
(tools/plan_hank_garden.py), after the user's marked satellite view
(tools/reality/sources/hank_point/map.png, 0.64 m a pixel): red, the waste
ground inside the track (bare earth: the user's « ground vegetation » scan);
yellow, the track round the point, its tall lamps (piste.png); blue, rocks
along the sea (the user's « Concarneau beach rock formation »); green, a cliff
over the sea, rocks at its foot; mauve, the El Hank lighthouse in its yellow
walled grounds; cyan, street workout machines.

The view is fitted to the game by a similarity on four points found in both
(the junction by El Cenador, the top of the road west of it, the map's
lighthouse building, the garden's playground): about 15 m off. The game's
point is smaller than the real one: the coast is moved out to the view's
(the land up to its blue line). The roads kept (the road west, the service
road, their sidewalks: assets/hank_point_mask.npz by tools/street_mask.py
with tracks apart) and El Cenador's buildings stay out of it; the map's track
round the point is under it (the new track replaces it).

    python3 tools/plan_hank_point.py [preview.png]

Writes tools/hank_point.json (game x, z), read by tools/build_hank_point.py.
"""
import sys, json, math
import numpy as np
import cv2

# --- The view's pixels to the game --------------------------------------------------------------
SRC = np.array([[765, 775], [470, 692], [245, 640], [930, 517]], float)        # junction, road top, lighthouse, playground
DST = np.array([[-1685, -556], [-1870, -613], [-2018, -688], [-1588, -737]], float)
a = SRC[:, 0] + 1j * SRC[:, 1]; b = DST[:, 0] + 1j * DST[:, 1]
SIM, *_ = np.linalg.lstsq(np.stack([a, np.ones_like(a)], 1), b, rcond=None)
print('fit: %.3f m/px, %.1f deg, residuals %s m' % (abs(SIM[0]), np.degrees(np.angle(SIM[0])),
      np.abs(np.stack([a, np.ones_like(a)], 1) @ SIM - b).round(1)))


def M(pts):
    z = SIM[0] * np.array([p[0] + 1j * p[1] for p in pts]) + SIM[1]
    return [[round(float(q.real), 2), round(float(q.imag), 2)] for q in z]


# --- The marks (view pixels) -------------------------------------------------------------------------
# blue: the sea's edge, from the cliff (south-west) round the point to the garden's coast
# (its west side, by the lighthouse: from the closer view map_west.png, 0.46 m a pixel,
# brought to this one by W2: the rocks' edge there)
W2 = lambda x, y: (247 + (x - 390) * 0.72, 650 + (y - 415) * 0.72)
COAST = [(110, 850), W2(190, 660), W2(150, 600), W2(160, 480), W2(200, 400), W2(250, 300), (160, 543), (200, 463), (300, 470), (413, 433),
         (527, 347), (573, 260), (600, 200), (650, 140), (707, 93), (800, 63), (853, 80), (893, 160), (913, 207),
         (920, 267), (940, 373), (953, 427), (960, 480)]
# (inland, to close the land: under the kept roads, cut off by them)
INLAND = [(900, 560), (860, 700), (765, 790), (640, 750), (467, 710), (207, 845), (150, 860)]
# yellow: the track
TRACK = [(163, 720), (180, 620), (267, 560), (383, 503), (547, 413), (600, 307), (660, 187), (720, 157),
         (820, 160), (845, 175), (887, 240), (900, 300), (907, 367), (905, 430)]
# the lighthouse's grounds (no wall: the user's second word), the lighthouse
LIGHT_WALL = [(247, 567), (307, 627), (330, 693), (267, 747), (200, 827), (150, 737), (170, 630)]
LIGHTHOUSE = (247, 650)
# the cliff (map_west.png, mauve): the west coast by the lighthouse, high over the rocks;
# the ground rises to it from the mauve point on the track (north-west) on
SLOPE_FROM = W2(795, 100)
SEMAPHORE = W2(338, 305)                                            # (yellow: its building, a radar on its mast)
SEMAPHORE_YAW = 30.0                                                # degrees: its sides along the yellow square's
WORKOUT = [(753, 97), (800, 97), (800, 141), (753, 141)]            # cyan
TRACK_W = 7.0

# --- Rasters (0.5 m) -----------------------------------------------------------------------------------
MK = np.load('assets/hank_point_mask.npz')
grid, (X0, Z0) = MK['grid'], MK['origin']
RES = 0.5
H, W = grid.shape[0] * 2, grid.shape[1] * 2
g2 = cv2.resize(grid, (W, H), interpolation=cv2.INTER_NEAREST)


def raster(polys, thick=None):
    img = np.zeros((H, W), np.uint8)
    for p in polys:
        pts = np.array([[(x - X0) / RES, (z - Z0) / RES] for x, z in p], np.int32)
        if thick: cv2.polylines(img, [pts], False, 1, thickness=max(1, int(thick / RES)))
        else: cv2.fillPoly(img, [pts], 1)
    return img.astype(bool)


def outline(mask, eps=0.8):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), eps, True)[:, 0, :]
    return [[round(float(X0 + (x + 0.5) * RES), 2), round(float(Z0 + (y + 0.5) * RES), 2)] for x, y in c]


dil = lambda m, k: cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
ero = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
roads = (g2 == 1) | (g2 == 3)                          # kept: the roads, the service road
side = g2 == 2
# El Cenador's buildings (the map's), 3 m round them
EL_CENADOR = [[[-1713, -617], [-1668, -617], [-1668, -566], [-1713, -566]]]
keep_out = roads | ero(side, 5) | raster(EL_CENADOR)    # (the land under the sidewalks' edge by 1 m, as the garden's)
garden = json.load(open('tools/hank_garden.json'))
garden_land = dil(raster([garden['land']]), 3)

land = raster([M(COAST + INLAND)]) & ~keep_out & ~garden_land
n, lab = cv2.connectedComponents(land.astype(np.uint8))
seed = M([(700, 400)])[0]
land = lab == lab[int((seed[1] - Z0) / RES), int((seed[0] - X0) / RES)]
LAND = outline(land)
land = raster([LAND])
margin = dil(roads | side, 3) | raster(EL_CENADOR)      # (the parts on the land: 0.5 m off the streets)



def rounded(line, n=4):
    """A polyline's corners turned into arcs (Chaikin's cuts, its ends kept)."""
    pts = [np.array(p, float) for p in line]
    for _ in range(n):
        out_ = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out_ += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        out_.append(pts[-1])
        pts = out_
    return [[round(float(x), 2), round(float(z), 2)] for x, z in pts]


track_line = rounded(M(TRACK))                          # (no sharp corners: arcs, the user's wish)
track = raster([track_line], TRACK_W) & land & ~margin
# the lighthouse's grounds: off the track (2 m), on the land
wall_r = raster([M(LIGHT_WALL)]) & land & ~dil(raster([track_line], TRACK_W), 9) & ~margin
WALL = outline(ero(wall_r, 3), 1.2)
# the waste ground: inside the track (the track closed by the land's south side)
inside = raster([track_line + M([(905, 560), (860, 700), (765, 780), (640, 740), (467, 700), (207, 830), (150, 830)])])
soil = land & inside & ~dil(raster([track_line], TRACK_W), 3) & ~raster([WALL]) & ~margin
n, lab, st, _ = cv2.connectedComponentsWithStats(soil.astype(np.uint8))
SOIL = [outline(lab == i, 1.0) for i in range(1, n) if st[i, 4] * RES * RES > 200]
work = raster([M(WORKOUT)]) & land & ~dil(raster([track_line], TRACK_W), 5)
WORK = outline(work, 1.2)

out = {
    '_doc': 'tools/plan_hank_point.py: the El Hank point (game x, z)',
    'land': LAND, 'soil': SOIL, 'track': track_line, 'track_width': TRACK_W,
    'grounds': WALL, 'lighthouse': M([LIGHTHOUSE])[0], 'workout': WORK,
    'slope': {'from': M([SLOPE_FROM])[0], 'to': M([SEMAPHORE])[0]},
    'semaphore': {'center': M([SEMAPHORE])[0], 'yaw': SEMAPHORE_YAW - float(np.degrees(np.angle(SIM[0])))},
    'coast': M(COAST),
}

# --- Checks --------------------------------------------------------------------------------------------
for key in ('land', 'grounds', 'workout'):
    r = raster([out[key]])
    # (the outlines' rounding: one cell; the land may lie 1 m under the sidewalks' edge)
    bad = int((ero(r, 3) & (ero(roads, 3) | ero(side, 7) | raster(EL_CENADOR))).sum())
    print(f'{key}: {r.sum() * RES * RES:.0f} m2, on the streets / El Cenador: {bad} cells')
    assert bad == 0, key
print('soil pieces', len(SOIL), 'm2', int(sum(raster([p]).sum() for p in SOIL) * RES * RES), 'track', int(track.sum() * RES * RES), 'm2')
json.dump(out, open('tools/hank_point.json', 'w'), indent=1)

# --- The ground's height (1 m grid): flat, then rising from the slope's start (the mauve
# point on the track, north-west) to HMAX at the semaphore and on to the cliff over the
# west coast; back to the streets' level within FADE m of the kept roads and sidewalks -----------
HMAX, FADE = 7.0, 30.0
SA, SB = np.array(out['slope']['from']), np.array(out['slope']['to'])
SU = (SB - SA) / np.linalg.norm(SB - SA); SL = float(np.linalg.norm(SB - SA))
zz, xx = np.mgrid[0:grid.shape[0], 0:grid.shape[1]] + 0.5
gx, gz = X0 + xx, Z0 + zz
t = np.clip(((gx - SA[0]) * SU[0] + (gz - SA[1]) * SU[1]) / SL, 0, 1)
ramp = t * t * (3 - 2 * t)
streets1 = ((grid >= 1) & (grid <= 3)).astype(np.uint8)
# (and where the land ends inland, off the coast: the map's ground there stays low)
land1 = cv2.resize(raster([LAND]).astype(np.uint8), (grid.shape[1], grid.shape[0]), interpolation=cv2.INTER_NEAREST)
coast1 = np.ones_like(land1)
cv2.polylines(coast1, [np.array([[x - X0, z - Z0] for x, z in out['coast']], np.int32)], False, 0, 1)
coast_d = cv2.distanceTransform(coast1, cv2.DIST_L2, 5)
streets1 |= ((land1 == 0) & (coast_d > 25)).astype(np.uint8)
d = cv2.distanceTransform(1 - streets1, cv2.DIST_L2, 5)
f = np.clip((d - 3.0) / FADE, 0, 1); f = f * f * (3 - 2 * f)
height = (HMAX * ramp * f).astype(np.float32)
np.savez_compressed('tools/hank_point_height.npz', height=height, origin=np.array([X0, Z0]), step=1.0)
print('height: max %.1f m, at the lighthouse %.1f m' % (height.max(), height[int(out['lighthouse'][1] - Z0), int(out['lighthouse'][0] - X0)]))

if len(sys.argv) > 1:
    img = np.full((H, W, 3), (150, 90, 40), np.uint8)
    img[land] = (140, 180, 200)
    img[raster(SOIL)] = (60, 60, 200)
    img[track] = (60, 220, 230)
    img[raster([WALL])] = (200, 60, 200)
    img[raster([WORK])] = (230, 230, 40)
    img[g2 == 1] = (70, 70, 70); img[g2 == 2] = (200, 200, 200); img[g2 == 3] = (120, 90, 140)
    img[raster([garden['land']])] = (120, 150, 120)
    lh = out['lighthouse']; cv2.circle(img, (int((lh[0] - X0) / RES), int((lh[1] - Z0) / RES)), 10, (0, 0, 0), -1)
    cv2.imwrite(sys.argv[1], cv2.resize(img, (W // 2, H // 2)))
