# Vue de dessus coupée sous l'auvent (z < Z) + analyse des îlots de géométrie de la terrasse.
import bpy, bmesh, sys, math, os, json
from mathutils import Vector
out = r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
o = bpy.data.objects['rebuilt']
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
for zc in (-0.19, -0.26):
    sc.render.resolution_x = 2048; sc.render.resolution_y = 2048
    cam.location = (0, 0, zc); cam.rotation_euler = (0, 0, 0); cam.data.ortho_scale = 1.05
    cam.data.clip_start = 0.0005; cam.data.clip_end = 1
    sc.render.filepath = os.path.join(out, 'coupe_z%d.png' % int(-zc*100)); bpy.ops.render.render(write_still=True)
# îlots
bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
seen = set(); iles = []
for v in bm.verts:
    if v.index in seen: continue
    pile = [v]; seen.add(v.index); idx = []
    while pile:
        a = pile.pop(); idx.append(a.index)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen: seen.add(b.index); pile.append(b)
    co = [bm.verts[i].co for i in idx]
    mn = [min(c[k] for c in co) for k in range(3)]; mx = [max(c[k] for c in co) for k in range(3)]
    iles.append({'n': len(idx), 'min': [round(x,4) for x in mn], 'max': [round(x,4) for x in mx]})
iles.sort(key=lambda d: -d['n'])
print('ILES', len(iles))
for d in iles[:40]: print('ILE', d)
json.dump(iles, open(os.path.join(out, 'iles.json'), 'w'))
