"""The Cascade's surroundings, the user's marks of 2026-10-31
(comparaisons/cascade_amenagement_20261031/annotations_utilisateur.png, zones.json):

- green: the lot closed by the cemetery's wall (as tools/touche_claude/zone_mosquee/build.py:
  4.4 m, its texture and coping), the user's vegetal wall photo (motif_mur_vegetal.png ->
  assets/cascade_amenagement/mur_vegetal.jpg, mirrored once to tile) over its outer face;
  what stood there goes (zone.json: replace + clear; the 3 concrete fences placed in Godot
  are removed from ~/mygame/main.tscn);
- yellow: palms along the user's lines across the lawn (palmiers.props.json);
- red: a low white rectangular building behind the Cascade's entrance (kept where it is),
  on the sand (batiment_blanc.glb; its footprint in batiment.json flattens the dunes there);
- blue: sand all over: the map's ground cut out seaward of the dunes' line (zone.json cut),
  where it hid the dunes' beach (tools/build_dunes_corniche.py, rebuilt).

    blender -b --python tools/touche_claude/cascade_amenagement/build.py
"""
import json, math, sys
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/cascade_amenagement'
PARTS = ROOT / 'assets/cemetery_parts'
Z = json.loads((HERE / 'zones.json').read_text())
sys.path.insert(0, str(ROOT / 'tools'))
import dunes_lines as DL

INSET, WALL_T, WALL_H = 1.0, 0.45, 4.4
RNG = np.random.default_rng(20261031)

bpy.ops.wm.read_factory_settings(use_empty=True)


def W(x, z, y=0.0):
    return Vector((x, -z, y))                  # game (x, y, z) -> Blender


def mat(name, color=(1, 1, 1), rough=.9, metal=0., tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS = {
    'wall': mat('ca_wall', tex=PARTS / 'wall.png'),
    'coping': mat('ca_coping', tex=PARTS / 'coping.png'),
    'vegetal': mat('ca_vegetal', rough=.95, tex=OUT / 'mur_vegetal.jpg'),
    'white': mat('ca_white', (0.93, 0.93, 0.91), .7),
    'glass': mat('ca_glass', (0.10, 0.14, 0.16), .15, .6),
    'frame': mat('ca_frame', (0.25, 0.26, 0.27), .5, .5),
}
meshes = {k: bmesh.new() for k in MATS}
UVS = {k: bm.loops.layers.uv.new() for k, bm in meshes.items()}


def quad(key, vs, uvs):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(v) for v in vs])
    for l, uv in zip(f.loops, uvs): l[UVS[key]].uv = uv
    return f


