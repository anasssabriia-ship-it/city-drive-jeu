"""Rendus de contrôle du Twin Center (2026-12-03) : vue de face (côté des marches, +y) et trois-quarts, perspective.
    blender -b --python tools/twin_center_affine/rendu.py -- modele.glb prefixe_sortie"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 900, 1200
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
try:   # vrai ciel (reflets naturels sur le verre PBR)
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sun_elevation = 0.75; sky.sun_rotation = 2.4
    nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.1
except Exception:
    nt.nodes['Background'].inputs[0].default_value = (0.75, 0.82, 0.92, 1); nt.nodes['Background'].inputs[1].default_value = 0.8
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'

bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.05)); mt = bpy.data.materials.new('sol'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.35, 0.34, 1); bpy.context.object.data.materials.append(mt)
s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.5; so = bpy.data.objects.new('s', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(150))
cam = bpy.data.cameras.new('c'); cam.lens = 40; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cible = Vector((0, 15, 60))
for nom, pos in (('face', (0, 230, 45)), ('34', (150, 190, 70)), ('haut', (60, 120, 150)), ('pres', (55, 75, 30))):
    co.location = pos; co.rotation_euler = (cible - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = a[1] + '_' + nom + '.png'; bpy.ops.render.render(write_still=True)
