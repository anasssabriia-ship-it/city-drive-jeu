"""The hotel Bellevue over the whole lot the user marked (2026-11-01): from the street south of it to the
commissariat, west of the north-south street before Val d'Anfa.

- the hotel itself (assets/godot/hotel_bellevue_3d_v2.glb, placed in Godot) turned 90 degrees
  counter-clockwise (the user: as the reference picture), at the lot's south end, its back on the
  south street, its courtyard and entrance toward the north; its new matrix in zone.json
  (hotelMatrix: src/main.js puts it in place of the Godot one);
- north of it to the commissariat, white buildings like it (its own materials: plaster, photo windows,
  blue sills, white sunshades, the beige restaurant floor): two blocks along the street, a low link,
  the last block widened to the commissariat's side (glued to it);
- a second entrance by the commissariat, on the street: the hotel's own entrance, canopy, signs,
  letters, flags and planters copied there.

The lot's frame (game x, z): O on the street's west edge at the south street; D north along the
street; Wd west, into the lot (the sidewalks' edges read off the map's tile: x = -4140 - 0.45 (1340 - z)).

    blender -b --python tools/touche_claude/bellevue_extension/build.py
"""
import json, math, os
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'assets/bellevue_extension'; OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

O = np.array([-4138.5, 1344.5])
# (2026-11-01, the user: the hotels pushed back for the corniche's sidewalk along the street,
# tools/build_corniche_ain_diab.py with tools/corniche_ain_diab_sud_cfg.json: the lot SHIFT m in x,
# 12.5 m off the street, the commissariat with it: 'moves' in zone.json, src/main.js)
SHIFT = np.array([-13.7, 0.0])
O = O + SHIFT
D = np.array([-0.41, -0.913]); D /= np.linalg.norm(D)          # (north, along the street)
Wd = np.array([D[1], -D[0]])                                    # (west, into the lot)
SX, SY, SZ = 1.3, 1.4, 1.3                                      # (the hotel's scale: about the Godot one)
U_HOTEL = 0.5 + 20.4 * SZ                                        # (its back 0.5 m off the south street)


def G(u, w):
    p = O + D * u + Wd * w; return p                            # lot (u, w) -> game (x, z)


def B(u, w, y):
    p = G(u, w); return Vector((float(p[0]), -float(p[1]), float(y)))   # -> Blender


# --- the hotel's new matrix (three.js, column-major): model x -> west, y up, z (its front) -> north --------
T = G(U_HOTEL, 0.5)
hotel_matrix = [Wd[0] * SX, 0, Wd[1] * SX, 0, 0, SY, 0, 0, D[0] * SZ, 0, D[1] * SZ, 0, round(float(T[0]), 3), 0.0, round(float(T[1]), 3), 1]

# --- the hotel's materials and its entrance pieces (its model, Blender: x, -z (gltf), y up) ------------------
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/godot/hotel_bellevue_3d_v2.glb'))
src = {o.name.split('.')[0]: o for o in bpy.context.scene.objects if o.type == 'MESH'}
for o in src.values():
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)


def mat_of(name, i=0):
    return src[name].data.materials[i]


