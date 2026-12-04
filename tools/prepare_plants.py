"""Prepares a detailed plant model (Sketchfab scan or HD model) for the game:
two levels of detail, decimated, textures at most 1024 x 1024 px of area
(long leaf strips keep their width).

Usage (Blender, headless):
  blender -b --python tools/prepare_plants.py -- <in.glb> <out.glb> <solid ratio> <foliage ratio> <lod1 triangles>

lod0 keeps <solid ratio> of the trunks' triangles and <foliage ratio> of the
foliage's (alpha-textured meshes, whose cards make the silhouette); lod1 is
decimated to about <lod1 triangles>, thinning the foliage cards.

Environment: KEEP_TEXTURES=1 keeps the textures at their size; LOD0_FOLIAGE=<n>
makes lod0 drop foliage cards (whole leaf cards, at random) down to about n
foliage triangles; its solid meshes are decimated by <solid ratio>.

Writes <out.glb> with two root nodes, lod0 (near) and lod1 (far), each with
one mesh per material. src/vegetation.js loads both; tiles.js shows one or
the other by distance.
"""
import bpy, bmesh, sys, os, random

src, out = sys.argv[-5], sys.argv[-4]
solid_ratio, foliage_ratio, lod1_tris = float(sys.argv[-3]), float(sys.argv[-2]), int(sys.argv[-1])
MAX_PIXELS = 1024 * 1024
KEEP_TEXTURES = os.environ.get('KEEP_TEXTURES') == '1'
LOD0_FOLIAGE = int(os.environ.get('LOD0_FOLIAGE', '0'))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# Bake the transforms (glTF imports often carry a scale / rotation root)
for o in meshes:
    o.data = o.data.copy()
    o.data.transform(o.matrix_world)
for o in meshes:
    o.parent = None
    o.matrix_world.identity()
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)

# Textures: at most MAX_PIXELS
for img in ([] if KEEP_TEXTURES else bpy.data.images):
    w, h = img.size
    if w * h > MAX_PIXELS:
        k = (MAX_PIXELS / (w * h)) ** 0.5
        img.scale(max(1, int(w * k)), max(1, int(h * k)))
        print('texture', img.name, (w, h), '->', tuple(img.size))


def triangles(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


total = sum(triangles(o) for o in meshes)
print('source triangles', total)


def loose_pieces(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f in seen: continue
        piece, stack = [], [f]
        while stack:
            g = stack.pop()
            if g in seen: continue
            seen.add(g); piece.append(g)
            for v in g.verts: stack.extend(h for h in v.link_faces if h not in seen)
        out.append(piece)
    return out


def foliage(o):
    """Alpha-textured mesh (leaves, branch cards)."""
    for m in o.data.materials:
        bsdf = m and m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf and bsdf.inputs['Alpha'].is_linked: return True
    return False


def drop_cards(c, keep_tris):
    """Deletes whole loose pieces (leaf cards) at random down to about keep_tris."""
    bm = bmesh.new(); bm.from_mesh(c.data)
    pieces = loose_pieces(bm)
    keep = max(1, int(len(pieces) * keep_tris / max(1, triangles(c))))
    rnd = random.Random(7)
    drop = [f for piece in rnd.sample(pieces, len(pieces) - keep) for f in piece]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.to_mesh(c.data); bm.free()


def level(name, target=None, ratios=None, foliage_target=None):
    """Copies of the meshes under a root empty `name`: decimated by
    ratios (solid, foliage), or together to about `target` triangles, or
    (foliage_target) solid meshes whole and foliage cards thinned."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in meshes:
        c = o.copy()
        c.data = o.data.copy()
        c.name = f'{name}_{o.name}'
        bpy.context.scene.collection.objects.link(c)
        if foliage_target and foliage(o):
            fol = sum(triangles(m) for m in meshes if foliage(m))
            if fol > foliage_target:
                drop_cards(c, foliage_target * triangles(o) / fol)
            c.parent = root
            print(name, c.name, triangles(c))
            continue
        if foliage_target:   # solid meshes: decimated by the solid ratio
            ratio = solid_ratio
        else:
            ratio = (ratios[1] if foliage(o) else ratios[0]) if ratios else min(1.0, target / total)
        if ratio < 1:
            mod = c.modifiers.new('decimate', 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.modifier_apply(modifier=mod.name)
        # Loose pieces (leaflet cards) do not collapse: drop a share of them
        # at random until the mesh is near its share of the target
        share = target * triangles(o) / total if target else None
        if share and triangles(c) > 1.5 * share:
            bm = bmesh.new(); bm.from_mesh(c.data)
            pieces = loose_pieces(bm)
            keep = max(1, int(len(pieces) * share / triangles(c)))
            rnd = random.Random(7)
            drop = [f for piece in rnd.sample(pieces, len(pieces) - keep) for f in piece]
            bmesh.ops.delete(bm, geom=drop, context='FACES')
            bm.to_mesh(c.data); bm.free()
        c.parent = root
        print(name, c.name, triangles(c))
    return root


print('foliage meshes', [o.name for o in meshes if foliage(o)])
lod0 = level('lod0', foliage_target=LOD0_FOLIAGE) if LOD0_FOLIAGE else level('lod0', ratios=(solid_ratio, foliage_ratio))
roots = [lod0, level('lod1', target=lod1_tris)]
for o in meshes: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True,
                          export_yup=True, export_image_format='AUTO')
print('written', out, os.path.getsize(out) // 1024, 'KB')
