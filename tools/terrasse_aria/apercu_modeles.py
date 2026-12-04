# Aperçu Blender des modèles de la terrasse (contrôle avant Unreal) -> comparaisons/terrasse_aria_20261201/modeles/
import bpy, math, os
A = r'C:\dev\game\assets\terrasse_aria'
O = r'C:\dev\game\comparaisons\terrasse_aria_20261201\modeles'; os.makedirs(O, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(f, loc=(0, 0, 0), rz=0.0, s=(1, 1, 1)):
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, f))
    for o in bpy.context.selected_objects:
        if o.parent is None: o.location = loc; o.rotation_euler.z = rz; o.scale = s
imp('table_ronde.glb'); imp('deco_the.glb', rz=0.5)
for k, c in enumerate(('noir', 'rouge', 'jaune')):
    a = 2*math.pi*k/3; imp('chaise_%s.glb' % c, (0.68*math.cos(a), 0.68*math.sin(a), 0), a+math.pi)
imp('table_rect.glb', (2.2, 0, 0)); imp('deco_cafe.glb', (1.9, 0, 0)); imp('deco_plateau.glb', (2.5, 0, 0))
for k, (dx, dy, a) in enumerate(((1.9, 0.62, -math.pi/2), (2.5, 0.62, -math.pi/2), (1.9, -0.62, math.pi/2), (2.5, -0.62, math.pi/2), (3.13, 0, math.pi))):
    imp('chaise_%s.glb' % ('blanc', 'bleu', 'noir', 'noir', 'rouge')[k], (dx, dy, 0), a)
imp('parasol_ouvert_blanc.glb', (0.0, 0.0, 0)); imp('parasol_ferme_brun.glb', (-1.4, 1.2, 0)); imp('parasol_ouvert_brun.glb', (4.8, 1.5, 0))
imp('table_ronde.glb', (-1.2, -1.4, 0)); imp('deco_mixte.glb', (-1.2, -1.4, 0))
bpy.ops.mesh.primitive_plane_add(size=30); p = bpy.context.active_object
m = bpy.data.materials.new('sol'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.24, 0.23, 1); p.data.materials.append(m)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 1600; sc.render.resolution_y = 1000
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.75, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
from mathutils import Vector
for i, (pos, cible) in enumerate((((4.5, -4.5, 1.9), (1.2, 0, 0.6)), ((1.3, -1.3, 1.25), (0.0, 0.0, 0.6)), ((0.0, -3.5, 3.5), (1.2, 0, 0.5)))):
    cam.location = pos; cam.rotation_euler = (Vector(cible)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(O, 'apercu_%d.png' % i); bpy.ops.render.render(write_still=True)
