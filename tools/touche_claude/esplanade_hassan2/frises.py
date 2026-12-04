"""Friezes of the Hassan II esplanade as flat strips just above the ground,
laid on the map's own footpaths (the game's OSM lines, read on
render-backups/esplanade_hassan2_20261030/mapped_geometry.json), not on the
photo registration (4-13 m off): the long band between the two wings of the
mediatheque, the V of two arms in front of the mosque, the rosette where they meet.
Clipped to the esplanade outline (assets/textures/esplanade_hassan2/layout.json).

    blender -b -t 4 --python tools/touche_claude/esplanade_hassan2/frises.py
"""
import json, math
from pathlib import Path
import bpy, bmesh

ROOT = Path(bpy.path.abspath('//')).resolve() if bpy.data.filepath else Path(__file__).resolve().parents[3]
ROOT = Path(__file__).resolve().parents[3]
TEX = ROOT / 'assets/textures/esplanade_hassan2'
POLY = json.loads((TEX / 'layout.json').read_text())['polygon']

NODE = (88.0, -332.0)                 # map: the long path meets the V here
BANDS = [                             # (direction, width m, length m)
    ((205.0 - 88, -80.0 + 332), 16.0, 300.0),    # long band, to the mediatheque
    ((-73.0 - 88, -377.0 + 332), 14.0, 200.0),   # west arm of the V
    ((148.0 - 88, -389.0 + 332), 14.0, 200.0),   # east arm of the V
]
Y_BAND, Y_ROSE = 0.07, 0.09           # ground 0.02 (pedestrian), mosque terrace 0
R_ROSE = 12.0
STEP = 1.0


def mediatheque_floors():
    """Upward floor triangles of the mediatheque placed in Godot (its slab and
    forecourt stand 0.1-0.3 m above the ground), in world x, z, y."""
    import struct
    import numpy as np
    url = 'assets/godot/mediatheque_hassan_ii_3d_v2.glb'
    M = None
    for a in json.loads((ROOT / 'assets/godot/edits.json').read_text())['added']:
        if a['url'] == url: M = np.array(a['matrix']).reshape(4, 4).T
    b = (ROOT / url).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); b0 = 20 + n + 8
    def acc(i, comps):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]
        o = b0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(b, dt, a['count'] * comps, o).reshape(-1, comps) if comps > 1 else np.frombuffer(b, dt, a['count'], o)
    # mesh -> node world matrix (nodes are flat under the root in this model)
    nodes = {nd['mesh']: nd for nd in j['nodes'] if 'mesh' in nd}
    tris = []
    for mi, m in enumerate(j['meshes']):
        nd = nodes.get(mi)
        if nd is None: continue
        L = np.eye(4)
        if 'matrix' in nd: L = np.array(nd['matrix']).reshape(4, 4).T
        else:
            if 'translation' in nd: L[:3, 3] = nd['translation']
            if 'scale' in nd: L[:3, :3] = np.diag(nd['scale'])
        for p in m['primitives']:
            if j['materials'][p.get('material', 0)]['name'] not in ('Parvis mosaique photographique', 'Dallage etoile'): continue
            v = acc(p['attributes']['POSITION'], 3).astype(float)
            v = (M @ L @ np.c_[v, np.ones(len(v))].T).T[:, :3]
            t = v[acc(p['indices'], 1).reshape(-1, 3)]
            nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            tris.append(t[np.abs(nrm[:, 1]) > .7 * np.linalg.norm(nrm, axis=1)])
    return np.concatenate(tris)


FLOORS = mediatheque_floors()


def floor_height(x, z):
    """Top of the mediatheque's floors at x, z (or the ground)."""
    t = FLOORS
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    def side(p, q):
        return (q[:, 0] - p[:, 0]) * (z - p[:, 2]) - (q[:, 2] - p[:, 2]) * (x - p[:, 0])
    s1, s2, s3 = side(a, b), side(b, c), side(c, a)
    hit = ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))
    return float(t[hit][:, :, 1].max()) if hit.any() else None


def inside(x, z):
    c = False
    for i in range(len(POLY)):
        (xi, zi), (xj, zj) = POLY[i], POLY[i - 1]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi:
            c = not c
    return c


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(str(TEX / f'{name}.jpg'))
    nt.links.new(img.outputs['Color'], b.inputs['Base Color'])
    nimg = nt.nodes.new('ShaderNodeTexImage'); nimg.image = bpy.data.images.load(str(TEX / f'{name}_n.jpg'))
    nimg.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .8
    nt.links.new(nimg.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .86
    return m


def to_blender(x, y, z):
    return (x, -z, y)                 # glTF +Y up, Blender -Y = glTF +Z


bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
for (dx, dz), W, L in BANDS:
    n = math.hypot(dx, dz); ax, az = dx / n, dz / n; px, pz = -az, ax
    na, nc = int(L / STEP), int(round(W / STEP))
    for i in range(na):
        for j in range(nc):
            a0, a1 = i * STEP, (i + 1) * STEP
            c0, c1 = -W / 2 + j * W / nc, -W / 2 + (j + 1) * W / nc
            mx = NODE[0] + ax * (a0 + a1) / 2 + px * (c0 + c1) / 2
            mz = NODE[1] + az * (a0 + a1) / 2 + pz * (c0 + c1) / 2
            if not inside(mx, mz) or math.hypot(mx - NODE[0], mz - NODE[1]) < R_ROSE - .6:
                continue
            corners = [(a0, c0), (a0, c1), (a1, c1), (a1, c0)]
            top = floor_height(mx, mz)
            y = Y_BAND if top is None else max(Y_BAND, top + .05)
            vs = [bm.verts.new(to_blender(NODE[0] + ax * a + px * c, y, NODE[1] + az * a + pz * c)) for a, c in corners]
            f = bm.faces.new(vs)
            for loop, (a, c) in zip(f.loops, corners):
                loop[uvl].uv = (c / W + .5, a / W)
bm.normal_update()
for f in bm.faces:
    if f.normal.z < 0: f.normal_flip()
me = bpy.data.meshes.new('Frises'); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('Frises', me); bpy.context.scene.collection.objects.link(ob)
ob.data.materials.append(material('frise'))

bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
seg = 128
centre = bm.verts.new(to_blender(NODE[0], Y_ROSE, NODE[1]))
ring = [bm.verts.new(to_blender(NODE[0] + R_ROSE * math.cos(2 * math.pi * k / seg), Y_ROSE, NODE[1] + R_ROSE * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
for k in range(seg):
    f = bm.faces.new([centre, ring[(k + 1) % seg], ring[k]])
    for loop in f.loops:
        x, yb = loop.vert.co.x - NODE[0], loop.vert.co.y + NODE[1]
        loop[uvl].uv = (x / (2 * R_ROSE) + .5, yb / (2 * R_ROSE) + .5)
bm.normal_update()
for f in bm.faces:
    if f.normal.z < 0: f.normal_flip()
me = bpy.data.meshes.new('Rosace'); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('Rosace', me); bpy.context.scene.collection.objects.link(ob)
ob.data.materials.append(material('rosace'))

out = ROOT / 'assets/esplanade_hassan2_frises.glb'
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_yup=True, export_apply=True)
print('FRISES', out, out.stat().st_size // 1024, 'ko', sum(len(o.data.polygons) for o in bpy.data.objects), 'faces')
