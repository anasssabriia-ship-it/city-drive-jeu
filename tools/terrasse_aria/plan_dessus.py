# Vues de dessus de la terrasse coupées à différentes hauteurs (texture + hauteur en couleur). 1 px = 1,12 cm.
import bpy, os, numpy as np
S = 33.687; Z0 = -0.3144
out = r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
o = bpy.data.objects['rebuilt']; me = o.data
# couleur = hauteur au-dessus du sol de la terrasse (0..2,4 m), rampe
h = np.array([(v.co.z - Z0)*S for v in me.vertices])
ca = me.color_attributes.new('haut', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ca
import colorsys
cols = []
for x in h:
    t = min(max(x/2.0, 0), 1)
    r, g, b = colorsys.hsv_to_rgb(0.75*(1-t), 1, 1) if x > 0.05 else (0.2, 0.2, 0.2)
    cols += [r, g, b, 1]
ca.data.foreach_set('color', cols)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.9
sc.render.resolution_x = 2700; sc.render.resolution_y = 1200
cam.location = (0, -0.245, 0); cam.rotation_euler = (0, 0, 0)
cam.data.clip_end = 1
for coupe in (2.4, 1.9, 0.95):
    cam.location.z = Z0 + coupe/S; cam.data.clip_start = 0.0002
    for mode, nom in (('TEXTURE', 'tex'), ('VERTEX', 'haut')):
        sc.display.shading.light = 'STUDIO' if mode == 'TEXTURE' else 'FLAT'
        sc.display.shading.color_type = mode
        sc.render.filepath = os.path.join(out, 'plan_%s_%03d.png' % (nom, int(coupe*100))); bpy.ops.render.render(write_still=True)
