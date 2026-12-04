"""The tree-lined walk of the user's picture
tools/reality/sources/models9/garde_corps_arbres.jpeg (Gemini image,
2026-10-25), 60 m of it, for the user to place by hand in Godot (A_placer):
  - the railing: the corniche's (assets/models6/garde_corps.glb, the same
    white tapered posts and two blue rails): six 10 m segments on a 0.45 m
    low wall, its stone foot stained, and the pointed end block of the
    picture at the near end;
  - behind it, 3.5 m back, the beige garden wall (3.2 m, pilasters every
    12 m) and a row of big leafy trees (the game's ficus, 8.5 m) every 8.5 m;
  - in front the walk (4.5 m, worn grey concrete, a 15 cm curb), its grey
    steel bollards with a blue or white band every 3 m along the curb, and
    the black perforated litter bin.
Model frame (Blender): x along the walk (-30..30), -y toward the street,
z up; the origin at the railing's walk-side foot, in the middle.

    blender -b --python tools/build_garde_corps_arbres.py -- <out.glb>
"""
import sys, os, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
LEN, WALK, WALL_H = 60.0, 4.5, 0.45
X0 = -LEN / 2


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, color=None, image=None, rough=0.9, metal=0.0, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(image))
        if color:
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*srgb(color), 1)
            m.node_tree.links.new(t.outputs['Color'], mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        else:
            m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    elif color:
        b.inputs['Base Color'].default_value = (*srgb(color), 1)
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
    return m


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


def box(bm, lo, hi, uvs=1.0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = Vector([(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)])
    return r['verts']


def uv_box(o, scale=2.0):
    """World-sized UVs on every face (box mapping)."""
    bm = bmesh.new(); bm.from_mesh(o.data); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = ((c.x if abs(n.x) < 0.5 else c.y) / scale, (c.z if abs(n.z) < 0.5 else c.y) / scale)
    bm.to_mesh(o.data); bm.free()


# --- The railing: the corniche's segment, six times, on its low wall -------------------------------
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('assets/models6/garde_corps.glb'))
rail = [o for o in bpy.data.objects if o not in before]
seg = next(o for o in rail if o.name == 'segment')
for o in [o for o in rail if o.parent is None and o.name != 'segment']:
    for ch in list(o.children_recursive) + [o]: bpy.data.objects.remove(ch)
seg_meshes = [c for c in seg.children_recursive if c.type == 'MESH']
post = next(c for c in seg_meshes if 'post' in c.name)
white = post.data.materials[0]
for i in range(6):
    for c in seg_meshes:
        o = c.copy(); o.data = c.data; scene.collection.objects.link(o)
        o.parent = None
        o.matrix_world = Matrix.Translation((X0 + i * 10.0, 0, WALL_H)) @ c.matrix_world
for o in list(seg.children_recursive) + [seg]: bpy.data.objects.remove(o)

# its low wall: white, its foot (0..0.25 m) dirty stone
stone = material('gca_pied', '#8a7a64', 'assets/textures/sidewalk/curb_grey.jpg', rough=0.95)
bm = bmesh.new()
box(bm, (X0, -0.11, 0.0), (-X0, 0.55, WALL_H))
lw = obj('gca_muret', bm, [white, stone]); uv_box(lw)
bm = bmesh.new()
box(bm, (X0, -0.13, 0.0), (-X0, 0.57, 0.25))
foot = obj('gca_muret_pied', bm, [stone]); uv_box(foot)
# the pointed end block at the near end (+x): 0.8 x 0.8, 1.9 m, its pyramid cap
bm = bmesh.new()
xe = -X0 + 0.4
box(bm, (xe - 0.4, -0.2, 0.0), (xe + 0.4, 0.64, 1.75))
cap = [bm.verts.new(p) for p in ((xe - 0.4, -0.2, 1.75), (xe + 0.4, -0.2, 1.75), (xe + 0.4, 0.64, 1.75), (xe - 0.4, 0.64, 1.75))]
apex = bm.verts.new((xe, 0.22, 2.15))
for a, b_ in zip(cap, cap[1:] + cap[:1]): bm.faces.new((a, b_, apex))
endb = obj('gca_borne_fin', bm, [white]); uv_box(endb)

# --- Behind: the garden wall and the trees ------------------------------------------------------------
beige = material('gca_mur', '#e6dcc4', 'assets/textures/v2/plaster.jpg', rough=0.9)
bm = bmesh.new()
box(bm, (X0, 3.5, 0.0), (-X0, 3.8, 3.2))
for x in np.arange(X0 + 6, -X0, 12.0):
    box(bm, (x - 0.35, 3.3, 0.0), (x + 0.35, 3.8, 3.35))
gw = obj('gca_mur_jardin', bm, [beige]); uv_box(gw, 3.0)
# (the strip between the railing and the wall: earth)
earth = material('gca_terre', '#9c8a6c', 'assets/textures/soil/soil.jpg', rough=1.0)
bm = bmesh.new()
box(bm, (X0, 0.55, 0.0), (-X0, 3.5, 0.05))
ea = obj('gca_terre', bm, [earth]); uv_box(ea, 4.0)


def import_tree(path, height, level):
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


ficus = import_tree('assets/plants/urban_tree.glb', 8.5, 'lod1')
for i, x in enumerate(np.arange(X0 + 4.0, -X0 - 2, 8.5)):
    for p in ficus:
        c = p.copy(); scene.collection.objects.link(c)
        c.matrix_world = Matrix.Translation((x, 1.9, 0.05)) @ Matrix.Rotation(i * 1.3, 4, 'Z') @ Matrix.Scale(0.9 + 0.2 * ((i * 7) % 3) / 2, 4)
for o in ficus: bpy.data.objects.remove(o)

# --- The walk ------------------------------------------------------------------------------------------
conc = material('gca_trottoir', '#a39a8e', 'assets/textures/sidewalk/paving_grey.jpg', rough=0.9)
curb = material('gca_bordure', None, 'assets/textures/sidewalk/curb_grey.jpg', rough=0.9)
bm = bmesh.new()
box(bm, (X0, -WALK, 0.0), (-X0 + 0.8, -0.11, 0.15))
wk = obj('gca_trottoir', bm, [conc]); uv_box(wk, 3.0)
bm = bmesh.new()
box(bm, (X0, -WALK - 0.25, 0.0), (-X0 + 0.8, -WALK, 0.17))
cb = obj('gca_bordure', bm, [curb]); uv_box(cb, 1.5)

# bollards: grey steel 1 m, a band (blue, or white reflective) near the top
steel = material('gca_potelet', '#5d6166', rough=0.4, metal=0.8)
blue = material('gca_bande_bleue', '#1f6fc0', rough=0.4)
refl = material('gca_bande_blanche', '#e6e6e6', rough=0.3)
bm = bmesh.new()
bands = []
for k, x in enumerate(np.arange(X0 + 1.5, -X0, 3.0)):
    c = Matrix.Translation((x, -WALK + 0.55, 0.15))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.075, radius2=0.075, depth=0.95, matrix=c @ Matrix.Translation((0, 0, 0.475)))
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=4, radius=0.075, matrix=c @ Matrix.Translation((0, 0, 0.95)))
    bands.append((x, 1 if k % 3 else 2))
