"""The closed garden between rue Ras El Hank and the corniche (the user's blue
triangle: not a car park, a zone closed by the Cabestan's green wall): its
outline 4 m in from the public roads (their sidewalks kept), the map's inner
lanes and walks taken in; the north-east side along the given line.

    python3 tools/plan_cabestan_triangle.py [preview.png]

Writes tools/cabestan_triangle.json ({ loop: [[x, z], ...] }, game coordinates),
read by tools/build_cabestan_strip.py.
"""
import sys, json
import numpy as np, cv2

d = np.load('assets/cabestan_strip_mask.npz'); g = d['grid']; x0, z0 = d['origin']
RES = 0.5
H, W = g.shape[0] * 2, g.shape[1] * 2
g2 = np.kron(g, np.ones((2, 2), np.uint8))
tri = np.zeros((H, W), np.uint8)
CLIP = [(-2040, -500), (-1948, -330), (-2085, -320)]          # (its north-east side: the satellite view's road)
cv2.fillPoly(tri, [np.array([[(x - x0) / RES, (z - z0) / RES] for x, z in CLIP], np.int32)], 1)
# the public roads: the road pieces reaching out of the triangle (its inner lanes: its own)
r1 = (g2 == 1).astype(np.uint8)
n, lab = cv2.connectedComponents(r1)
outside = np.unique(lab[(r1 > 0) & (cv2.erode(tri, np.ones((9, 9), np.uint8)) == 0)])
roads = np.isin(lab, outside[outside > 0]).astype(np.uint8)
inner = (r1 > 0) & (roads == 0)
roads[inner & (cv2.erode(tri, np.ones((41, 41), np.uint8)) > 0)] = 0
free = tri & (1 - cv2.dilate(roads, np.ones((17, 17), np.uint8)))     # 4 m off the roads
n, lab, st, _ = cv2.connectedComponentsWithStats(free)
m = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
# (one smooth outline: its convex hull, cut back from the roads, rounded)
cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
hull = cv2.convexHull(max(cs, key=cv2.contourArea))
m = np.zeros_like(m); cv2.fillPoly(m, [hull], 1)
m &= 1 - cv2.dilate(roads, np.ones((17, 17), np.uint8))
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 2.0, True)[:, 0, :]
pts = [[round(float(x0 + (x + 0.5) * RES), 2), round(float(z0 + (y + 0.5) * RES), 2)] for x, y in c]
per = sum(np.hypot(*(np.array(pts[i]) - np.array(pts[i - 1]))) for i in range(len(pts)))
json.dump({'loop': pts}, open('tools/cabestan_triangle.json', 'w'))
print(len(pts), 'points, area', int(cv2.contourArea(np.array(pts, np.float32))), 'm2, perimeter', round(per), 'm')
if len(sys.argv) > 1:
    img = np.zeros((H, W, 3), np.uint8); img[g2 == 2] = (150, 150, 150); img[roads > 0] = (80, 80, 80); img[g2 == 3] = (150, 110, 160); img[m > 0] = (60, 160, 60)
    cv2.polylines(img, [np.array([[(x - x0) / RES, (z - z0) / RES] for x, z in pts], np.int32)], True, (0, 0, 255), 2)
    cv2.imwrite(sys.argv[1], img[int((-510 - z0) / RES):int((-300 - z0) / RES), int((-2120 - x0) / RES):int((-1920 - x0) / RES)])
