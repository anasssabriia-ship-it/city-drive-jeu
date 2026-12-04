"""The villa quarter's garden walls (the long plain walls of the streets of
Anfa, the user's capture: beige or white, weathered: streaks of damp from the
top, grey-green stains at the foot, patches), for src/detailedBuildings.js:
4 m segments (along z, so that an instance's s * k stretches the length only),
2.8 m tall, 0.3 m thick, with a coping on top; their textures drawn here.

    blender -b --python tools/build_villa_walls.py -- <out dir>

Writes <out dir>/walls.glb (roots wall_white, wall_beige, wall_cream, each
with lod0..lod3: the same box) and adds them to <out dir>/models.json.
"""
import bpy, bmesh, sys, os, json
import numpy as np

out = sys.argv[sys.argv.index('--') + 1]
L, HGT, TH = 4.0, 2.8, 0.3
COLORS = {'wall_white': (0.90, 0.89, 0.86), 'wall_beige': (0.86, 0.80, 0.62), 'wall_cream': (0.90, 0.86, 0.74)}
PX = 512                               # texture: 4 m x 2.8 m (+ the coping's strip)


def noise(h, w, scale, rs):
    small = rs.rand(h // scale + 2, w // scale + 2).astype(np.float32)
    big = np.kron(small, np.ones((scale, scale), np.float32))[:h, :w]
    for _ in range(3): big = (big + np.roll(big, scale // 2, 0) + np.roll(big, scale // 2, 1)) / 3
    big -= big.min(); return big / max(1e-4, big.max())


def wall_texture(col, seed):
    rs = np.random.RandomState(seed)
    H, W = int(PX * HGT / L), PX
    y = np.linspace(0, 1, H)[:, None]                                    # 0 top, 1 foot
    img = np.ones((H, W, 3), np.float32) * np.array(col, np.float32)
    # render: fine grain and broad patches
    img *= (0.94 + 0.08 * noise(H, W, 3, rs) + 0.06 * noise(H, W, 40, rs))[..., None]
    # damp streaks running down from the coping
    streak = noise(1, W, 6, rs)[0] ** 3
    run = np.exp(-y * (2.0 + 6 * noise(1, W, 10, rs)[0]))
    img *= (1 - 0.35 * streak[None, :] * run)[..., None] * np.array([1.0, 0.98, 0.94], np.float32)
    # stains at the foot (splash, moss): grey-green, rising unevenly
    foot = np.clip((y - 0.62 - 0.2 * noise(1, W, 24, rs)[0]) * 4, 0, 1) * (0.5 + 0.5 * noise(H, W, 10, rs))
    img = img * (1 - 0.45 * foot[..., None]) + foot[..., None] * 0.45 * np.array([0.42, 0.44, 0.36], np.float32)
    # a few patched or flaked spots
    spots = (noise(H, W, 14, rs) > 0.86).astype(np.float32)
    img *= (1 - 0.12 * spots)[..., None]
    return np.clip(img, 0, 1)


bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
made = []
models = json.load(open(os.path.join(out, 'models.json'))) if os.path.exists(os.path.join(out, 'models.json')) else {}
for k, (name, col) in enumerate(COLORS.items()):
    tex = wall_texture(col, 7 + k)
    H, W = tex.shape[:2]
    img = bpy.data.images.new(name, W, H)
    rgba = np.concatenate([tex[::-1], np.ones((H, W, 1), np.float32)], -1)   # (Blender: rows from the bottom)
    img.pixels = rgba.ravel(); img.file_format = 'JPEG'
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.9
    t = mat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img
    mat.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    # the wall: a box along +y (Blender; glTF -z: from its start at z = 0), its faces mapped on the texture (the length across it)
    bm = bmesh.new()
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(TH, L, HGT), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, L / 2, HGT / 2), verts=bm.verts)
    # coping: a slightly wider slab on top
    top = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(TH + 0.08, L, 0.08), verts=top['verts'])
    bmesh.ops.translate(bm, vec=(0, L / 2, HGT + 0.04), verts=top['verts'])
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.5: l[uv].uv = (c.x / L + 0.5, 0.02)
            elif abs(n.x) > 0.5: l[uv].uv = (c.y / L, c.z / HGT)
            else: l[uv].uv = (c.x / L, c.z / HGT)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    root = bpy.data.objects.new(name, None); coll.objects.link(root); made.append(root)
    for lv in range(4):
        ob = bpy.data.objects.new(f'lod{lv}', me); coll.objects.link(ob); ob.parent = root; made.append(ob)
    models[name] = {'file': 'walls.glb', 'root': name, 'frontYaw': 0.0, 'size': [TH, HGT, L],
                    'colliders': [[0.0, HGT / 2, -L / 2, TH, HGT, L]]}
for x in coll.objects: x.select_set(x in made)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'walls.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
json.dump(models, open(os.path.join(out, 'models.json'), 'w'), indent=1)
print('WALLS', list(COLORS), os.path.getsize(os.path.join(out, 'walls.glb')) // 1000, 'kB')