M_WALL, M_GLASS, M_SILL = mat_of('Murs'), mat_of('Vitrages'), mat_of('Appuis')
M_TOP = mat_of('Acroteres'); M_BAND = mat_of('Bandeaux'); M_BEIGE = mat_of('Restaurant')
M_STONE, M_COPE, M_RAIL = mat_of('Cloture', 0), mat_of('Cloture', 1), mat_of('Cloture_bleue')
M_LAMP, M_HEDGE, M_PAVE = mat_of('Luminaires'), mat_of('Vegetation', 0), mat_of('Parvis')
M_LAWN = bpy.data.materials.new('Pelouse_jardin'); M_LAWN.use_nodes = True
_t = M_LAWN.node_tree.nodes.new('ShaderNodeTexImage'); _t.image = bpy.data.images.load(str(ROOT / 'assets/textures/road/grass.jpg'))
M_LAWN.node_tree.links.new(_t.outputs['Color'], M_LAWN.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
print('materials', [m.name for m in (M_WALL, M_GLASS, M_SILL, M_TOP, M_BAND, M_BEIGE, M_STONE, M_COPE, M_RAIL, M_LAMP, M_HEDGE, M_PAVE)])
MATS = [M_WALL, M_GLASS, M_SILL, M_TOP, M_BAND, M_BEIGE, M_STONE, M_COPE, M_RAIL, M_LAMP, M_HEDGE, M_PAVE, M_LAWN]
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()


def quad(vs, uvs, mi, outward):
    f = bm.faces.new([bm.verts.new(v) for v in vs]); f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    f.normal_update()
    if f.normal.dot(outward) < 0: f.normal_flip()


def box(u0, u1, w0, w1, y0, y1, mi, uv=3.0):
    """An axis box in the lot's frame, its six faces (outward), UVs planar per uv m."""
    cs = [(u0, w0), (u1, w0), (u1, w1), (u0, w1)]
    out = [(-Wd), D, Wd, -D]                                      # (faces: w0 side east, u1 north, w1 west, u0 south)
    for k in range(4):
        (ua, wa), (ub, wb) = cs[k], cs[(k + 1) % 4]
        n = {0: -Wd, 1: D, 2: Wd, 3: -D}[k]
        L = abs(ub - ua) + abs(wb - wa)
        quad([B(ua, wa, y0), B(ub, wb, y0), B(ub, wb, y1), B(ua, wa, y1)], [(0, y0 / uv), (L / uv, y0 / uv), (L / uv, y1 / uv), (0, y1 / uv)], mi,
             Vector((float(n[0]), -float(n[1]), 0)))
    quad([B(u, w, y1) for u, w in cs], [(u / uv, w / uv) for u, w in cs], mi, Vector((0, 0, 1)))
    quad([B(u, w, y0) for u, w in cs], [(u / uv, w / uv) for u, w in cs], mi, Vector((0, 0, -1)))


def ribbon_face(side, a0, a1, fixed, floors, h_floor, base):
    """Window ribbons on a face: side 'E' (w = fixed, along u), 'N'/'S' (u = fixed, along w); per floor a
    glass band 1.7 m high, a blue sill under it, a white sunshade over it (0.45 m out)."""
    for f in range(floors):
        y = base + f * h_floor
        g0, g1 = y + 0.85, y + 2.55
        if side == 'E':
            n = -Wd; o = fixed - 0.02
            P = lambda a, yy, d=0.0: B(a, o - d, yy)
        elif side == 'W':
            n = Wd; o = fixed + 0.02
            P = lambda a, yy, d=0.0: B(a, o + d, yy)
        elif side == 'N':
            n = D; o = fixed + 0.02
            P = lambda a, yy, d=0.0: B(o + d, a, yy)
        else:
            n = -D; o = fixed - 0.02
            P = lambda a, yy, d=0.0: B(o - d, a, yy)
        nv = Vector((float(n[0]), -float(n[1]), 0))
        L = a1 - a0
        quad([P(a0, g0), P(a1, g0), P(a1, g1), P(a0, g1)], [(0, 0), (L / 1.6, 0), (L / 1.6, 1), (0, 1)], 1, nv)
        quad([P(a0, g0 - .22, .06), P(a1, g0 - .22, .06), P(a1, g0, .06), P(a0, g0, .06)], [(0, 0), (L, 0), (L, .1), (0, .1)], 2, nv)
        quad([P(a0, g1 + .25, .45), P(a1, g1 + .25, .45), P(a1, g1 + .25, 0), P(a0, g1 + .25, 0)], [(0, 0), (L, 0), (L, .2), (0, .2)], 3, nv)
        quad([P(a0, g1 + .13, .45), P(a1, g1 + .13, .45), P(a1, g1 + .25, .45), P(a0, g1 + .25, .45)], [(0, 0), (L, 0), (L, .05), (0, .05)], 3, nv)


H_FLOOR, BASE, FLOORS = 3.55, 4.4, 3
TOP = BASE + FLOORS * H_FLOOR + 0.9                              # (16.0 m: about the hotel's wings scaled)
# (the user, 2026-11-01: back from the street as the hotel's wing facing the same way, a garden before them,
# the hotel's fence along the street joined to its own)
U_FENCE0 = U_HOTEL + 5.2 * SZ                                    # (the hotel's front fence, gltf z 5.2)
W_FENCE = 0.5 - 0.3 * SX                                         # (its side fence along the street, gltf x -0.3)
U_A0, U_A1 = U_FENCE0 + 6.0, 84.0                                # (block A: 6 m after the hotel's courtyard)
U_B0, U_B1 = 89.0, 132.6                                         # (block B, to the commissariat: glued to it)
W0 = 0.5 + 15.5 * SX                                             # (the street face of the hotel's other wing)
W1 = W0 + 16.0
for (u0, u1, h) in ((U_A0, U_A1, TOP), (U_B0, U_B1, TOP + 1.0)):
    box(u0, u1, W0, W1, 0.0, 4.2, 5)                             # (the beige ground floor, as the restaurant's)
    box(u0, u1, W0 + .15, W1 - .15, 4.2, h, 0)                    # (the white floors over it)
    box(u0 - .1, u1 + .1, W0 - .1, W1 + .1, h, h + .35, 3)        # (the coping)
    box(u0 - .2, u1 + .2, W0 - .25, W1 + .25, 4.05, 4.4, 4)        # (the band over the ground floor)
    ribbon_face('E', u0 + 1.2, u1 - 1.2, W0 + .15, FLOORS, H_FLOOR, BASE)
    ribbon_face('W', u0 + 1.2, u1 - 1.2, W1 - .15, FLOORS, H_FLOOR, BASE)
    ribbon_face('S', W0 + 1.5, W1 - 1.5, u0, FLOORS, H_FLOOR, BASE)
    ribbon_face('N', W0 + 1.5, W1 - 1.5, u1, FLOORS, H_FLOOR, BASE)
    # ground floor: shop windows on the street side between pillars
    for a in np.arange(u0 + 1.5, u1 - 2.5, 4.0):
        n = -Wd; nv = Vector((float(n[0]), -float(n[1]), 0))
        quad([B(a, W0 - .02, .6), B(a + 2.8, W0 - .02, .6), B(a + 2.8, W0 - .02, 3.4), B(a, W0 - .02, 3.4)], [(0, 0), (1.75, 0), (1.75, 1), (0, 1)], 1, nv)
# the link between the blocks: lower, set back
box(U_A1, U_B0, W0 + 2.0, W1 - 2.0, 0.0, 8.0, 0)
box(U_A1 - .1, U_B0 + .1, W0 + 1.9, W1 - 1.9, 8.0, 8.3, 3)
ribbon_face('E', U_A1 + .6, U_B0 - .6, W0 + 2.0, 1, H_FLOOR, 4.0)
U_ENT = 121.0                                                    # (the second entrance, near the commissariat)
GATE = (U_ENT - 2.6, U_ENT + 2.6)

# --- the fence along the street, as the hotel's (scaled as it): beige stone wall and coping, blue railing,
# pillars every 2.5 m with a white globe lamp on every other one; open at the gate ------------------------------
YW, YC, YR, YP = 0.7 * SY, 0.76 * SY, 1.73 * SY, 1.9 * SY
pillars = list(np.arange(U_FENCE0, U_B1 + 0.01, 2.5))
for k, (a, b) in enumerate(zip(pillars, pillars[1:])):
    if b > GATE[0] and a < GATE[1]: continue
    box(a + .2, b - .2, W_FENCE - .15, W_FENCE + .15, 0, YW, 6)
    box(a + .2, b - .2, W_FENCE - .2, W_FENCE + .2, YW, YC, 7)
    for y in (YW + .45, YW + .9, YR - .06):
        box(a + .2, b - .2, W_FENCE - .03, W_FENCE + .03, y, y + .06, 8, uv=.5)
    for c in np.arange(a + .45, b - .3, .55):
        box(c, c + .04, W_FENCE - .02, W_FENCE + .02, YC, YR - .06, 8, uv=.5)
for k, a in enumerate(pillars):
    if GATE[0] - .3 < a < GATE[1] + .3: continue
    box(a - .22, a + .22, W_FENCE - .22, W_FENCE + .22, 0, YP, 6)
    box(a - .27, a + .27, W_FENCE - .27, W_FENCE + .27, YP, YP + .1, 7)
    if k % 2 == 0:
        m = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.28)
        c = B(a, W_FENCE, YP + .38)
        for v in m['verts']: v.co += c
        for f in {f for v in m['verts'] for f in v.link_faces}: f.material_index = 9
