"""The villa quarter's garden walls as continuous meshes (tools/plan_villa_rows.py
writes their polylines: <zone>.walls.json): each run one white rendered wall,
2.4 m tall, 0.3 m thick, with its coping, following the sidewalk's back edge
without a break (mitred at the bends), weathered (damp streaks from the top,
stains at the foot); merged by 500 m cell, as landmarks of the game
(src/main.js villaZones: cells + their colliders).

    blender -b --python tools/build_wall_runs.py -- <zone.walls.json> <out dir>

Writes <out dir>/walls_<i>_<j>.glb and <out dir>/walls_zone.json.
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
H, TH, COP, COPH = 2.4, 0.3, 0.05, 0.08     # height, thickness, coping overhang and height (m)
TEX_L = 4.0                                 # m of wall per texture width
CELL = 500.0
runs = json.load(open(src))['runs']


def noise(h, w, scale, rs):
    small = rs.rand(h // scale + 2, w // scale + 2).astype(np.float32)
    big = np.kron(small, np.ones((scale, scale), np.float32))[:h, :w]
    for _ in range(3): big = (big + np.roll(big, scale // 2, 0) + np.roll(big, scale // 2, 1)) / 3
    big -= big.min(); return big / max(1e-4, big.max())


def wall_texture(col, seed, W=512):
    rs = np.random.RandomState(seed)
    Hh = int(W * H / TEX_L)
    y = np.linspace(0, 1, Hh)[:, None]                                   # 0 top, 1 foot
    img = np.ones((Hh, W, 3), np.float32) * np.array(col, np.float32)
    img *= (0.95 + 0.06 * noise(Hh, W, 3, rs) + 0.05 * noise(Hh, W, 40, rs))[..., None]
    streak = noise(1, W, 6, rs)[0] ** 3
    run = np.exp(-y * (2.0 + 6 * noise(1, W, 10, rs)[0]))
    img *= (1 - 0.25 * streak[None, :] * run)[..., None] * np.array([1.0, 0.99, 0.96], np.float32)
    foot = np.clip((y - 0.7 - 0.15 * noise(1, W, 24, rs)[0]) * 4, 0, 1) * (0.5 + 0.5 * noise(Hh, W, 10, rs))
    img = img * (1 - 0.35 * foot[..., None]) + foot[..., None] * 0.35 * np.array([0.5, 0.5, 0.44], np.float32)
    # seamless along u: the ends cross-faded
    k = W // 8; t = np.linspace(0, 1, k)[None, :, None]
    img[:, -k:] = img[:, -k:] * (1 - t) + img[:, :k] * t
    return np.clip(img, 0, 1)


bpy.ops.wm.read_factory_settings(use_empty=True)
tex = wall_texture((0.92, 0.92, 0.90), 7)
Hh, Ww = tex.shape[:2]
img = bpy.data.images.new('villa_wall', Ww, Hh)
img.pixels = np.concatenate([tex[::-1], np.ones((Hh, Ww, 1), np.float32)], -1).ravel()
mat = bpy.data.materials.new('villa_wall'); mat.use_nodes = True
b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.9
t = mat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img
mat.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
cop = bpy.data.materials.new('villa_coping'); cop.use_nodes = True
cop.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.86, 0.86, 0.84, 1)
cop.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.85

cells = {}


def offset_line(pts, off):
    """The polyline moved off m along its normals, mitred at the bends (Blender x, y = -z)."""
    P = [Vector((x, -z)) for x, z, nx, nz in pts]
    out = []
    for i in range(len(P)):
        a = P[max(0, i - 1)]; c = P[min(len(P) - 1, i + 1)]
        d = (c - a); d = d.normalized() if d.length > 1e-6 else Vector((1, 0))
        nrm = Vector((-d.y, d.x))
        # the garden side (the polyline's n) on the positive side
        gx, gy = pts[i][2], -pts[i][3]
        if nrm.dot(Vector((gx, gy))) < 0: nrm = -nrm
        out.append(P[i] + nrm * off)
    return out


for run in runs:
    if len(run) < 2: continue
    cx = sum(p[0] for p in run) / len(run); cz = sum(p[1] for p in run) / len(run)
    key = (math.floor(cx / CELL), math.floor(cz / CELL))
    bm = cells.setdefault(key, (bmesh.new(), bmesh.new()))
    wall, coping = bm
    origin = Vector(((key[0] + 0.5) * CELL, -(key[1] + 0.5) * CELL))
    front = [p - origin for p in offset_line(run, 0.0)]
    back = [p - origin for p in offset_line(run, TH)]
    cf = [p - origin for p in offset_line(run, -COP)]
    cb = [p - origin for p in offset_line(run, TH + COP)]
    uvl = wall.loops.layers.uv.verify()
    u = [0.0]
    for i in range(1, len(front)): u.append(u[-1] + (front[i] - front[i - 1]).length / TEX_L)

    def quadstrip(bm_, L0, L1, z0, z1, flip, uvl_=None):
        vs0 = [bm_.verts.new((p.x, p.y, z0)) for p in L0]
        vs1 = [bm_.verts.new((p.x, p.y, z1)) for p in L1]
        for i in range(len(L0) - 1):
            q = [vs0[i], vs0[i + 1], vs1[i + 1], vs1[i]]
            if flip: q = q[::-1]
            f = bm_.faces.new(q)
            if uvl_ is not None:
                uvs = [(u[i], z0 / H), (u[i + 1], z0 / H), (u[i + 1], z1 / H), (u[i], z1 / H)]
                if flip: uvs = uvs[::-1]
                for l, q_ in zip(f.loops, uvs): l[uvl_].uv = q_

    quadstrip(wall, front, front, 0.0, H, False, uvl)          # street face
    quadstrip(wall, back, back, 0.0, H, True, uvl)             # garden face
    quadstrip(coping, cf, cb, H + COPH, H + COPH, False)       # coping top
    quadstrip(coping, cf, cf, H, H + COPH, False)
    quadstrip(coping, cb, cb, H, H + COPH, True)
    # the ends closed
    for L0, L1, z0, z1 in ((front, back, 0.0, H),):
        for i in (0, len(L0) - 1):
            vs = [wall.verts.new((L0[i].x, L0[i].y, z0)), wall.verts.new((L1[i].x, L1[i].y, z0)),
                  wall.verts.new((L1[i].x, L1[i].y, z1)), wall.verts.new((L0[i].x, L0[i].y, z1))]
            wall.faces.new(vs if i else vs[::-1])

coll = bpy.context.scene.collection
landmarks = []
total = 0
for (i, j), (wall, coping) in cells.items():
    for o in list(coll.objects): bpy.data.objects.remove(o)
    obs = []
    for name, bm_, m in (('wall', wall, mat), ('coping', coping, cop)):
        me = bpy.data.meshes.new(name); bm_.to_mesh(me); bm_.free(); me.materials.append(m)
        ob = bpy.data.objects.new(name, me); coll.objects.link(ob); obs.append(ob)
        total += len(me.polygons)
    for o in coll.objects: o.select_set(True)
    path = os.path.join(out, f'walls_{i}_{j}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
    landmarks.append({'url': path, 'world': [(i + 0.5) * CELL, 0.0, (j + 0.5) * CELL]})
json.dump([], open(os.path.join(out, 'walls_zone.props.json'), 'w'))
json.dump({'_doc': 'tools/build_wall_runs.py: the villa quarter garden walls (one mesh a run), by 500 m cell',
           'cells': landmarks, 'replace': [], 'props': os.path.join(out, 'walls_zone.props.json')}, open(os.path.join(out, 'walls_zone.json'), 'w'), indent=1)
print('WALLRUNS', len(runs), 'runs', len(cells), 'cells', total, 'faces')
