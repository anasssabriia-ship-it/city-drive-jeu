"""Grass tufts for the lawns, from « Grass Patches - Squares » by brandon_grey
(Sketchfab, CC BY 4.0, ~/Téléchargements/grass_patches_-_squares.glb): its
four square patches, each a plant model of its own, thinned (whole blades
kept at random) to a few thousand triangles, with two levels of detail as
src/vegetation.js expects them (root nodes lod0 near, lod1 far); lod1
tris 0: lod0 only, the tufts drawn near the camera only (tiles.js PLANTS_NEAR).

    blender -b --python tools/prepare_grass.py -- <grass_patches.glb> <out dir> [lod0 tris] [lod1 tris]

Writes <out dir>/grass_patch_<i>.glb (i = 0..3), their texture at most 1024 px.
"""
import bpy, bmesh, sys, os, random

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
LOD0 = int(args[2]) if len(args) > 2 else 5000
LOD1 = int(args[3]) if len(args) > 3 else 700
CROP = float(args[4]) if len(args) > 4 else 0      # model units: a square this wide cut out of each patch, its blades all kept (0: the whole patch)
os.makedirs(out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
patches = sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'), key=lambda o: o.name)
for o in patches:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    o.data.transform(mw); o.matrix_world.identity()
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o)
for img in bpy.data.images:
    if img.size[0] > 1024: img.scale(1024, 1024 * img.size[1] // img.size[0])


def thinned(o, tris, name):
    """A copy of o keeping whole blades (loose parts) at random, about tris triangles."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    seen, blades = set(), []
    for f in bm.faces:
        if f in seen: continue
        blade, stack = [], [f]
        seen.add(f)
        while stack:
            g = stack.pop(); blade.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen: seen.add(h); stack.append(h)
        blades.append(blade)
    total = sum(len(f.verts) - 2 for f in bm.faces)
    keep = min(1.0, tris / max(1, total))
    rng = random.Random(len(blades))
    if CROP:
        # the blades rooted in the middle square, all of them (dense tufts)
        def inside(b):
            root = min((v for f in b for v in f.verts), key=lambda v: v.co.z).co
            return abs(root.x) < CROP / 2 and abs(root.y) < CROP / 2
        blades_in = [b for b in blades if inside(b)]
        total = sum(len(f.verts) - 2 for b in blades_in for f in b)
        keep = min(1.0, tris / max(1, total))
        gone = [f for b in blades if not inside(b) or rng.random() > keep for f in b]
    else:
        gone = [f for b in blades if rng.random() > keep for f in b]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(o.data.materials[0])
    ob = bpy.data.objects.new(name, me)
    return ob


coll = bpy.context.scene.collection
for i, o in enumerate(patches):
    # the patch on the ground, its middle at the origin
    xs = [v.co.x for v in o.data.vertices]; ys = [v.co.y for v in o.data.vertices]; zs = [v.co.z for v in o.data.vertices]
    o.data.transform(__import__('mathutils').Matrix.Translation((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -min(zs))))
    made = []
    for level, tris in (('lod0', LOD0), ('lod1', LOD1)) if LOD1 > 0 else (('lod0', LOD0),):
        root = bpy.data.objects.new(level, None); coll.objects.link(root)
        ob = thinned(o, tris, f'{level}_grass'); coll.objects.link(ob); ob.parent = root
        made += [root, ob]
    for ob in coll.objects: ob.select_set(ob in made)
    path = os.path.join(out, f'grass_patch_{i}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='AUTO')   # (PNG: the blades' alpha)
    print('GRASS', path, [len(m.data.polygons) for m in made if m.type == 'MESH'], 'size', round(max(xs) - min(xs), 2), round(max(zs) - min(zs), 2), flush=True)
    for ob in made: bpy.data.objects.remove(ob)
