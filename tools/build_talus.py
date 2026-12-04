"""The rocky bank of the user's picture tools/reality/sources/models9/talus.jpeg
(Gemini image, 2026-10-25), 60 m of it, for the user to place by hand in
Godot (A_placer), as the retaining wall of tools/build_mur_soutenement.py:
  - the bank: rock and earth (the picture's face straightened, tools/
    prep_talus_tex.py) rising steeply from behind the hedge, its crest
    4.2-5.2 m up and uneven, leaning back 1.8 m; on top a sandy plateau
    6 m deep with the picture's tufts as cut-out cards on the crest and
    three tall Washingtonias (the game's palm_la);
  - at its foot the clipped hedge, 1.3 m high and 1.2 m deep;
  - the walk (3.5 m, grey pavers, a 15 cm curb), its brushed-steel bollards
    every 4 m (dark band at the top, as in the picture) and two
    Washingtonias in their pits, a big one and a young one.
Model frame (Blender): x along the bank (-30..30), -y toward the street,
z up; the origin at the walk's back edge (the hedge's foot), in the middle.

    blender -b --python tools/build_talus.py -- <out.glb>
"""
import sys, os, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
TEX = os.path.abspath('assets/models9/talus')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
LEN, WALK = 60.0, 3.5
X0 = -LEN / 2
HEDGE_H, HEDGE_D = 1.3, 1.2
FACE_Y0, LEAN, FACE_U = HEDGE_D - 0.2, 1.8, 24.0       # the face's foot (behind the hedge), lean, texture length
PLATEAU = 6.0


def crest(x):
    """The crest's height along the bank: uneven, 4.2..5.2 m."""
    return 4.7 + 0.3 * math.sin(x * 0.21 + 0.7) + 0.2 * math.sin(x * 0.53 + 2.1)