# the hedge inside the fence, as the hotel's
for a, b in ((U_FENCE0 + .3, GATE[0] - .3), (GATE[1] + .3, U_B1 - .3)):
    box(a, b, W_FENCE + .5, W_FENCE + 1.4, 0, 1.55, 10, uv=1.0)
# the garden: lawn, the path from the gate to the entrance (the hotel's beige paving)
box(U_FENCE0 + .2, U_B1, W_FENCE + .2, W0 - .1, -.2, .05, 12)
box(GATE[0], GATE[1], W_FENCE - .3, W0 + .05, -.2, .08, 11)
box(U_A0 - 1.5, U_B1, W0 - 2.0, W0 + .05, -.2, .08, 11)             # (a paved walk along the buildings)

me = bpy.data.meshes.new('Extension'); bm.normal_update(); bm.to_mesh(me); bm.free()
for m in MATS: me.materials.append(m)
ext = bpy.data.objects.new('Extension_blanche', me); bpy.context.scene.collection.objects.link(ext)

# --- the second entrance: the hotel's own pieces copied onto block B's street face near the commissariat ------
# model (Blender x, y = -gltf z, z up): its entrance on the courtyard face of the hotel wing, gltf z = -9.5
# facing +z (Blender -y); copied so that the model's +x runs north (D), its front (+gltf z) east (-Wd)
PIECES = ['Entree', 'Escalier', 'Enseignes', 'Caissons_enseignes', 'Textes_enseignes', 'Drapeaux', 'Jardinieres',
          'Zellige', 'Poignees', 'Store_restaurant']
