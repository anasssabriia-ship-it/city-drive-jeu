# rendu Blender de la tête de morocco_tissu (normales du fichier) sous un soleil rasant : facettes dans le maillage ?
import bpy, sys, math
argv = sys.argv[sys.argv.index('--') + 1:]
glb, sortie, mode = argv[0], argv[1], argv[2] if len(argv) > 2 else 'fichier'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for o in bpy.data.objects:
    if o.type == 'MESH':
        if mode == 'plat':
            for p in o.data.polygons: p.use_smooth = False
        o.data.materials.clear()
mat = bpy.data.materials.new('gris'); mat.use_nodes = True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.6, 0.45, 0.35, 1)
mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
for o in bpy.data.objects:
    if o.type == 'MESH': o.data.materials.append(mat)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.scene.collection.objects.link(cam)
cam.location = (0.0, -0.6, 1.66); cam.rotation_euler = (math.radians(90), 0, 0); cam.data.lens = 85
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); bpy.context.scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(60), 0, math.radians(-70)); sun.data.energy = 4
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.3
s = bpy.context.scene; s.camera = cam; s.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE'
s.render.resolution_x = 600; s.render.resolution_y = 600; s.render.filepath = sortie
bpy.ops.render.render(write_still=True)
