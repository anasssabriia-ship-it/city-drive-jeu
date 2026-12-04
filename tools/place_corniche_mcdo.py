"""The seafront railings past the police station, by the McDonald's, and the
small palm garden there, as the user set them (2026-10-24: red arrows on the
Godot map; 2026-10-25: railing segments placed by hand in Godot, bushes
marking the garden):
  - the beach railing: from the police station south-west along the coast,
    stopping short of the buildings by the sea (Z_TO), SET_BACK m inland of
    the coast line of assets/map/shore.png (distance to the shore, 0 on land,
    8 m pixels, sampled bilinearly), then moved out to WATER_GAP m from the
    water seen in the game (tools/corniche_mcdo_gaps.json);
  - the user's lines (tools/corniche_mcdo_user.json: the segments placed in
    Godot, their walk side): one continuous railing each, rounded where it
    turns (no sharp corner);
  - the garden by the user's bushes: a lawn with a low concrete edging east
    of the user's long line, its palms (<out>.props.json, the game's own
    palms), no other tree in it.
All of it is the railing of tools/place_corniche_sw.py
(assets/models6/garde_corps.glb's 10 m segment only: no cabinet nor lamp
pole; on a 0.45 m white wall, bent along the line, white beam).

    blender -b --python tools/place_corniche_mcdo.py -- assets/corniche_mcdo.glb

Writes <out>.glb (game coordinates: a landmark at the origin), <out>.json
(replace, noTrees: the map's trees under it all) and <out>.props.json (the
palms: in src/main.js's extraProps).
"""
import sys, os, json
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
MAP = json.load(open('assets/map/map.json'))
_im = bpy.data.images.load(os.path.abspath('assets/map/shore.png'))
_im.colorspace_settings.name = 'Non-Color'
# (Blender's rows go up: flipped to the file's, rows along +z; 1 level = 1 m)
SHORE = np.array(_im.pixels[:], np.float32).reshape(_im.size[1], _im.size[0], -1)[::-1, :, 0] * 255.0
M_PX = MAP['size'] / SHORE.shape[0]
Z_FROM, Z_TO = 245.0, 440.0          # the police station .. short of the buildings by the sea (the user's)
SET_BACK = 4.0
WATER_GAP = 5.0


def shore(x, z):
    u, v = (x - MAP['minX']) / M_PX - 0.5, (z - MAP['minZ']) / M_PX - 0.5
    i, j = int(np.floor(v)), int(np.floor(u))
    fu, fv = u - j, v - i
    s = SHORE[i:i + 2, j:j + 2]
    return (s[0, 0] * (1 - fu) + s[0, 1] * fu) * (1 - fv) + (s[1, 0] * (1 - fu) + s[1, 1] * fu) * fv


def coast(z):
    """The water's edge on row z: going west from the land, where the sea starts."""
    x = -2400.0
    while shore(x, z) < 0.5: x -= 0.25
    return np.array([x, z])


def smooth(P, k=6):
    Q = P.copy()
    for i in range(len(P)):
        Q[i] = P[max(0, i - k):i + k + 1].mean(0)
    return Q


def length(P):
    return float(sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:])))


def at(P, s):
    for a, b in zip(P, P[1:]):
        L = float(np.linalg.norm(b - a))
        if s <= L: return a + (b - a) * s / L
        s -= L
    return P[-1]


def tangent(P, s):
    a, b = at(P, max(0.0, s - 0.5)), at(P, s + 0.5)
    return (b - a) / np.linalg.norm(b - a)


def left(t):
    return np.array([-t[1], t[0]])


# --- The beach railing: its sea side west --------------------------------------------------
C = smooth(np.array([coast(z) for z in np.arange(Z_FROM, Z_TO, 1.0)]))
BEACH = []
for i, p in enumerate(C):
    a, b = C[max(0, i - 3)], C[min(len(C) - 1, i + 3)]
    n = left((b - a) / np.linalg.norm(b - a))
    if n[0] < 0: n = -n
    BEACH.append(p + n * SET_BACK)
BEACH = np.array(BEACH)
# (the sea seen in the game starts further out than shore.png's edge: moved west to it)
GAPS = np.array(json.load(open('tools/corniche_mcdo_gaps.json'))['gaps'])
BEACH[:, 0] -= np.clip(np.interp(BEACH[:, 1], GAPS[:, 0], GAPS[:, 1]) - WATER_GAP, 0, None)
BEACH = smooth(BEACH, 12)
# which side of the line is the sea (the segment's +y): +1 its left, -1 its right
beach_side = 1 if left(tangent(BEACH, 1.0))[0] < 0 else -1


