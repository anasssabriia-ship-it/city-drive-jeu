"""The corniche's green walls (the clipped hedges of tools/build_corniche_mall.py), made of the leaves of the
user's model (2026-11-02: « Realistic HD Chinese jungle geranium (7/10) » by PlantCatalog, CC BY 4.0,
~/Téléchargements/realistic_hd_chinese_jungle_geranium_710.glb): a hedge piece LEN m long (along x), DEPTH
deep, HEIGHT tall, its foot's middle at the origin, as a plant of src/vegetation.js (instanced along the
hedge, turned with it: src/props.js 'yaw'):
  - a core: a box a little inside, the hedge picture (assets/villas/tex/hedge.jpg) darkened, so the gaps
    between the leaves show deep foliage, not the promenade behind;
  - the model's leaves (its 4-triangle cards: leaf 01a, 01d), copied over the box's top, sides and ends,
    lying on it with their tips outward and a random turn, some poking out: a clipped hedge's skin;
    FLOWERS > 0: some of its buds too, coloured and grown as tools/prepare_plantcatalog.py does;
  - lod0 ~LEAVES leaves, lod1 a quarter of them, bigger, lod2 the core alone (root nodes, node 'foot').

    blender -b --python tools/build_hedge_ixora.py -- <out.glb> <len> <depth> <height> [leaves] [flowers]
"""
import sys, os, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
LEN, DEPTH, HEIGHT = (float(a) for a in args[1:4])
LEAVES = int(args[4]) if len(args) > 4 else 1100
FLOWERS = int(args[5]) if len(args) > 5 else 0
rng = np.random.default_rng(int(LEN * 100 + DEPTH * 10 + HEIGHT * 1000))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.expanduser('~/Téléchargements/realistic_hd_chinese_jungle_geranium_710.glb'))
src = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
for o in src.values():
    mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
for x in [x for x in bpy.context.scene.objects if x.type != 'MESH']: bpy.data.objects.remove(x)


def islands(o):
    """Its loose pieces: [(faces' vertex lists (co, uv)), centre, main axis, normal, length]."""
    bm = bmesh.new(); bm.from_mesh(o.data); uvl = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    seen, out_ = set(), []
    for f0 in bm.faces:
        if f0 in seen: continue
        isl, st = [], [f0]; seen.add(f0)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        faces = [[(l.vert.co.copy(), l[uvl].uv.copy()) for l in f.loops] for f in isl]
        pts = [c for fc in faces for c, _ in fc]
        c = sum(pts, Vector()) / len(pts)
        far = max(pts, key=lambda p: (p - c).length)
        ax = (far - c).normalized() if (far - c).length > 1e-6 else Vector((1, 0, 0))
        nrm = sum((f.normal for f in isl), Vector())
        nrm = nrm.normalized() if nrm.length > 1e-6 else Vector((0, 0, 1))
        out_.append((faces, c, ax, nrm, 2 * (far - c).length))
    bm.free()
    return out_


