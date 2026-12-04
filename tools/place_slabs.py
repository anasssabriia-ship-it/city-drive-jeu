"""Puts copies of a detailed building model on long rectangular map
buildings (slabs): the model, scaled uniformly, is repeated along each slab
so the copies fill its length; its depth is fitted to the slab's width; its
front faces the given direction. Writes a zone file for detailedBuildings.js
and prints the polygons to add to `replaceZones` in src/main.js (the map's
own slabs are removed there).

Usage: python3 tools/place_slabs.py <buildings_dir> <model> <out.json>

The slabs (corner points in game x, z, from the city tiles) and the side
the fronts face are set below.
"""
import sys, os, json, math

bdir, model, out = sys.argv[1:4]
manifest = json.load(open(os.path.join(bdir, 'buildings.json')))
sx, sy, sz = manifest[model]['size']  # across, height, depth (glTF axes)

# Four slabs south-west of the Hassan II Mosque roundabout, between the
# boulevard (north-west) and the gardens; 37.5 m x 8.4 m, ~21 m high
SLABS = [
    [(-194.1, -8.2), (-169.2, -36.3), (-162.9, -30.7), (-187.8, -2.6)],
    [(-158.2, -25.5), (-133.3, -53.6), (-127.0, -48.0), (-151.9, -19.9)],
    [(-123.0, -42.7), (-98.1, -70.7), (-91.8, -65.2), (-116.7, -37.1)],
    [(-88.2, -58.4), (-63.2, -86.4), (-56.9, -80.8), (-81.9, -52.8)],
]
FACE = (-1.0, -1.0)   # fronts toward the boulevard (north-west: -x, -z)
COPIES = 2            # models along each slab

instances = []
zones = []
for pts in SLABS:
    cx = sum(p[0] for p in pts) / 4
    cz = sum(p[1] for p in pts) / 4
    # Long side and short side
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    e2 = (pts[2][0] - pts[1][0], pts[2][1] - pts[1][1])
    if math.hypot(*e1) < math.hypot(*e2):
        e1, e2 = e2, e1
    length, width = math.hypot(*e1), math.hypot(*e2)
    ux, uz = e1[0] / length, e1[1] / length
    s = length / COPIES / sx
    k = width / (sz * s)
    # Model x along the slab: x axis after R(yaw) is (cos yaw, -sin yaw);
    # its front (+z) then faces (sin yaw, cos yaw): turn around if needed
    yaw = math.atan2(-uz, ux)
    if math.sin(yaw) * FACE[0] + math.cos(yaw) * FACE[1] < 0:
        yaw += math.pi
    for i in range(COPIES):
        t = (i + 0.5) / COPIES - 0.5
        instances.append([model, round(cx + ux * length * t, 3), round(cz + uz * length * t, 3), round(yaw, 4), round(s, 4), round(k, 3)])
    # Removal polygon: the footprint grown by 0.5 m
    zones.append([[round(cx + (x - cx) * (1 + 1.0 / length), 1), round(cz + (z - cz) * (1 + 1.0 / length), 1)] for x, z in pts])
    print(f'slab at ({cx:.1f}, {cz:.1f}): {length:.1f} x {width:.1f} m, scale {s:.3f} ({sy * s:.1f} m high), depth x{k:.2f}')

xs = [p[0] for z in zones for p in z]
zs = [p[1] for z in zones for p in z]
data = {
    'zone': [min(xs), max(xs), min(zs), max(zs)],
    'models': {model: {'file': manifest[model]['file'], 'frontYaw': 0.0, 'size': manifest[model]['size']}},
    'instances': instances,
}
json.dump(data, open(out, 'w'), indent=1)
print('replaceZones:', json.dumps(zones))
