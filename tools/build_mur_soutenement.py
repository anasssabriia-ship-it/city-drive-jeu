"""The stone retaining wall of the user's picture
tools/reality/sources/models9/mur_soutenement.jpeg (Gemini image, 2026-10-25),
60 m of it, for the user to place by hand in Godot (A_placer):
  - six 10 m panels of ochre stone, 6.5 m high stepping down 0.5 m each
    (the picture's scale from its bollards, ~1 m), every other one 3 cm
    proud, faced with the picture's two nearest panels straightened
    (tools/prep_mur_soutenement_tex.py), their top 1.2 m (the stained
    coping) kept whatever the panel's height;
  - behind it the planted terrace: soil at the panels' tops, the picture's
    plants as cut-out cards in two rows, and palms (the game's palm models:
    two Canary palms, two tall Washingtonias);
  - in front the walk (3.5 m, grey pavers, a 15 cm curb): the Ain Diab
    bollards every 4 m, a Canary palm in its pit, the tall dark lamp pole
    and the two signs.
Model frame (Blender): x along the wall (-30..30), -y toward the street,
z up; the origin at the foot of the wall's middle.

    blender -b --python tools/build_mur_soutenement.py -- <out.glb>
"""
import sys, os, math
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
TEX = os.path.abspath('assets/models9/mur_soutenement')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

PANEL_L, N_PANELS, H0, STEP = 10.0, 6, 6.5, 0.5
X0 = -PANEL_L * N_PANELS / 2
TEX_H, TOP_BAND = 6.5, 1.2
WALK = 3.5


def material(name, image=None, color=(0.8, 0.8, 0.8), rough=0.9, alpha=False, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(TEX, image) if not os.path.isabs(image) else image)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            # (cut-out: glTF MASK through a Math ROUND node)
            r = m.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0])
            m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m.use_backface_culling = False
    else:
        b.inputs['Base Color'].default_value = (*color, 1)
    return m


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def quad(bm, uvl, pts, uvs, mi=0):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f


# --- The wall -----------------------------------------------------------------------------------
stone = [material('mur_panel_a', 'panel_a.jpg', rough=0.92), material('mur_panel_b', 'panel_b.jpg', rough=0.92)]
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
T = 0.6                                                      # thickness
for i in range(N_PANELS):
    x0, x1 = X0 + i * PANEL_L, X0 + (i + 1) * PANEL_L
    h = H0 - i * STEP
    y = -0.03 if i % 2 else 0.0                              # (every other panel proud)
    mi = i % 2
    flip = i in (2, 5)                                       # (mirrored: not twice the same stones)
    u0, u1 = (1.0, 0.0) if flip else (0.0, 1.0)
    vb = (h - TOP_BAND) / TEX_H                              # the body: the picture's lower part
    vt = (TEX_H - TOP_BAND) / TEX_H                          # the coping band: its top 1.2 m
    zb = h - TOP_BAND
    # front: body and coping band
    quad(bm, uvl, [(x0, y, 0), (x1, y, 0), (x1, y, zb), (x0, y, zb)], [(u0, 0), (u1, 0), (u1, vb), (u0, vb)], mi)
    quad(bm, uvl, [(x0, y, zb), (x1, y, zb), (x1, y, h), (x0, y, h)], [(u0, vt), (u1, vt), (u1, 1), (u0, 1)], mi)
    # top (the coping seen from above: the band's top rows)
    quad(bm, uvl, [(x0, y, h), (x1, y, h), (x1, y + T, h), (x0, y + T, h)], [(u0, 0.97), (u1, 0.97), (u1, 1), (u0, 1)], mi)
    # ends (the step down to the next panel, the 3 cm offsets)
    for xe, sgn in ((x0, -1), (x1, 1)):
        pts = [(xe, y, 0), (xe, y + T, 0), (xe, y + T, h), (xe, y, h)]
        if sgn < 0: pts = pts[::-1]
        quad(bm, uvl, pts, [(0, 0), (0.06, 0), (0.06, h / TEX_H), (0, h / TEX_H)], mi)
wall = obj('mur', bm, stone)
bmesh_fix = wall.data
bmesh_fix.validate()