def material(name, image=None, color=(0.8, 0.8, 0.8), rough=0.9, alpha=False, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(image if os.path.isabs(image) else os.path.join(TEX, image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            r = m.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0])
            m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m.use_backface_culling = False
    else:
        b.inputs['Base Color'].default_value = (*color, 1)
    return m


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


def quad(bm, uvl, pts, uvs, mi=0):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f


# --- The bank: face, plateau, ends (1 m strips) ------------------------------------------------
face_m = material('talus_face', 'face.jpg', rough=0.95)
# (its relief: tools/prep_talus_tex.py's face_n.jpg, the conglomerate's grain)
_nt = face_m.node_tree.nodes.new('ShaderNodeTexImage')
_nt.image = bpy.data.images.load(os.path.join(TEX, 'face_n.jpg')); _nt.image.colorspace_settings.name = 'Non-Color'
_nm = face_m.node_tree.nodes.new('ShaderNodeNormalMap')
face_m.node_tree.links.new(_nt.outputs['Color'], _nm.inputs['Color'])
face_m.node_tree.links.new(_nm.outputs['Normal'], face_m.node_tree.nodes['Principled BSDF'].inputs['Normal'])
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
xs = np.arange(X0, -X0 + 0.01, 1.0)
for xa, xb in zip(xs, xs[1:]):
    ha, hb = crest(xa), crest(xb)
    ua, ub = (xa - X0) / FACE_U, (xb - X0) / FACE_U
    # (two bands: the foot steeper, the top leaning back more: a bank, not a wall)
    za, zb_ = ha * 0.55, hb * 0.55
    ya_mid, ya_top = FACE_Y0 + LEAN * 0.35, FACE_Y0 + LEAN
    quad(bm, uvl, [(xa, FACE_Y0, 0), (xb, FACE_Y0, 0), (xb, ya_mid, zb_), (xa, ya_mid, za)],
         [(ua, 0), (ub, 0), (ub, 0.55), (ua, 0.55)])
    quad(bm, uvl, [(xa, ya_mid, za), (xb, ya_mid, zb_), (xb, ya_top, hb), (xa, ya_top, ha)],
         [(ua, 0.55), (ub, 0.55), (ub, 1), (ua, 1)])
    # the plateau (the face's top rows: sandy ground with tufts), sloping up a little
    quad(bm, uvl, [(xa, ya_top, ha), (xb, ya_top, hb), (xb, ya_top + PLATEAU, hb + 0.3), (xa, ya_top + PLATEAU, ha + 0.3)],
         [(ua, 0.86), (ub, 0.86), (ub, 0.99), (ua, 0.99)])
    quad(bm, uvl, [(xb, ya_top + PLATEAU, hb + 0.3), (xa, ya_top + PLATEAU, ha + 0.3), (xa, ya_top + PLATEAU, 0), (xb, ya_top + PLATEAU, 0)],
         [(ub, 0.6), (ua, 0.6), (ua, 0.0), (ub, 0.0)])
# the ends: the bank's section (its earth)
for xe, sgn in ((X0, -1), (-X0, 1)):
    h = crest(xe)
    prof = [(FACE_Y0, 0), (FACE_Y0 + LEAN * 0.35, h * 0.55), (FACE_Y0 + LEAN, h), (FACE_Y0 + LEAN + PLATEAU, h + 0.3), (FACE_Y0 + LEAN + PLATEAU, 0)]
    pts = [(xe, y, z) for y, z in prof]
    if sgn > 0: pts = pts[::-1]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for l in f.loops: l[uvl].uv = (l.vert.co.y / FACE_U, l.vert.co.z / 4.6 * 0.5)
obj('talus', bm, [face_m])

# --- The crest's tufts: cut-out cards along it, two rows ----------------------------------------
top_m = material('talus_top', 'top.png', rough=0.9, alpha=True)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
CARD_W, CARD_H = 30.0, 1.6
for dy, shift, flip in ((0.25, 0.0, False), (2.4, 11.0, True)):
    x = X0 - shift
    while x < -X0:
        xa, xb = max(x, X0), min(x + CARD_W, -X0)
        ua, ub = (xa - x) / CARD_W, (xb - x) / CARD_W
        if flip: ua, ub = 1 - ua, 1 - ub
        y = FACE_Y0 + LEAN + dy
        za, zb_ = crest(xa) - 0.08 + dy * 0.05, crest(xb) - 0.08 + dy * 0.05
        quad(bm, uvl, [(xa, y, za), (xb, y, zb_), (xb, y, zb_ + CARD_H), (xa, y, za + CARD_H)], [(ua, 0), (ub, 0), (ub, 1), (ua, 1)])
        x += CARD_W
obj('talus_touffes', bm, [top_m])

# --- The hedge ------------------------------------------------------------------------------------
hedge_m = material('talus_haie', 'hedge.jpg', rough=0.95)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
y0, y1 = 0.0, HEDGE_D
for xa, xb in zip(xs, xs[1:]):
    ua, ub = xa / 3.0, xb / 3.0
    quad(bm, uvl, [(xa, y0, 0), (xb, y0, 0), (xb, y0, HEDGE_H), (xa, y0, HEDGE_H)], [(ua, 0), (ub, 0), (ub, 1), (ua, 1)])
    quad(bm, uvl, [(xa, y0, HEDGE_H), (xb, y0, HEDGE_H), (xb, y1, HEDGE_H), (xa, y1, HEDGE_H)], [(ua, 0.6), (ub, 0.6), (ub, 1), (ua, 1)])
for xe, sgn in ((X0, -1), (-X0, 1)):
    pts = [(xe, y0, 0), (xe, y1, 0), (xe, y1, HEDGE_H), (xe, y0, HEDGE_H)]
    quad(bm, uvl, pts[::-1] if sgn < 0 else pts, [(0, 0), (0.4, 0), (0.4, 1), (0, 1)])
obj('talus_haie', bm, [hedge_m])

# --- The walk ---------------------------------------------------------------------------------------
pav = material('talus_trottoir', os.path.abspath('assets/textures/sidewalk/paving_grey.jpg'), rough=0.9)
curb = material('talus_bordure', os.path.abspath('assets/textures/sidewalk/curb_grey.jpg'), rough=0.9)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
xa, xb = X0, -X0
quad(bm, uvl, [(xa, -WALK, 0.15), (xb, -WALK, 0.15), (xb, 0, 0.15), (xa, 0, 0.15)],
     [(xa / 3, 0), (xb / 3, 0), (xb / 3, WALK / 3.09), (xa / 3, WALK / 3.09)])
quad(bm, uvl, [(xa, -WALK, 0), (xb, -WALK, 0), (xb, -WALK, 0.15), (xa, -WALK, 0.15)], [(xa / 3, 0), (xb / 3, 0), (xb / 3, 1), (xa / 3, 1)], 1)
obj('talus_trottoir', bm, [pav, curb])
# (the hedge stands on the walk's level: raised with it)
for o in scene.objects:
    if o.name == 'talus_haie': o.location.z = 0.15

# bollards: brushed steel, 0.9 m, a dark band near the top
steel = material('talus_borne', color=(0.62, 0.63, 0.64), rough=0.35, metal=0.9)
dark = material('talus_borne_bande', color=(0.05, 0.05, 0.05), rough=0.5)
bm = bmesh.new()
PALM_X = (-8.0, 22.0)
for x in np.arange(-28, 30, 4.0):
    if any(abs(x - p) < 1.5 for p in PALM_X): continue
    c = Matrix.Translation((x, -WALK + 0.6, 0.15))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.07, radius2=0.07, depth=0.78, matrix=c @ Matrix.Translation((0, 0, 0.39)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.072, radius2=0.072, depth=0.06, matrix=c @ Matrix.Translation((0, 0, 0.81)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.07, radius2=0.06, depth=0.06, matrix=c @ Matrix.Translation((0, 0, 0.87)))
borne = obj('talus_bornes', bm, [steel, dark])
for f in borne.data.polygons:
    if 0.78 < f.center.z - 0.15 < 0.84: f.material_index = 1


# --- Palms (the game's Washingtonia) -------------------------------------------------------------
def import_palm(path, height, level='lod0'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]

    def chain(o):
        while o: yield o; o = o.parent
    meshes = [o for o in new if o.type == 'MESH']
    keep = [o for o in meshes if any(p.name.startswith(level) for p in chain(o))] or meshes
    for o in new:
        if o not in keep: bpy.data.objects.remove(o)
    lo = min((o.matrix_world @ Vector(c)).z for o in keep for c in o.bound_box)
    hi = max((o.matrix_world @ Vector(c)).z for o in keep for c in o.bound_box)
    s = height / (hi - lo)
    for o in keep:
        o.data = o.data.copy()
        o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((0, 0, -lo)) @ o.matrix_world)
        o.parent = None; o.matrix_world = Matrix.Identity(4)
    return keep


def plant(protos, x, y, z, yaw, scale=1.0):
    for p in protos:
        c = p.copy(); scene.collection.objects.link(c)
        c.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(scale, 4)


big = import_palm('assets/plants/palm_la.glb', 11.0, 'lod0')
far = import_palm('assets/plants/palm_la.glb', 15.0, 'lod1')
plant(big, PALM_X[0], -1.7, 0.15, 0.6)
plant(big, PALM_X[1], -1.7, 0.15, 2.0, 0.55)                    # (the young one)
for x, dy, yaw in ((-24.0, 3.0, 0.3), (-15.0, 4.5, 1.9), (9.0, 3.6, 4.0)):
    plant(far, x, FACE_Y0 + LEAN + dy, crest(x) + 0.2, yaw)
for o in big + far: bpy.data.objects.remove(o)

root = bpy.data.objects.new('talus', None); scene.collection.objects.link(root)
for o in list(scene.objects):
    if o is not root and o.parent is None: o.parent = root
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('TALUS written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')
