"""« Restaurant le » row: its buildings pushed together, no gap between them nor with the commissariat (the
user, 2026-11-03, green arrows on 2026-11-03_01-01.png). In the world (its Godot placement 'restaurant_le2'),
along the pad's axis D (commissariat -> the blue point): the loose parts taller than CORE m are clustered in
buildings by their extent along D; the other parts go with the building they overlap (or the nearest);
the thin sidewalk slab (under all) stays. Then from the commissariat's end, each building slides along D
until it touches the previous one.

    blender -b --python tools/corniche_elargie/colle_restaurant_le.py -- <in.glb> <out.glb>
"""
import bpy, bmesh, sys, json, os
sys.path.insert(0, os.path.join(os.getcwd(), 'tools/pylib'))
from shapely.geometry import MultiPoint
from shapely import affinity
from shapely.ops import unary_union
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv
D = np.array([-0.774, -0.632]); D /= np.linalg.norm(D)
LRV = np.array([-D[1], D[0]]) * -1          # across the row, toward the sea (the street is at its low end)
if LRV[1] > 0: LRV = -LRV
S_COMM = 2070.2            # the commissariat's far end along D (its Godot placement, tools/corniche_elargie)
CORE, GAP = 2.5, 0.0


def find(x, name):
    if isinstance(x, dict):
        if x.get('name') == name and 'matrix' in x: return x
        for v in x.values():
            r = find(v, name)
            if r: return r
    elif isinstance(x, list):
        for v in x:
            r = find(v, name)
            if r: return r


m = find(json.load(open('assets/godot/edits.json')), 'restaurant_le2')['matrix']
M = Matrix([[m[0], m[4], m[8], m[12]], [m[1], m[5], m[9], m[13]], [m[2], m[6], m[10], m[14]], [0, 0, 0, 1]])
# glTF <-> Blender axes
G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
W = G2B @ M @ G2B.inverted()                 # the placement in Blender's frame

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
parts = []
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    bm = bmesh.new(); bm.from_mesh(o.data)
    islands = []
    seen = set()
    for f in bm.faces:
        if f.index in seen: continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g.index)
            for v in g.verts:                     # (by shared vertices: a part never shares one with another)
                for h in v.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        islands.append(isl)
    bm.free()
    for isl in islands:
        vids = {v for fi in isl for v in o.data.polygons[fi].vertices}
        co = np.array([(W @ o.data.vertices[v].co)[:] for v in vids])       # Blender world: x, y=-z, z=up
        xz = np.c_[co[:, 0], -co[:, 1]]
        s = xz @ D
        parts.append({'o': o, 'faces': isl, 'verts': vids, 's0': s.min(), 's1': s.max(), 'h': co[:, 2].max() - co[:, 2].min(), 'top': co[:, 2].max(),
                      'xz': xz[co[:, 2] > 0.3], 'hs': (s[co[:, 2] > 1.0].min(), s[co[:, 2] > 1.0].max()) if (co[:, 2] > 1.0).any() else None,
                      'hl': float((xz[co[:, 2] > 1.0] @ LRV).min()) if (co[:, 2] > 1.0).any() else None})
print('parts', len(parts))
# buildings: tall parts clustered by overlapping extents along D
# (2nd pass, the user: no gap at all — the billboard, the post, the stairs too): every part above the slab
# except the long low ones is an element of the row
# (3rd pass, the user: still gaps between the gate, the small arched wall, the post, the billboard): elements are
# clustered by their parts' extents ABOVE 1 m (stairs and railings on the ground bridged them into one group);
# the parts with nothing above 1 m go with the element they overlap, the slab and its curbs stay
slab = [p for p in parts if p['top'] <= 0.3 or (p['top'] <= CORE and p['s1'] - p['s0'] > 15)]
high = sorted([p for p in parts if p['hs'] and p not in slab], key=lambda p: p['hs'][0])
groups = []
for p in high:
    if groups and p['hs'][0] < groups[-1]['s1'] - 0.5: groups[-1]['s1'] = max(groups[-1]['s1'], p['hs'][1]); groups[-1]['parts'].append(p)
    else: groups.append({'s0': p['hs'][0], 's1': p['hs'][1], 'parts': [p]})
