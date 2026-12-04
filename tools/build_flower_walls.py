"""What grows over the garden walls of the villa quarter (the user's picture,
~/Téléchargements/Gemini_Generated_Image_oq3gdboq3gdboq3g.jpeg: white
rendered walls, a hedge over them, bougainvillea pouring over their top
down the street side), made with the villa kit of tools/build_villas.py (its
leafy masses, its textures cut from the user's pictures), as models for
src/detailedBuildings.js like the villas: in meters, 5 m long, the front
(street side) at z = 0, centered across, lod0..lod3.

    blender -b --python tools/build_flower_walls.py -- <out dir>

Writes <out dir>/flowers.glb (roots flower_red, flower_pink, flower_mixed, flower_green)
and adds them to <out dir>/models.json.
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_villas as BV

out = sys.argv[sys.argv.index('--') + 1]
L, H, TH = 5.0, 2.4, 0.3
LOD = [1.0, 0.45, 0.18, 0.06]
X = Vector((1, 0, 0))


def pink():
    """The bougainvillea picture, its red flowers turned magenta-pink (the leaves kept)."""
    a = BV.photo('bougain')
    red = np.clip((a[..., 0] - a[..., 1]) * 3, 0, 1)[..., None]
    lum = a.mean(2, keepdims=True)
    p = np.clip(np.array([0.74, 0.26, 0.48]) * (lum / max(1e-3, float(lum.mean()))), 0, 1)
    red = red * 0.8                # (some of the flowers back to the leaves: less of a pink block)
    return (a * (1 - red) + p * red)[::-1]


bpy.ops.wm.read_factory_settings(use_empty=True)
models = json.load(open(os.path.join(out, 'models.json')))
for k in [k for k in models if k.startswith('flower_')]: models.pop(k)
coll = bpy.context.scene.collection
made = []
# (seed, flowers: [(material, share of the clumps)])
LOOKS = {'flower_red': (31, [('bougain', 0.85), ('hedge', 0.15)]), 'flower_pink': (32, [('bougain_pink', 0.85), ('hedge2', 0.15)]),
         'flower_mixed': (33, [('bougain_pink', 0.4), ('oleander', 0.35), ('hedge', 0.25)]),
         'flower_green': (34, [('hedge', 1.0)])}
for name, (seed, flowers) in LOOKS.items():
    k = BV.Kit(name, seed)
    BV.materials(k, {'house_color': (0.93, 0.93, 0.92)})
    k.mats.get('bougain_pink', pink, (2.6, 1.3))
    r = k.rng
    # (no wall: the garden walls are continuous meshes of their own, tools/build_wall_runs.py;
    # here only what grows over them)
    # the hedge over it, from behind (the garden), its top uneven
    # the hedge over the wall: one straight band the piece's whole length (and
    # over its neighbours' ends: the pieces join into one hedge along the street)
    k.lumpy('hedge', Vector((0, TH + 0.5, H - 0.3)), X, L + 0.8, 1.2, 1.2, lump=0.18, round_ends=False)
    pick_mat = lambda: flowers[int(np.searchsorted(np.cumsum([s for _, s in flowers]), r.uniform(0, 0.999)))][0]
    # flowers on the hedge's top and street side, and a few tufts hanging over the wall
    x = -L / 2 + r.uniform(0, 0.5)
    while x < L / 2 - 0.3:
        w = r.uniform(0.8, 1.8)
        mat = pick_mat()
        if mat not in ('hedge', 'hedge2'):
            k.lumpy(mat, Vector((min(x + w / 2, L / 2 - 0.4), TH * 0.4, H + 0.2)), X, w, 0.8, 0.9 + r.uniform(0, 0.3), lump=0.22, cell=0.25)
            if r.random() < 0.7:
                drop = r.uniform(0.4, 1.1)
                k.lumpy(mat, Vector((min(x + w / 2, L / 2 - 0.4), -0.15, H - drop + 0.1)), X, w * 0.7, 0.35, drop + 0.15, lump=0.2, cell=0.2)
        x += w + r.uniform(0.0, 0.8)
    parts = k.finish()
    root = bpy.data.objects.new(name, None); coll.objects.link(root); made.append(root)
    meshes = []
    for mat, bm in parts:
        me = bpy.data.meshes.new(f'{name}_{mat.name}'); bm.to_mesh(me); me.materials.append(mat)
        meshes.append(me)
    # one mesh per level: the parts joined
    for lv, share in enumerate(LOD):
        obs = []
        for me in meshes:
            ob = bpy.data.objects.new('tmp', me.copy()); coll.objects.link(ob); obs.append(ob)
        bpy.ops.object.select_all(action='DESELECT')
        for ob in obs: ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active; ob.name = f'lod{lv}'
        if share < 1.0:
            d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = share
            bpy.ops.object.modifier_apply(modifier=d.name)
        ob.parent = root; made.append(ob)
    # (frontYaw: the model's length turned onto its z, which an instance's k stretches)
    models[name] = {'file': 'flowers.glb', 'root': name, 'frontYaw': math.pi / 2, 'size': [L, H + 1.2, 2.0],
                    'colliders': []}
    print('FLOWERS', name, sum(len(m.polygons) for m in meshes), 'faces', flush=True)
for x_ in coll.objects: x_.select_set(x_ in made)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'flowers.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=86)
json.dump(models, open(os.path.join(out, 'models.json'), 'w'), indent=1)
print('FLOWERS written', os.path.getsize(os.path.join(out, 'flowers.glb')) // 1000, 'kB')