cx, cz = 11.6, -9.5                                              # (the entrance's middle, gltf x, z)


def lot_to_blender(u, w):
    p = G(u, w); return np.array([p[0], -p[1]])


dxu = lot_to_blender(U_ENT + 1, W0) - lot_to_blender(U_ENT, W0)            # (1 m north, Blender)
dxw = lot_to_blender(U_ENT, W0 + 1) - lot_to_blender(U_ENT, W0)            # (1 m west into the lot)
origin = lot_to_blender(U_ENT, W0)
# x_b -> u = U_ENT + (x_b - cx) * SX ; y_b (= -gltf z) -> w = W0 + (y_b - (-cz)) * SZ (gltf z = cz on the face: y_b = 9.5)
col_x = dxu * SX; col_y = dxw * SZ
t = origin - col_x * cx - col_y * (-cz)
Mx = Matrix(((col_x[0], col_y[0], 0, t[0]), (col_x[1], col_y[1], 0, t[1]), (0, 0, SY, 0), (0, 0, 0, 1)))
# the gate: the hotel's entrance pillars and panels (on its front fence, gltf z 5.2) at the fence's gap
t2 = lot_to_blender(U_ENT, W_FENCE) - col_x * cx - col_y * (-5.2)
Mg = Matrix(((col_x[0], col_y[0], 0, t2[0]), (col_x[1], col_y[1], 0, t2[1]), (0, 0, SY, 0), (0, 0, 0, 1)))
copies = []
for name in ('Piliers_entree', 'Panneaux_entree'):
    c = src[name].copy(); c.data = src[name].data.copy(); bpy.context.scene.collection.objects.link(c)
    c.data.transform(Mg); c.name = 'Portail_' + name; copies.append(c)
for name in PIECES:
    if name not in src: continue
    c = src[name].copy(); c.data = src[name].data.copy(); bpy.context.scene.collection.objects.link(c)
    c.data.transform(Mx); c.name = 'Entree2_' + name
    if Mx.determinant() < 0: c.data.flip_normals()
    copies.append(c)
print('second entrance', [c.name for c in copies], 'det', round(Mx.determinant(), 3))
for o in src.values(): bpy.data.objects.remove(o)

bpy.ops.export_scene.gltf(filepath=str(OUT / 'extension.glb'), export_format='GLB', export_image_format='AUTO')
print('written', os.path.getsize(OUT / 'extension.glb') // 1024, 'ko')

# --- the zone: the map's buildings and trees off the lot; the hotel's matrix ------------------------------------------
def poly(u0, u1, w0, w1):
    return [[round(float(c[0]), 2), round(float(c[1]), 2)] for c in (G(u0, w0), G(u1, w0), G(u1, w1), G(u0, w1))]
lot = poly(0, U_B1, -.5, W1 + .5)
blocks = [poly(U_A0 - 2, U_A1, W0 - 2, W1 + .5), poly(U_A1, U_B1, W0 - 2, W1 + .5)]
json.dump({'_doc': 'tools/touche_claude/bellevue_extension: the hotel Bellevue turned and its white extension over the lot to the commissariat',
           'replace': [lot], 'noTrees': True, 'clearTrees': blocks,
           'hotel': {'url': 'assets/godot/hotel_bellevue_3d_v2.glb', 'at': [-4150.138, 1334.723], 'matrix': hotel_matrix},
           'moves': [{'url': 'assets/godot/commissariat_3d_v2.glb', 'at': [-4211.0, 1230.0], 'by': [float(SHIFT[0]), float(SHIFT[1])]}]},
          open(OUT / 'zone.json', 'w'))
# the garden's trees: the villas' ficus (as along the Megarama railing), two rows, off the path
trees, rng = [], np.random.default_rng(1101)
for row, w in enumerate((W_FENCE + 5.5, W_FENCE + 13.0)):
    for k, u in enumerate(np.arange(U_FENCE0 + 5 + row * 4.5, U_B1 - 3, 9.0)):
        if GATE[0] - 3 < u < GATE[1] + 3: continue
        p = G(u + rng.uniform(-1, 1), w + rng.uniform(-.8, .8))
        trees.append(['ficus_villa_free' if k % 3 else 'ficus_villa_small_free', round(float(p[0]), 2), 0.05, round(float(p[1]), 2), round(float(rng.uniform(0, 6.28)), 3)])
json.dump(trees, open(OUT / 'jardin.props.json', 'w'))
print('hotel matrix', hotel_matrix, '| garden trees', len(trees), '| fence %.0f m' % (U_B1 - U_FENCE0))
