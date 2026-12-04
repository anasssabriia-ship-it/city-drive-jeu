"""Render 4 crisp Eevee turnaround views (3/4 hero, front ortho, rear 3/4, aerial) of a rebuilt GLB
and stitch a side-by-side comparison plate: Reference Sheet (left) | New 3D Model (right).
Usage:
    blender -b --python render_compare.py -- <cle> [hero_side: d|g]
"""
import bpy
import sys
import math
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
cle = args[0]
hero = args[1] if len(args) > 1 else 'd'

import os
ROOT = Path(r'C:\dev\game\gemini_results\immeubles_refaits')
SUF = os.environ.get('RENDER_SUFFIX', '')
GLB = ROOT / ('glbs_photo' if SUF else 'glbs') / f'{cle}.glb'
REF_PNG = Path(rf'C:\dev\game\assets\bourgonne\planches\{cle}.png')
REND = ROOT / ('rendus' + SUF)
REND.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(GLB))

sc = bpy.context.scene
obs = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) * 0.5
size = hi - lo

for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass

sc.render.resolution_x = 960
sc.render.resolution_y = 820
sc.view_settings.view_transform = 'Standard'

w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.94, 0.95, 0.98, 1.0)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.65
sc.world = w

# Key sun light (warm Casablanca sunlight)
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.data.energy = 3.2
sun.data.angle = math.radians(3.5)
sun.rotation_euler = (math.radians(48), 0, math.radians(-30 if hero == 'g' else 30))

# Subtle cool fill sun from back/opposite side so rear elevation is well-lit
bpy.ops.object.light_add(type='SUN')
fill = bpy.context.object
fill.data.energy = 1.1
fill.data.color = (0.88, 0.93, 1.0)
fill.rotation_euler = (math.radians(42), 0, math.radians(150 if hero == 'g' else -150))

# Ground plane
bpy.ops.mesh.primitive_plane_add(size=max(size) * 8, location=(c.x, c.y, lo.z - 0.02))
g = bpy.context.object
mt = bpy.data.materials.new('sol')
mt.use_nodes = True
mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.94, 0.94, 0.94, 1.0)
mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
g.data.materials.append(mt)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 5000

az_hero = -36 if hero == 'g' else 36
az_back = 152 if hero == 'g' else 208
VUES = [
    ('hero', az_hero, 14, 1.05, 'PERSP'),
    ('face', 0, 2, 1.0, 'ORTHO'),
    ('arriere', az_back, 14, 1.05, 'PERSP'),
    ('dessus', az_hero * 0.9, 44, 1.12, 'PERSP'),
]

for nm, az, el, k, typ in VUES:
    A, E = math.radians(az), math.radians(el)
    cam.data.type = typ
    r = max(size.x, size.y, size.z) * 2.15 * k
    cam.location = c + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * r
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if typ == 'ORTHO':
        cam.data.ortho_scale = max(size.x, size.z) * 1.12
    else:
        cam.data.lens = 48.0
    sc.render.filepath = str(REND / f'{cle}_{nm}.png')
    bpy.ops.render.render(write_still=True)

print(f'RENDERED 4 views for {cle}')
