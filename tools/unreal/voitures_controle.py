# Contrôle (2026-11-13) : caisse + portière ouverte à 55° d'une voiture faite par voiture_squelette.py --porte, vue de
# l'avant gauche (côté conducteur).  blender -b -P voitures_controle.py -- export_unreal/voitures/<nom>.glb sortie.png
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
base = os.path.splitext(src)[0]
info = json.load(open(base + '.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
for r in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'):
    av = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath('%s_%s.glb' % (base, r)))
    for o in set(bpy.context.scene.objects) - av:
        if o.parent is None: o.location = Vector(info['roues'][r])
av = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(base + '_porte.glb'))
ch = Vector(info['porte']['charniere']); s = info['porte']['cote']
for o in set(bpy.context.scene.objects) - av:
    if o.parent is None:
        o.location = ch; o.rotation_mode = 'XYZ'; o.rotation_euler = (0, 0, -s * math.radians(55))
        for m in (o.data.materials if o.type == 'MESH' else []): pass
sc = bpy.context.scene
L = info['porte']['longueur']
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (L * 1.6, s * L * 1.7, 2.6)
d = Vector((0, 0, 0.6)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 32
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 900; sc.render.resolution_y = 600
sc.render.filepath = os.path.abspath(dst)
bpy.ops.render.render(write_still=True)