for p in parts:
    if p in slab or p in high: continue
    c = (p['s0'] + p['s1']) / 2
    g = min(groups, key=lambda g: 0 if g['s0'] <= c <= g['s1'] else min(abs(c - g['s0']), abs(c - g['s1'])))
    g['parts'].append(p)
merged = []
for g in groups:
    if merged and g['s1'] - g['s0'] < 0.6: merged[-1]['parts'] += g['parts']; merged[-1]['s1'] = max(merged[-1]['s1'], g['s1'])
    else: merged.append(g)
groups = merged
print('buildings', [(round(g['s0'], 1), round(g['s1'], 1), len(g['parts'])) for g in groups])
if os.environ.get('DEBUG_ROW'):
    print('staying', [(p['o'].name, round(p['s0'], 1), round(p['s1'], 1), round(p['top'], 2)) for p in slab])
    for g in groups:
        sub = sorted(g['parts'], key=lambda p: p['s0'])
        tall = [p for p in sub if p['hs']]
        big = sorted({(round(p['hs'][0], 1), round(p['hs'][1], 1), p['o'].name[:12], round(p['top'], 1)) for p in tall if p['hs'][1] - p['hs'][0] > 0.6})
        iv = sorted(p['hs'] for p in tall); segs = []
        for a, b in iv:
            if segs and a <= segs[-1][1] + 0.05: segs[-1][1] = max(segs[-1][1], b)
            else: segs.append([a, b])
        wide = [p for p in tall if p['hs'][1] - p['hs'][0] > 3]
        print('group', round(g['s0'], 1), round(g['s1'], 1), 'union', [[round(a, 1), round(b, 1)] for a, b in segs], 'wide parts', [(p['o'].name[:10], round(p['hs'][0], 1), round(p['hs'][1], 1), round(p['top'], 1)) for p in wide])
# slide them together: each one's footprint (above the slab) moved along D toward the previous one until they touch
import glob
def footprint(points):
    return MultiPoint([tuple(p) for p in points]).convex_hull
comm = find(json.load(open('assets/godot/edits.json')), 'commissariat_3d_v4')
bpy.ops.import_scene.gltf(filepath=comm['url'])
cm = comm['matrix']
CM = G2B @ Matrix([[cm[0], cm[4], cm[8], cm[12]], [cm[1], cm[5], cm[9], cm[13]], [cm[2], cm[6], cm[10], cm[14]], [0, 0, 0, 1]]) @ G2B.inverted()
cobjs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in [p['o'] for p in parts]]
cpts = [((CM @ (o.matrix_world @ v.co))) for o in cobjs for v in o.data.vertices]
prev = footprint([(v.x, -v.y) for v in cpts if v.z > 0.3])
for o in list(bpy.context.scene.objects):
    if o in cobjs or (o.type != 'MESH' and o.parent is None and o.name not in [p['o'].name for p in parts]): bpy.data.objects.remove(o)
Winv = W.inverted()
# the street fronts in one line (the restaurant's, the first and biggest), then end to end along D from the commissariat
front = float(os.environ.get('ROW_FRONT', '-2822.0'))       # (the coffee shop's street front: tools/cafe_corniche/place.py L_FRONT)
end_s = S_COMM
print('street front l', round(front, 2))
for g in groups:
    hl = [p['hl'] for p in g['parts'] if p['hl'] is not None]
    dl = front - min(hl)
    hs0 = min(p['hs'][0] for p in g['parts'] if p['hs']); hs1 = max(p['hs'][1] for p in g['parts'] if p['hs'])
    shift = end_s - hs0
    vxz = D * shift + LRV * dl
    v = Vector((vxz[0], -vxz[1], 0))
    local = Winv.to_3x3() @ v
    for p in g['parts']:
        for vi in p['verts']: p['o'].data.vertices[vi].co += local
    print('building', round(g['s0'], 1), '..', round(g['s1'], 1), 'moved', round(shift, 2), 'm along, ', round(dl, 2), 'm across')
    end_s = hs1 + shift
prev = None
end = end_s
for o in bpy.context.scene.objects:
    if o.type == 'MESH': o.data.update()
print('row ends at s', round(end, 1))
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_image_format='AUTO')
