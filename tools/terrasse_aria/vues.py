# Rendus orthographiques du café Aria (Blender, workbench texturé) : dessus + 4 faces.
import bpy, sys, math, mathutils, os
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
src = argv[0] if argv else r'C:\dev\game\assets\godot\angle_cafe_light.glb'
out = argv[1] if len(argv)>1 else r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve'
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 2048; sc.render.resolution_y = 2048
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
def rend(nom, loc, rot, scale, rx=2048, ry=2048):
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    cam.location = loc; cam.rotation_euler = rot; cam.data.ortho_scale = scale
    cam.data.clip_start=0.001; cam.data.clip_end=100
    sc.render.filepath = os.path.join(out, nom + '.png'); bpy.ops.render.render(write_still=True)
# boîte : x -0.5..0.5, y -0.44..0.44, z -0.33..0.33
rend('dessus', (0,0,3), (0,0,0), 1.05)
rend('face_ymoins', (0,-3,0), (math.pi/2,0,0), 1.05, 2048, 1400)
rend('face_yplus', (0,3,0), (math.pi/2,0,math.pi), 1.05, 2048, 1400)
rend('face_xplus', (3,0,0), (math.pi/2,0,math.pi/2), 1.05, 2048, 1400)
rend('face_xmoins', (-3,0,0), (math.pi/2,0,-math.pi/2), 1.05, 2048, 1400)
