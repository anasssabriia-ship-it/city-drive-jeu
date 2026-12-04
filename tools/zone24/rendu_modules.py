"""Planche de contrôle des modules (3/4 avant gauche, façade vers -Y) -> comparaisons/zone24_20261125/modules/<nom>.png"""
import bpy, math, os, json
from mathutils import Vector
R = 'C:/dev/game/'; D = R + 'assets/zone24/modules/'; O = R + 'comparaisons/zone24_20261125/modules/'; os.makedirs(O, exist_ok=True)
cat = json.load(open(D + 'modules.json'))
for nom in cat:
    if nom.endswith('_ocre'): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D + nom + '.glb')
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'; sc.display.shading.light = 'STUDIO'
    sc.render.resolution_x, sc.render.resolution_y = 420, 420; sc.view_settings.view_transform = 'Standard'
    m = cat[nom]; W, Dp, H = m['largeur'], m['profondeur'], m['hauteur']; c = Vector((W / 2, Dp / 2, H / 2)); r = max(W, H, Dp) * 1.6
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = c + Vector((-0.55 * r, -0.85 * r, 0.35 * r)); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = O + nom + '.png'; bpy.ops.render.render(write_still=True)