# --- The user's lines: their segments joined (ends that touch or overlap), rounded -----------
def user_line(chain):
    pts = [np.array(chain[0]['a'])]
    for g, h in zip(chain, chain[1:]):
        pts.append((np.array(g['b']) + np.array(h['a'])) / 2)
    pts.append(np.array(chain[-1]['b']))
    P = np.array(pts)
    # every 0.5 m, then averaged over +-6 m: the turns rounded, the ends kept
    L = length(P)
    D = np.array([at(P, s) for s in np.arange(0, L, 0.5)] + [P[-1]])
    R = D.copy()
    k = 12
    for i in range(len(D)):
        h = min(k, i, len(D) - 1 - i)                     # (symmetric near the ends)
        R[i] = D[i - h:i + h + 1].mean(0)
    # the walk side as placed in Godot: the sea side (+y) is the other one
    walk = np.array(chain[0]['walk'])
    side = -1 if np.dot(left(tangent(R, 1.0)), walk) > 0 else 1
    return R, side


USER = json.load(open('tools/corniche_mcdo_user.json'))
chains, cur = [], []
for g in [g for c in USER['chains'] for g in c]:
    if g['a'][0] > 0: continue                            # (the model kept aside in A_placer)
    if cur and np.linalg.norm(np.array(cur[-1]["b"]) - np.array(g["a"])) < 4.5: cur.append(g)
    else:
        if cur: chains.append(cur)
        cur = [g]
chains.append(cur)
LINES = [(BEACH, beach_side)] + [user_line(c) for c in chains]

# --- The railing ------------------------------------------------------------------------------
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('assets/models6/garde_corps.glb'))
rail = [o for o in bpy.data.objects if o not in before]
seg = next(o for o in rail if o.name == 'segment')
for o in [o for o in rail if o.parent is None and o.name != 'segment']:
    for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch)

WALL_H = 0.45
bm = bmesh.new()
r = bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(10.0, 0.60, WALL_H + 0.30), verts=r['verts'])
bmesh.ops.translate(bm, vec=(5.0, 0.20, (WALL_H + 0.30) / 2 - 0.30), verts=r['verts'])
uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    f.normal_update(); n = f.normal
    for l in f.loops:
        c = l.vert.co
        l[uv].uv = ((c.x if abs(n.x) < 0.5 else c.y) / 2.0, (c.z if abs(n.z) < 0.5 else c.y) / 2.0)
wme = bpy.data.meshes.new('gc_wall'); bm.to_mesh(wme); bm.free()
post = next(c for c in seg.children_recursive if c.type == 'MESH' and 'post' in c.name)
wme.materials.append(post.data.materials[0])
wall = bpy.data.objects.new('gc_wall', wme); bpy.context.scene.collection.objects.link(wall)
wall.parent = seg
for ch in seg.children:
    if ch is not wall: ch.location.z += WALL_H
WHITE = post.data.materials[0].copy(); WHITE.name = 'gc_white_wall'
_b = WHITE.node_tree.nodes.get('Principled BSDF')
for l in list(WHITE.node_tree.links):
    if _b and l.to_socket == _b.inputs['Base Color'] and l.from_node.type == 'TEX_IMAGE':
        im = l.from_node.image; w_, h_ = im.size
        px = np.array(im.pixels[:], np.float32).reshape(h_, w_, 4)
        px[..., :3] = np.clip(px[..., :3] / max(1e-3, float(px[..., :3].mean())) * 0.92, 0, 1)
        im2 = bpy.data.images.new('gc_white_wall', w_, h_); im2.pixels.foreach_set(px.ravel()); im2.pack()
        l.from_node.image = im2

k = 0


def bend(P, side, s_lo, s_hi):
    """The segment bent along the line from s_lo to s_hi, its +y on the line's side `side`."""
    global k
    seg.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
    for ch in [c for c in seg.children_recursive if c.type == 'MESH']:
        me = ch.data.copy()
        mw = ch.matrix_world.copy()
        for v in me.vertices:
            q = mw @ v.co
            sp = s_lo + (q.x / 10.0) * (s_hi - s_lo)
            p = at(P, sp)
            n = left(tangent(P, sp)) * side
            v.co = Vector((p[0] + n[0] * q.y, -(p[1] + n[1] * q.y), q.z))
        if 'concrete' in ch.name or 'wall' in ch.name:
            me.materials.clear(); me.materials.append(WHITE)
        o = bpy.data.objects.new(f'rail_{k}_{ch.name}', me); bpy.context.scene.collection.objects.link(o)
    k += 1


