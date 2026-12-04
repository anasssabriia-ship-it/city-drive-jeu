"""The seafront garden's and the El Hank point's land (tools/build_hank_garden.py,
tools/build_hank_point.py) on the city map:
its coast moved seaward in assets/map/shore.png (the ocean's distance to the
shore: calm water and breaking waves along the new coast, not under it) and
in assets/map/map.jpg (the minimap: land, the garden's lawn, the car park and
the playground). Works from the maps as tools/build_map.py made them (kept
in assets/old/map_before_garden/ the first time), so it can be run again.

    python3 tools/hank_garden_coast.py
"""
import os, json, shutil
import numpy as np
import cv2

MAP = 'assets/map'
KEEP = 'assets/old/map_before_garden'
os.makedirs(KEEP, exist_ok=True)
for f in ('map.jpg', 'shore.png'):
    if not os.path.exists(os.path.join(KEEP, f)): shutil.copy(os.path.join(MAP, f), os.path.join(KEEP, f))

info = json.load(open(os.path.join(MAP, 'map.json')))
plan = json.load(open('tools/hank_garden.json'))
point = json.load(open('tools/hank_point.json')) if os.path.exists('tools/hank_point.json') else None
lands = [plan['land']] + ([point['land']] if point else [])


def pix(poly, mpp):
    """Polygon to pixels (2 bits of subpixel)."""
    return np.array([[(x - info['minX']) / mpp * 4, (z - info['minZ']) / mpp * 4] for x, z in poly], np.int32)


# --- The minimap ------------------------------------------------------------------------------------
img = cv2.imread(os.path.join(KEEP, 'map.jpg'))
mpp = info['size'] / img.shape[0]
cv2.fillPoly(img, [pix(l, mpp) for l in lands], (206, 222, 230), lineType=cv2.LINE_AA, shift=2)   # terrain
cv2.fillPoly(img, [pix(plan['garden'], mpp)], (120, 186, 140), lineType=cv2.LINE_AA, shift=2)  # vegetation
for key in ('parking', 'playground'):
    cv2.fillPoly(img, [pix(plan[key], mpp)], (196, 210, 222), lineType=cv2.LINE_AA, shift=2)  # areas
cv2.imwrite(os.path.join(MAP, 'map.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 85])

# --- The distance to the shore -------------------------------------------------------------------------
shore = cv2.imread(os.path.join(KEEP, 'shore.png'), cv2.IMREAD_GRAYSCALE)
smpp = info['size'] / shore.shape[0]
new = np.zeros_like(shore)
cv2.fillPoly(new, [pix(l, smpp) for l in lands], 255, shift=2)
dist = cv2.distanceTransform((new == 0).astype(np.uint8), cv2.DIST_L2, 5) * smpp
out = np.minimum(shore.astype(np.float32), dist)
out[new > 0] = 0
cv2.imwrite(os.path.join(MAP, 'shore.png'), np.clip(out, 0, 255).astype(np.uint8))
print('coast moved:', int((new > 0).sum()), 'shore pixels made land,', int((out < shore).sum()), 'changed')