leaf_objs = [o for n, o in src.items() if 'leaf 01a' in n or 'leaf 01d' in n]
LEAF = [(o.data.materials[0], isl) for o in leaf_objs for isl in islands(o) if isl[4] > 0.03]
bud_obj = next((o for n, o in src.items() if 'bud' in n), None)
BUD = [(bud_obj.data.materials[0], isl) for isl in islands(bud_obj)] if bud_obj and FLOWERS else []
print('LEAVES in the model', len(LEAF), 'buds', len(BUD))
for m in bpy.data.materials:                                      # (as tools/prepare_plantcatalog.py: matte, cut out, no normal map)
    if m.blend_method in ('BLEND', 'HASHED'):
        m.blend_method = 'CLIP'; m.alpha_threshold = 0.4
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == 'NORMAL_MAP']:
        for l in list(n.outputs['Normal'].links): nt.links.remove(l)
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b: b.inputs['Roughness'].default_value = 0.95; b.inputs['Specular IOR Level'].default_value = 0.2
if BUD:
    b = next(n for n in bud_obj.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for l in list(b.inputs['Base Color'].links): bud_obj.data.materials[0].node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (0.81, 0.06, 0.15, 1)
_g = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg'))
GRASS = np.array(_g.pixels[:], np.float32).reshape(_g.size[1], _g.size[0], 4)[..., :3].reshape(-1, 3).mean(0)
bpy.data.images.remove(_g)
print('GRASS mean (linear)', GRASS)
# leaves' transparent pixels: their opaque pixels' mean colour (no white fringe far away)
for img in bpy.data.images:
    if img.channels < 4 or img.size[0] == 0: continue
    w, h = img.size
    a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    op = a[..., 3] > 0.5
    if op.all() or not op.any(): continue
    a[~op, :3] = a[op][:, :3].mean(0)
    # (2026-11-02, the user: the green walls the colour of the corniche's lawn, assets/textures/road/grass.jpg:
    # the leaves' colours scaled, channel by channel, to its mean, their own shading kept)
    a[..., :3] = np.clip(a[..., :3] * (GRASS / np.maximum(1e-3, a[op][:, :3].mean(0))), 0, 1)
    img.pixels[:] = a.ravel(); img.update()

# the core's material: the hedge picture, darker (deep foliage)
core_img = bpy.data.images.load(os.path.abspath('assets/villas/tex/hedge.jpg'))
w, h = core_img.size
a = np.array(core_img.pixels[:], np.float32).reshape(h, w, 4)
a[..., :3] = np.clip(a[..., :3] * (GRASS / np.maximum(1e-3, a[..., :3].reshape(-1, 3).mean(0))) * 0.6, 0, 1)   # (the lawn's colour, in shade)
core_img.pixels[:] = a.ravel(); core_img.update(); core_img.pack()
core_m = bpy.data.materials.new('haie_coeur'); core_m.use_nodes = True
t = core_m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = core_img
bsdf = core_m.node_tree.nodes['Principled BSDF']
core_m.node_tree.links.new(t.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.95


def core(name, inset):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    x0, x1, y0, y1, z1 = -LEN / 2 - 0.02, LEN / 2 + 0.02, -DEPTH / 2 + inset, DEPTH / 2 - inset, HEIGHT - inset
    vs = [bm.verts.new((x, y, z)) for z in (0.0, z1) for y in (y0, y1) for x in (x0, x1)]
    for f in ((4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        face = bm.faces.new([vs[i] for i in f])
        for l in face.loops: l[uvl].uv = ((l.vert.co.x + l.vert.co.y) / 1.6, (l.vert.co.z + l.vert.co.y) / 1.6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(core_m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def surface_point():
    """A random point on the hedge's skin (top, long sides, ends), area weighted, and its outward normal."""
    A = [LEN * DEPTH, LEN * HEIGHT, LEN * HEIGHT, DEPTH * HEIGHT, DEPTH * HEIGHT]
    k = rng.choice(5, p=np.array(A) / sum(A))
    x, y, z = rng.uniform(-LEN / 2, LEN / 2), rng.uniform(-DEPTH / 2, DEPTH / 2), rng.uniform(0.05, HEIGHT)
    if k == 0: return Vector((x, y, HEIGHT)), Vector((0, 0, 1))
    if k in (1, 2): s = 1 if k == 1 else -1; return Vector((x, s * DEPTH / 2, z)), Vector((0, s, 0))
    s = 1 if k == 3 else -1; return Vector((s * LEN / 2, y, z)), Vector((s, 0, 0))


def skin(name, n, size, pool, outward=0.06):
    """n copies of the pool's pieces over the skin, each lying on it, its tip out, turned at random."""
    bms = {}
    for _ in range(n):
        mat, (faces, c, ax, nrm, ln) = pool[rng.integers(len(pool))]
        p, nn = surface_point()
        p = p + nn * float(rng.uniform(-0.04, outward))
        # its frame: its normal leaning out from the surface (between lying on it and standing out), its axis along it
        tilt = float(rng.uniform(0.25, 0.75))
        tang = Vector(rng.normal(size=3)); tang -= nn * tang.dot(nn); tang.normalize()
        new_n = (nn * (1 - tilt) + tang.cross(nn) * tilt).normalized()
        new_ax = (tang * 0.7 + nn * 0.5).normalized()
        q1 = nrm.rotation_difference(new_n)
        ax1 = q1 @ ax
        ax1p = ax1 - new_n * ax1.dot(new_n); axp = new_ax - new_n * new_ax.dot(new_n)
        q2 = ax1p.rotation_difference(axp) if ax1p.length > 1e-6 and axp.length > 1e-6 else Quaternion()
        R = (q2 @ q1).to_matrix()
        s = size * float(rng.uniform(0.8, 1.25))
        bm = bms.setdefault(mat, bmesh.new())
        uvl = bm.loops.layers.uv.verify()
        for fc in faces:
            vs = [bm.verts.new(p + R @ ((co - c) * s)) for co, _ in fc]
            try: f = bm.faces.new(vs)
            except ValueError: continue
            for l, (_, uv) in zip(f.loops, fc): l[uvl].uv = uv
    objs = []
    for mat, bm in bms.items():
        me = bpy.data.meshes.new(f'{name}_{mat.name}'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); objs.append(o)
    return objs


made = []
for level, n, size, inset in (('lod0', LEAVES, 1.6, 0.08), ('lod1', LEAVES // 4, 3.0, 0.1), ('lod2', 0, 0, 0.0)):
    root = bpy.data.objects.new(level, None); bpy.context.scene.collection.objects.link(root); made.append(root)
    parts = [core(f'{level}_coeur', inset)]
    if n: parts += skin(f'{level}_feuilles', n, size, LEAF)
    if n and BUD: parts += skin(f'{level}_fleurs', FLOWERS if level == 'lod0' else FLOWERS // 3, 3.2 * (1 if level == 'lod0' else 1.5), BUD, 0.1)
    for o in parts: o.parent = root; made.append(o)
foot = bpy.data.objects.new('foot', None); bpy.context.scene.collection.objects.link(foot); made.append(foot)
for o in src.values(): bpy.data.objects.remove(o)
for x in bpy.context.scene.objects: x.select_set(x in made)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('HEDGE written', out, {r.name: sum(len(c.data.polygons) for c in r.children) for r in made if r.name.startswith('lod')}, os.path.getsize(out) // 1000, 'kB')
