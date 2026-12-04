"""The villa quarter's street tree (a big ficus), from the user's model
~/Téléchargements/arbre_villa.glb (1 M triangles), cleaned a little and
lightened as a plant of src/vegetation.js (root nodes lod0 near, lod1 far):
  - the white clump at its foot (a ground blob of the generator) cut away,
    the trunk kept;
  - the white patches in its foliage (sky caught in the texture) painted the
    foliage's green, their shading kept;
  - collapse-decimated to <lod0> and <lod1> triangles, texture at 1024 px.

    blender -b --python tools/prepare_villa_tree.py -- <arbre_villa.glb> <out.glb> [lod0 tris] [lod1 tris]
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
LOD0 = int(args[2]) if len(args) > 2 else 12000
LOD1 = int(args[3]) if len(args) > 3 else 2500
TRUNK_R = 0.028          # model units: the trunk's radius kept at the foot
FOOT = 0.17              # model units above the lowest point: the foot's clump lies below

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
o = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
for x in [x for x in bpy.context.scene.objects if x.type != 'MESH']: bpy.data.objects.remove(x)
me = o.data
z0 = min(v.co.z for v in me.vertices)

# --- The foot: the clump cut away, the trunk kept --------------------------------------------------
bm = bmesh.new(); bm.from_mesh(me)
# (not welded along its UV seams: welded, this crown's thin shell collapses
# into big flat shards at the decimation; split, a few slits only)
band = [v.co for v in bm.verts if z0 + FOOT < v.co.z < z0 + FOOT + 0.04]
ax = Vector((np.median([c.x for c in band]), np.median([c.y for c in band]), 0))
gone = [f for f in bm.faces if (c := f.calc_center_median()).z < z0 + FOOT and (Vector((c.x, c.y, 0)) - ax).length > TRUNK_R]
bmesh.ops.delete(bm, geom=gone, context='FACES')
# loose bits left floating
bm.faces.ensure_lookup_table()
seen, pieces = set(), []
for f in bm.faces:
    if f in seen: continue
    piece, stack = [], [f]; seen.add(f)
    while stack:
        g = stack.pop(); piece.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen: seen.add(h); stack.append(h)
    pieces.append(piece)
big = max(len(p) for p in pieces)
small = [f for p in pieces if len(p) < big * 0.002 for f in p]
bmesh.ops.delete(bm, geom=small, context='FACES')
# the tree on the ground: its trunk's foot at the origin
low = min(v.co.z for v in bm.verts)
bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((-ax.x, -ax.y, -low)))
bm.to_mesh(me); bm.free()
print('TREE foot faces cut', len(gone), 'bits', len(small), flush=True)

# --- The foliage's white patches painted green ---------------------------------------------------------
mat = me.materials[0]
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
img = bsdf.inputs['Base Color'].links[0].from_node.image
W, H = img.size
px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
rgb = px[..., :3]
mx, mn = rgb.max(-1), rgb.min(-1)
sat = (mx - mn) / np.maximum(mx, 1e-4)
# the texels of the canopy (faces above the trunk), by their UVs
bm = bmesh.new(); bm.from_mesh(me)
uv = bm.loops.layers.uv.active
top = max(v.co.z for v in bm.verts)
canopy = np.zeros((H, W), bool)
trunk = np.zeros((H, W), bool)
for f in sorted(bm.faces, key=lambda f: f.calc_center_median().z):     # (the canopy's texels win over the trunk's)
    low = f.calc_center_median().z < top * 0.35
    us = [l[uv].uv for l in f.loops]
    x0, x1 = int(min(u.x for u in us) * W), int(max(u.x for u in us) * W) + 1
    y0, y1 = int(min(u.y for u in us) * H), int(max(u.y for u in us) * H) + 1
    (trunk if low else canopy)[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = True
trunk &= ~canopy
bm.free()
white = canopy & (sat < 0.2) & (mx > 0.55)
leaf = canopy & (sat > 0.3) & (rgb[..., 1] > rgb[..., 0]) & (rgb[..., 1] > rgb[..., 2])
green = np.median(rgb[leaf], 0) if leaf.any() else np.array([0.25, 0.4, 0.15], np.float32)
lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
shade = np.clip(lum / max(np.median(lum[leaf]) if leaf.any() else 0.4, 1e-3), 0.4, 1.3)
m = white.astype(np.float32)
for _ in range(2): m = np.maximum(m, (np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 4)
px[..., :3] = rgb * (1 - m[..., None]) + np.clip(green * 0.8 * shade[..., None], 0, 1) * m[..., None]
# the trunk: a ficus's smooth light grey bark (it came out white, with leaves smeared on it)
BARK = np.array([0.58, 0.56, 0.50], np.float32)
bark_shade = np.clip(0.75 + 0.5 * (lum - np.median(lum[trunk]) if trunk.any() else 0), 0.55, 1.15)
px[..., :3] = np.where(trunk[..., None], np.clip(BARK * bark_shade[..., None], 0, 1), px[..., :3])
img.pixels = px.ravel()
if W > 1024: img.scale(1024, 1024 * H // W)
print('TREE white texels painted', int(white.sum()), 'green', np.round(green, 3), flush=True)

# --- A fuller canopy: the crown again inside itself, smaller and turned (the
# model's crown is a thin, holed shell) ----------------------------------------------------------------------
bm = bmesh.new(); bm.from_mesh(me)
top = max(v.co.z for v in bm.verts)
crown = [f for f in bm.faces if f.calc_center_median().z > top * 0.45]
cz = sum(f.calc_center_median().z for f in crown) / max(1, len(crown))
dup = bmesh.ops.duplicate(bm, geom=crown)
verts = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMVert)]
bmesh.ops.rotate(bm, verts=verts, cent=(0, 0, cz), matrix=Matrix.Rotation(1.9, 3, 'Z'))
bmesh.ops.scale(bm, verts=verts, vec=(0.82, 0.82, 0.86), space=Matrix.Translation((0, 0, -cz)))
bm.to_mesh(me); bm.free()
print('TREE inner crown faces', len(crown), flush=True)

# --- Two levels of detail ---------------------------------------------------------------------------------------
coll = bpy.context.scene.collection
made = []
for level, tris in (('lod0', LOD0), ('lod1', LOD1)):
    ob = o.copy(); ob.data = me.copy(); ob.name = f'{level}_tree'; coll.objects.link(ob)
    d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, tris / max(1, sum(len(p.vertices) - 2 for p in me.polygons)))
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=d.name)
    root = bpy.data.objects.new(level, None); coll.objects.link(root); ob.parent = root
    made += [root, ob]
bpy.data.objects.remove(o)
foot = bpy.data.objects.new('foot', None); coll.objects.link(foot); made.append(foot)   # the trunk's foot (src/vegetation.js)
for x in coll.objects: x.select_set(x in made)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
print('TREE written', out, [len(x.data.polygons) for x in made if x.type == 'MESH'], os.path.getsize(out) // 1000, 'kB', flush=True)
