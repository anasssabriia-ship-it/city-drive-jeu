"""Sea points (assets/map/shore.png > 0) every 2 m in a box, for plan_parking.py (Blender's Python has no PIL).
    python3 tools/corniche_elargie/sea_points.py minx minz maxx maxz > tools/corniche_elargie/sea_points.json"""
import sys, json
import numpy as np
from PIL import Image
minx, minz, maxx, maxz = map(float, sys.argv[1:5])
MAP = json.load(open('assets/map/map.json'))
S = np.asarray(Image.open('assets/map/shore.png').convert('L'))
m = MAP['size'] / S.shape[0]
pts = [[float(x), float(z)] for x in np.arange(minx, maxx, 2.0) for z in np.arange(minz, maxz, 2.0)
       if S[int((z - MAP['minZ']) / m), int((x - MAP['minX']) / m)] > 0]
print(json.dumps(pts))