# --- The terrace behind: soil at each panel's top, 7 m deep -----------------------------------
soil = material('mur_terrace', os.path.abspath('assets/textures/road/grass.jpg'), rough=1.0)
soil.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.3, 0.22, 1)
tex = next(n for n in soil.node_tree.nodes if n.type == 'TEX_IMAGE')
mix = soil.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
mix.inputs['Factor'].default_value = 0.6
soil.node_tree.links.new(tex.outputs['Color'], mix.inputs['A'])
mix.inputs['B'].default_value = (0.55, 0.45, 0.3, 1)
soil.node_tree.links.new(mix.outputs['Result'], soil.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
DEPTH = 7.0
for i in range(N_PANELS):
    x0, x1 = X0 + i * PANEL_L, X0 + (i + 1) * PANEL_L
    z = H0 - i * STEP - 0.15
    quad(bm, uvl, [(x0, T, z), (x1, T, z), (x1, T + DEPTH, z), (x0, T + DEPTH, z)],
         [(x0 / 4, 0), (x1 / 4, 0), (x1 / 4, DEPTH / 4), (x0 / 4, DEPTH / 4)])
    # the step between two terraces, and the back
    if i < N_PANELS - 1:
        quad(bm, uvl, [(x1, T, z), (x1, T + DEPTH, z), (x1, T + DEPTH, z - STEP), (x1, T, z - STEP)],
             [(0, 0), (DEPTH / 4, 0), (DEPTH / 4, 0.1), (0, 0.1)])
    quad(bm, uvl, [(x1, T + DEPTH, z), (x0, T + DEPTH, z), (x0, T + DEPTH, 0), (x1, T + DEPTH, 0)],
         [(0, 0), (2.5, 0), (2.5, 1), (0, 1)])
obj('mur_terrasse', bm, [soil])

# --- Plants: the picture's cut-outs as cards, two rows ----------------------------------------
# (name, width m, height m): the crops at ~100, ~95 and ~54 px/m on the picture
CARDS = {'plants_left': (10.6, 5.9), 'plants_mid': (10.1, 4.5), 'plants_right': (8.7, 9.3)}
card_mats = {n: material('mur_' + n, n + '.png', rough=0.85, alpha=True) for n in CARDS}
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
order = ['plants_left', 'plants_mid', 'plants_right', 'plants_mid', 'plants_left', 'plants_right', 'plants_mid']
mi_of = {n: k for k, n in enumerate(CARDS)}
x = X0 - 1.0
k = 0
while x < -X0:
    n = order[k % len(order)]
    w, hgt = CARDS[n]
    for row, (dy, shift, sc) in enumerate(((0.9, 0.0, 1.0), (3.2, w * 0.45, 0.85))):
        xa = x + shift
        xb = xa + w * sc
        if xa > -X0: continue
        i = min(N_PANELS - 1, max(0, int((xa - X0) // PANEL_L)))
        z0 = H0 - i * STEP - 0.25                             # (its foot just behind the coping)
        flip = (k + row) % 2 == 1
        u0, u1 = (1, 0) if flip else (0, 1)
        quad(bm, uvl, [(xa, T + dy, z0), (xb, T + dy, z0), (xb, T + dy, z0 + hgt * sc), (xa, T + dy, z0 + hgt * sc)],
             [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], mi_of[n])
    x += w * 0.8
    k += 1
obj('mur_plantes', bm, list(card_mats.values()))


# --- The game's palms -----------------------------------------------------------------------------
def import_palm(path, height):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    # (only its nearest level of detail)
    def chain(o):
        while o: yield o; o = o.parent
    meshes = [o for o in new if o.type == 'MESH']
    lod0 = [o for o in meshes if any(p.name.startswith('lod0') for p in chain(o))] or meshes
    for o in new:
        if o not in lod0: bpy.data.objects.remove(o)
    lo = min((o.matrix_world @ Vector(c)).z for o in lod0 for c in o.bound_box)
    hi = max((o.matrix_world @ Vector(c)).z for o in lod0 for c in o.bound_box)
    # baked into its meshes, standing on its origin
    s = height / (hi - lo)
    for o in lod0:
        o.data = o.data.copy()
        o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((0, 0, -lo)) @ o.matrix_world)
        o.parent = None; o.matrix_world = Matrix.Identity(4)
    return lod0


def plant(protos, x, y, z, yaw):
    for p in protos:
        c = p.copy(); scene.collection.objects.link(c)
        c.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z')


canary = import_palm('assets/plants/palm_tree_tall.glb', 10.5)
washi = import_palm('assets/plants/palm_la.glb', 15.0)
for x, y, protos, yaw in [(-14, 3.4, canary, 0.4), (6, 4.6, washi, 1.3), (12, 2.8, canary, 2.1), (22, 5.0, washi, 0.2)]:
    i = min(N_PANELS - 1, int((x - X0) // PANEL_L))
    plant(protos, x, y, H0 - i * STEP - 0.15, yaw)
plant(canary, 8.5, -1.6, 0.15, 3.0)                          # (in the walk, as in the picture)
for o in canary + washi: bpy.data.objects.remove(o)

# --- The walk ---------------------------------------------------------------------------------------
pav = material('mur_trottoir', os.path.abspath('assets/textures/sidewalk/paving_grey.jpg'), rough=0.9)
curb = material('mur_bordure', os.path.abspath('assets/textures/sidewalk/curb_grey.jpg'), rough=0.9)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
xa, xb = X0, -X0
quad(bm, uvl, [(xa, -WALK, 0.15), (xb, -WALK, 0.15), (xb, 0, 0.15), (xa, 0, 0.15)],
     [(xa / 3, 0), (xb / 3, 0), (xb / 3, WALK / 3.09), (xa / 3, WALK / 3.09)])
quad(bm, uvl, [(xa, -WALK, 0), (xb, -WALK, 0), (xb, -WALK, 0.15), (xa, -WALK, 0.15)],
     [(xa / 3, 0), (xb / 3, 0), (xb / 3, 1), (xa / 3, 1)], 1)
for xe, sgn in ((xa, -1), (xb, 1)):
    pts = [(xe, -WALK, 0), (xe, 0, 0), (xe, 0, 0.15), (xe, -WALK, 0.15)]
    quad(bm, uvl, pts[::-1] if sgn < 0 else pts, [(0, 0), (1, 0), (1, 0.05), (0, 0.05)], 1)
obj('mur_trottoir', bm, [pav, curb])

# the Ain Diab bollards (~/mygame/props/borne_ain_diab.glb, its picture's colors)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.expanduser('~/mygame/props/borne_ain_diab.glb'))
borne = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
for xb_ in [x for x in range(-28, 30, 4) if abs(x - 8.5) > 1.5 and abs(x - 22) > 1.5]:
    c = borne.copy(); scene.collection.objects.link(c)
    c.matrix_world = Matrix.Translation((xb_, -WALK + 0.55, 0.15))
bpy.data.objects.remove(borne)

# the lamp pole: dark steel, tapering, 10 m
metal = material('mur_poteau', color=(0.08, 0.085, 0.09), rough=0.45, metal=0.7)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.13, radius2=0.08, depth=10.0,
                      matrix=Matrix.Translation((22.0, -WALK + 0.5, 0.15 + 5.0)))
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.11, radius2=0.11, depth=0.25,
                      matrix=Matrix.Translation((22.0, -WALK + 0.5, 0.15 + 10.1)))
obj('mur_lampadaire', bm, [metal])

# the signs: a post, the round plate, the square one under it; a second square plate further
signs = [material('mur_sign_round', 'sign_round.jpg', rough=0.5), material('mur_sign_square', 'sign_square.jpg', rough=0.5), metal]
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for sx, round_ in ((18.0, True), (27.5, False)):
    sy = -WALK + 0.45
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.035, radius2=0.035, depth=2.6,
                          matrix=Matrix.Translation((sx, sy + 0.03, 0.15 + 1.3)))
    if round_:
        quad(bm, uvl, [(sx - 0.3, sy - 0.01, 2.15), (sx + 0.3, sy - 0.01, 2.15), (sx + 0.3, sy - 0.01, 2.75), (sx - 0.3, sy - 0.01, 2.75)],
             [(0, 0), (1, 0), (1, 1), (0, 1)], 0)
    quad(bm, uvl, [(sx - 0.2, sy - 0.01, 1.65), (sx + 0.2, sy - 0.01, 1.65), (sx + 0.2, sy - 0.01, 2.05), (sx - 0.2, sy - 0.01, 2.05)],
         [(0, 0), (1, 0), (1, 1), (0, 1)], 1)
sgn_obj = obj('mur_panneaux', bm, signs)
for f in sgn_obj.data.polygons:
    if f.material_index == 0 and len(f.vertices) > 4: f.material_index = 2
# (the posts' faces: the metal)
for f in sgn_obj.data.polygons:
    if abs(f.normal.y) < 0.9: f.material_index = 2

root = bpy.data.objects.new('mur_soutenement', None); scene.collection.objects.link(root)
for o in list(scene.objects):
    if o is not root and o.parent is None: o.parent = root
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('MUR written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')