pot = obj('gca_potelets', bm, [steel, blue, refl])
bm = bmesh.new()
for x, mi in bands:
    r = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.078, radius2=0.078, depth=0.07,
                              matrix=Matrix.Translation((x, -WALK + 0.55, 0.15 + 0.78)))
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = mi - 1
obj('gca_bandes', bm, [blue, refl])

# the litter bin: black, perforated (a dark cut-out pattern drawn), tapering
im = bpy.data.images.new('gca_corbeille', 128, 128)
yy, xx = np.mgrid[0:128, 0:128]
holes = (((xx // 8 + yy // 8) % 2 == 0) & (np.hypot(xx % 16 - 8, yy % 16 - 8) < 4.5)).astype(np.float32)
px = np.dstack([np.full((128, 128), 0.08)] * 3 + [1 - holes * 0.95]).astype(np.float32)
im.pixels.foreach_set(px.ravel()); im.pack()
binm = bpy.data.materials.new('gca_corbeille'); binm.use_nodes = True
bb = binm.node_tree.nodes['Principled BSDF']; t = binm.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im
binm.node_tree.links.new(t.outputs['Color'], bb.inputs['Base Color'])
rnd = binm.node_tree.nodes.new('ShaderNodeMath'); rnd.operation = 'ROUND'
binm.node_tree.links.new(t.outputs['Alpha'], rnd.inputs[0]); binm.node_tree.links.new(rnd.outputs[0], bb.inputs['Alpha'])
binm.use_backface_culling = False
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=False, segments=16, radius1=0.24, radius2=0.3, depth=0.85, matrix=Matrix.Translation((14.0, -WALK + 1.4, 0.15 + 0.425)))
uvl = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        a = math.atan2(l.vert.co.y - (-WALK + 1.4), l.vert.co.x - 14.0)
        l[uvl].uv = ((a / (2 * math.pi)) * 6, (l.vert.co.z - 0.15) * 3)
obj('gca_corbeille', bm, [binm])

root = bpy.data.objects.new('garde_corps_arbres', None); scene.collection.objects.link(root)
for o in list(scene.objects):
    if o is not root and o.parent is None: o.parent = root
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('GCA written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')