for P, side in LINES:
    L = length(P)
    n_seg = max(1, round(L / 10.0))
    for i in range(n_seg):
        bend(P, side, i * L / n_seg, (i + 1) * L / n_seg)
for o in list(seg.children_recursive) + [seg]: bpy.data.objects.remove(o)
print('RAIL %d segments: %s' % (k, ', '.join('%.0f m' % length(P) for P, _ in LINES)))

# --- The garden: east of the user's long line, from its turn to past the last bush -------------
LONG, long_side = max(LINES[1:], key=lambda l: length(l[0]))
s_turn = max(np.arange(0, length(LONG), 0.5), key=lambda s: at(LONG, s)[0])   # (its east-most point)
G_FROM, G_TO, G_IN, G_OUT = s_turn + 2.0, s_turn + 72.0, 1.5, 14.0
east = 1 if left(tangent(LONG, G_FROM + 10.0))[0] > 0 else -1     # (the bushes' side: east)
edge_in, edge_out = [], []
for s in np.arange(G_FROM, G_TO + 0.1, 2.0):
    p, n = at(LONG, s), left(tangent(LONG, s)) * east
    edge_in.append(p + n * G_IN); edge_out.append(p + n * G_OUT)
GARDEN = np.array(edge_in + edge_out[::-1])
# the lawn (a flat slab 3 cm up, the city's grass) and its 15 cm edging
bm = bmesh.new()
vs = [bm.verts.new((x, -z, 0.03)) for x, z in GARDEN]
face = bm.faces.new(vs)
bmesh.ops.triangulate(bm, faces=[face])
uvl = bm.loops.layers.uv.verify()
for f in bm.faces:
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 4.0, l.vert.co.y / 4.0)
lawn_me = bpy.data.meshes.new('garden_lawn'); bm.to_mesh(lawn_me); bm.free()
grass = bpy.data.materials.new('garden_grass'); grass.use_nodes = True
tex = grass.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg'))
bsdf = grass.node_tree.nodes['Principled BSDF']
grass.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.95
lawn_me.materials.append(grass)
lawn = bpy.data.objects.new('garden_lawn', lawn_me); bpy.context.scene.collection.objects.link(lawn)
bm = bmesh.new()
ring = list(GARDEN) + [GARDEN[0]]
for a, b in zip(ring, ring[1:]):
    d = b - a; Ld = float(np.linalg.norm(d))
    if Ld < 0.05: continue
    nn = left(d / Ld) * 0.075
    q = [a - nn, b - nn, b + nn, a + nn]
    lo = [bm.verts.new((x, -z, 0.0)) for x, z in q]
    hi = [bm.verts.new((x, -z, 0.15)) for x, z in q]
    bm.faces.new(hi)
    for i in range(4): bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
edge_me = bpy.data.meshes.new('garden_edging'); bm.to_mesh(edge_me); bm.free()
edge_me.materials.append(WHITE)
edging = bpy.data.objects.new('garden_edging', edge_me); bpy.context.scene.collection.objects.link(edging)

# its palms: two staggered rows, clear of the user's bushes
BUSHES = np.array([[-2698.06, 453.66], [-2710.86, 473.99], [-2725.81, 497.40]])
palms = []
for off, start in [(5.0, 4.0), (10.5, 8.5)]:
    for s in np.arange(G_FROM + start, G_TO - 2.0, 9.0):
        p = at(LONG, s) + left(tangent(LONG, s)) * east * off
        if np.min(np.linalg.norm(BUSHES - p, axis=1)) > 3.5:
            palms.append(['palm_tall_free' if len(palms) % 3 == 0 else 'palm_free', round(float(p[0]), 2), 0.0, round(float(p[1]), 2), 0.0])
base = os.path.splitext(out)[0]
json.dump(palms, open(base + '.props.json', 'w'))
print('GARDEN %.0f m2, %d palms' % (0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))), len(palms)))

for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out)


# --- What it replaces: the map's trees under the railings and in the garden ---------------------
def strip(P, side):
    L = length(P)
    front, back = [], []
    for s in np.linspace(0, L, int(L / 5) + 2):
        p, n = at(P, s), left(tangent(P, s)) * side
        front.append(p + n * 0.9); back.append(p - n * 0.6)
    return [[round(float(x), 2), round(float(z), 2)] for x, z in front + back[::-1]]


polys = [strip(P, side) for P, side in LINES] + [[[round(float(x), 2), round(float(z), 2)] for x, z in GARDEN]]
json.dump({'_doc': "tools/place_corniche_mcdo.py: the seafront railings by the McDonald's and the palm garden",
           'replace': polys, 'noTrees': True}, open(base + '.json', 'w'), indent=1)
