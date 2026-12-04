# Aperçu du kit (Blender, EEVEE) : toutes les pièces sur un mur blanc -> assets/rues_facades/apercu_kit.png
import bpy, os, glob, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
J = r'C:\dev\game\assets\rues_facades'
fs = sorted(glob.glob(J + r'\kit\*.glb')) + sorted(glob.glob(J + r'\interieurs\*.glb'))[:2]
y = 0
for f in fs:
    av = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    for o in set(bpy.data.objects) - av:
        if o.parent is None:
            o.location = (0, -y, 1.6 if 'boutique' not in f else 0.0)
            if 'boutique' in f: o.scale = (1.5, 2.5, 2.6)
            if 'rideau' in f: o.scale = (1, 2.2, 2.4); o.location.z = 0
    y += 0.9 if 'boutique' not in f and 'rideau' not in f else 2.6
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.001, -y / 2, 2)); mur = bpy.context.active_object
mur.rotation_euler = (0, math.pi / 2, 0); mur.scale = (5, y + 2, 1)
m = bpy.data.materials.new('mur'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.75, 0.73, 0.68, 1); mur.data.materials.append(m)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (9, -y / 2, 2.0); cam.rotation_euler = (math.radians(90), 0, math.radians(90)); cam.data.type = 'ORTHO'; cam.data.ortho_scale = y + 1
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), math.radians(-30), math.radians(70)); sun.data.energy = 3
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
sc.render.resolution_x, sc.render.resolution_y = 2400, 560
sc.render.filepath = J + r'\apercu_kit.png'
bpy.ops.render.render(write_still=True)