def box(key, o, a, b, c, uv=1.0):
    """Box origin o, edges a, b, c (Blender vectors), planar UV per uv metres."""
    bm = meshes[key]
    vs = [bm.verts.new(o + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        face = bm.faces.new([vs[i] for i in f])
        for l in face.loops: l[UVS[key]].uv = ((l.vert.co.x + l.vert.co.y) / uv, l.vert.co.z / uv)


def ccw(P):
    P = np.array(P, float)
    a = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1]


def offset(ring, d):
    """Ring (counter-clockwise in x, z) moved d inward, mitred."""
    n = len(ring); out = []
    for i in range(n):
        p, a, b = ring[i], ring[i - 1], ring[(i + 1) % n]
        t1 = (p - a) / np.linalg.norm(p - a); t2 = (b - p) / np.linalg.norm(b - p)
        n1 = np.array([-t1[1], t1[0]]); n2 = np.array([-t2[1], t2[0]])     # (left of the way: inside)
        m = n1 + n2; m /= np.linalg.norm(m)
        out.append(p + m * d / max(.35, float(m @ n1)))
    return np.array(out)


# --- green: the closed wall ---------------------------------------------------------------------
LOT = ccw(Z['green'])
FACE = offset(LOT, INSET)                 # outer face (the street's)
BACK = offset(LOT, INSET + WALL_T)
VEG_H = WALL_H - 0.25                     # the vegetal panel under the coping
VEG_L = VEG_H * 2216 / 416                # metres per texture width (the mirrored pair)
s = 0.0
for i in range(len(FACE)):
    f1, f2 = FACE[i], FACE[(i + 1) % len(FACE)]
    b1, b2 = BACK[i], BACK[(i + 1) % len(FACE)]
    L = float(np.linalg.norm(f2 - f1)); n_out = -np.array([-(f2 - f1)[1], (f2 - f1)[0]]) / L
    y0, y1, yc = -0.3, WALL_H, WALL_H + 0.18
    u1, u2 = s / 9.0, (s + L) / 9.0
    quad('wall', [W(*f1, y0), W(*f2, y0), W(*f2, y1), W(*f1, y1)], [(u1, -0.07), (u2, -0.07), (u2, 1), (u1, 1)])      # outer face
    quad('wall', [W(*b2, y0), W(*b1, y0), W(*b1, y1), W(*b2, y1)], [(u2, -0.07), (u1, -0.07), (u1, 1), (u2, 1)])      # inner face
    fo = f1 + (f1 - b1) / WALL_T * .08; fo2 = f2 + (f2 - b2) / WALL_T * .08
    bo = b1 + (b1 - f1) / WALL_T * .08; bo2 = b2 + (b2 - f2) / WALL_T * .08
    quad('coping', [W(*fo, y1), W(*fo2, y1), W(*fo2, yc), W(*fo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
    quad('coping', [W(*bo2, y1), W(*bo, y1), W(*bo, yc), W(*bo2, yc)], [(u2, 0), (u1, 0), (u1, 1), (u2, 1)])
    quad('coping', [W(*fo, yc), W(*fo2, yc), W(*bo2, yc), W(*bo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
    quad('coping', [W(*fo, y1), W(*bo, y1), W(*bo2, y1), W(*fo2, y1)], [(u1, 0), (u1, 1), (u2, 1), (u2, 0)])
    # the vegetal panel: 4 cm proud of the outer face, from the ground to under the coping
    # (its corners mitred on the face's line moved out)
    g1 = f1 + (f1 - b1) / WALL_T * .04; g2 = f2 + (f2 - b2) / WALL_T * .04
    v1, v2 = s / VEG_L, (s + L) / VEG_L
    quad('vegetal', [W(*g1, 0.0), W(*g2, 0.0), W(*g2, VEG_H), W(*g1, VEG_H)], [(v1, 0), (v2, 0), (v2, 1), (v1, 1)])
    s += L
WALL_LEN = s


def export(keys, path, name):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    coll = bpy.context.scene.collection
    for key in keys:
        bm = meshes[key]
        if not bm.faces: continue
        me = bpy.data.meshes.new(name + '_' + key); bm.normal_update(); bm.to_mesh(me)
        me.materials.append(MATS[key])
        coll.objects.link(bpy.data.objects.new(name + '_' + key, me))
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_apply=True,
                              export_image_format='JPEG', export_jpeg_quality=90)
    print('written', path, path.stat().st_size // 1024, 'ko')


export(['wall', 'coping', 'vegetal'], OUT / 'mur_vegetal.glb', 'mur_vegetal')

# --- red: the white building, a rectangle along the shore -----------------------------------------
SW = DL.corniche_sw()
c0, c1 = SW['cascade']
pa, pb = DL.at(SW['CORN'], c0), DL.at(SW['CORN'], c1)
T = (pb - pa) / np.linalg.norm(pb - pa)             # along the corniche
N = np.array([T[1], -T[0]])
if np.dot(N, [-1, -1]) < 0: N = -N                  # toward the sea
R = np.array(Z['red'], float)
ru, rv = R @ T, R @ N
LEN, DEP, HGT = float(ru.max() - ru.min()), min(10.0, float(rv.max() - rv.min())), 3.4      # (a rectangle along the shore)
# (the user, 2026-10-31: the Cascade's entrance stays where it is, the building behind it:
# its land side 0.5 m past the frontage's 8.5 m depth, tools/place_corniche_sw.py)
v0 = float(pa @ N) + 8.5 + 0.5
o = T * float(ru.min()) + N * v0                    # land-side corner, along T and out along N
e = lambda v: Vector((v[0], -v[1], 0))
Y0 = -0.4                                           # (its foot in the sand)
box('white', W(*o, Y0), e(T * LEN), e(N * DEP), Vector((0, 0, HGT - Y0)), uv=3.0)
# parapet coping band, a little proud
box('white', W(*(o - T * .08 - N * .08), HGT), e(T * (LEN + .16)), e(N * (DEP + .16)), Vector((0, 0, .35)), uv=3.0)
# glazing on the sea face: bays 3 m wide, frames between
sea = o + N * DEP
nb = max(2, int(LEN // 3.2))
bay = (LEN - 1.2) / nb
for k in range(nb):
    a0 = sea + T * (0.6 + k * bay + 0.15)
    box('glass', W(*(a0 + N * 0.01), 0.5), e(T * (bay - 0.3)), e(N * 0.05), Vector((0, 0, 2.2)))
    box('frame', W(*(a0 + N * 0.01 - T * 0.15), 0.4), e(T * 0.15), e(N * 0.09), Vector((0, 0, 2.4)))
# the land face: a door and two windows; the two ends: one window each
land = o
mid = LEN / 2
box('glass', W(*(land - N * 0.06 + T * (mid - 1.0)), 0.0), e(T * 2.0), e(N * 0.05), Vector((0, 0, 2.4)))
for d in (-4.5, 3.0):
    box('glass', W(*(land - N * 0.06 + T * (mid + d)), 1.0), e(T * 1.5), e(N * 0.05), Vector((0, 0, 1.3)))
for end in (o - T * 0.06, o + T * (LEN + 0.01)):
    box('glass', W(*(end + N * (DEP / 2 - 1.0)), 0.9), e(T * 0.05), e(N * 2.0), Vector((0, 0, 1.4)))
export(['white', 'glass', 'frame'], OUT / 'batiment_blanc.glb', 'batiment_blanc')
foot = [o, o + T * LEN, o + T * LEN + N * DEP, o + N * DEP]
# (the Cascade's frontage too, 8.6 m deep: the sand flat under it, the coast kept straight)
cas_foot = [pa, pb, pb + N * 8.6, pa + N * 8.6]
r2 = lambda q: [[round(float(x), 2), round(float(z), 2)] for x, z in q]
json.dump({'_doc': 'the white building\'s footprint (game x, z) and the Cascade\'s frontage: the dunes are flattened under them (tools/build_dunes_corniche.py)',
           'footprint': r2(foot), 'height': HGT, 'flat': [r2(foot), r2(cas_foot)]},
          open(OUT / 'batiment.json', 'w'), indent=1)

# --- yellow: palms along the user's lines ---------------------------------------------------------
props = []
for (ax, az), (bx, bz) in Z['yellow_rows']:
    L = math.hypot(bx - ax, bz - az); n = max(2, int(round((L - 3.0) / 7.0)) + 1)
    for k in range(n):
        t = (1.5 + k * (L - 3.0) / (n - 1)) / L
        x, z = ax + (bx - ax) * t, az + (bz - az) * t
        kind = 'palm_tall_free' if (k + len(props)) % 3 == 0 else 'palm_free'
        props.append([kind, round(x + RNG.normal(0, .3), 2), 0.02, round(z + RNG.normal(0, .3), 2), round(float(RNG.uniform(0, 6.283)), 3)])
json.dump(props, open(OUT / 'palmiers.props.json', 'w'))

# --- the zone: what goes, the ground cut under the sand ------------------------------------------
# (green: the map's buildings, trees and props, the villa quarter's garden walls; the building's
# footprint: the map's ground stays, the dunes cover it. blue: the map's ground seaward of the
# dunes' line (0.4 m out) cut away in convex quads, as far as 80 m out)
CORN = SW['CORN']
blue = np.array(Z['blue'], float)
us = np.arange(0, SW['L'] + 0.01, 4.0)
P = np.array([DL.at(CORN, u) for u in us])
bt = blue @ T
inb = [i for i, p in enumerate(P) if bt.min() - 4 <= p @ T <= bt.max() + 4 and np.min(np.linalg.norm(blue - p, axis=1)) < 80]
NRM = []
for i in range(len(P)):
    a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
    t = (b - a) / np.linalg.norm(b - a); nn = np.array([t[1], -t[0]])
    NRM.append(nn if np.dot(nn, [-1, -1]) > 0 else -nn)
NRM = np.array(NRM)
cut = []
for i, j in zip(inb[:-1], inb[1:]):
    if j != i + 1: continue
    q = [P[i] + NRM[i] * 0.4, P[j] + NRM[j] * 0.4, P[j] + NRM[j] * 80, P[i] + NRM[i] * 80]
    cut.append([[round(float(x), 2), round(float(z), 2)] for x, z in q])
# (the clearing 3 m wider than the lot: the garden walls' ends just outside its corners too)
CLEAR = [[round(float(x), 2), round(float(z), 2)] for x, z in offset(LOT, -3.0)]


def inside(x, z, poly):
    c = False
    for i in range(len(poly)):
        (xi, zi), (xj, zj) = poly[i], poly[i - 1]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: c = not c
    return c


# (and the whole of each villa garden wall run reaching into it, not a run cut across:
# a thin box round each of its segments)
RUN_BOXES = []
for run in json.load(open(ROOT / 'assets/villas/anfa2/zone_villas.walls.json'))['runs']:
    P = np.array(run, float)[:, :2]
    if not any(inside(x, z, CLEAR) for x, z in P): continue
    for a, b in zip(P[:-1], P[1:]):
        t = b - a; L = np.linalg.norm(t)
        if L < 1e-3: continue
        t /= L; n = np.array([-t[1], t[0]]) * 0.6
        a, b = a - t * 0.6, b + t * 0.6
        RUN_BOXES.append([[round(float(x), 2), round(float(z), 2)] for x, z in (a - n, b - n, b + n, a + n)])
print('garden wall boxes', len(RUN_BOXES))
json.dump({'_doc': 'tools/touche_claude/cascade_amenagement/build.py: the user\'s green lot (walled) cleared; the map\'s ground cut seaward of the dunes\' line in the blue zone (the sand showed under it)',
           'replace': [Z['green']], 'clear': [CLEAR] + RUN_BOXES, 'clearTrees': [CLEAR], 'cut': cut},
          open(OUT / 'zone.json', 'w'), indent=1)
print('wall %.0f m, building %.1f x %.1f m, palms %d, cut quads %d' % (WALL_LEN, LEN, DEP, len(props), len(cut)))
