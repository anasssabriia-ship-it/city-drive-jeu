"""A 1 m grid of where the streets really are, from the city tiles' own meshes
(assets/casablanca_tiles): 1 = roads (asphalt, service roads, parkings),
2 = sidewalks, footways and pedestrian areas. roads.json has only the streets'
middle lines and nominal widths (no parkings, no squares, no real sidewalk
widths): what is laid along the streets (tools/plan_villa_rows.py) checks
this grid instead.

    blender -b --python tools/street_mask.py -- <x0> <x1> <z0> <z1> <out.npz> [kinds]

kinds: four classes instead: 1 roads, 2 sidewalks, 3 service roads and
parkings, 4 footways and pedestrian areas (tools/plan_hank_soil.py);
kinds tracks: the same, and 5 the tracks (dirt roads) apart from the roads
(tools/plan_hank_point.py).
"""
import bpy, sys, os, json
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
x0, x1, z0, z1 = map(float, args[:4])
out = args[4]
KINDS = len(args) > 5 and args[5] == 'kinds'
TRACKS = len(args) > 6 and args[6] == 'tracks'
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'casablanca_tiles')
idx = json.load(open(os.path.join(G, 'tiles.json')))['tiles']
W, H = int(x1 - x0) + 1, int(z1 - z0) + 1
grid = np.zeros((H, W), np.uint8)
ROAD = ('roads_', 'parking', 'service')
WALK = ('sidewalk', 'pedestrian', 'paths', 'footway', 'markings')


def kind(name):
    n = name.lower()
    if KINDS:
        if 'markings' in n: return 0
        if TRACKS and 'roads_track' in n: return 5
        if any(k in n for k in ('pedestrian', 'paths', 'footway')): return 4
        if 'sidewalk' in n: return 2
        if any(k in n for k in ('service', 'parking')): return 3
        if 'roads_' in n: return 1
        return 0
    if any(k in n for k in WALK): return 2
    if any(k in n for k in ROAD): return 1
    return 0


def raster(tris, value):
    """Fills the grid cells whose centers lie in the triangles (game x, z)."""
    for a, b, c in tris:
        mnx = int(max(0, np.floor(min(a[0], b[0], c[0]) - x0))); mxx = int(min(W - 1, np.ceil(max(a[0], b[0], c[0]) - x0)))
        mnz = int(max(0, np.floor(min(a[1], b[1], c[1]) - z0))); mxz = int(min(H - 1, np.ceil(max(a[1], b[1], c[1]) - z0)))
        if mnx > mxx or mnz > mxz: continue
        gx, gz = np.meshgrid(np.arange(mnx, mxx + 1) + x0 + 0.5, np.arange(mnz, mxz + 1) + z0 + 0.5)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9: continue
        l1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gz - c[1])) / d
        l2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gz - c[1])) / d
        inside = (l1 >= -0.02) & (l2 >= -0.02) & (l1 + l2 <= 1.02)
        cell = grid[mnz:mxz + 1, mnx:mxx + 1]
        # roads win over sidewalks (a crossing's footway drawn over the asphalt)
        if value == 1: cell[inside] = 1
        elif value == 3: cell[inside & (cell != 1)] = 3
        else: cell[inside & (cell == 0)] = value


for t in idx:
    if t['maxX'] < x0 or t['minX'] > x1 or t['maxZ'] < z0 or t['minZ'] > z1: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(G, t['file']))
    names = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        k = kind(o.name) or kind(o.data.name)
        if not k: continue
        names[o.name] = k
        mw = o.matrix_world
        me = o.data
        me.calc_loop_triangles()
        co = np.array([(mw @ v.co)[:] for v in me.vertices])
        if not len(co): continue
        # Blender (x, y, z up) -> game (x, z = -y)
        P = np.stack([co[:, 0], -co[:, 1]], 1)
        n = (co[:, 2] > -5)
        tris = [(P[a], P[b], P[c]) for a, b, c in (tuple(t_.vertices) for t_ in me.loop_triangles)]
        # (roads first, then the walks: they don't overwrite them)
        raster(tris, k)
    print('MASK', t['file'], names, flush=True)
np.savez_compressed(out, grid=grid, origin=np.array([x0, z0]))
print('MASK written', out, grid.shape, 'road cells', int((grid == 1).sum()), 'walk cells', int((grid == 2).sum()))
