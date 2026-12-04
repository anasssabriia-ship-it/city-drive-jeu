# Vue de dessus de la terrasse du café Aria (faces sous 2,2 m seulement) pour repérer chaises et clients cuits.
import bpy, bmesh, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
S = 33.687671661377; sol = -0.328
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for f in list(bm.faces):
        if (f.calc_center_median().z - sol) * S > 2.0: bm.faces.remove(f)
    bm.to_mesh(o.data); bm.free()
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'
for m in bpy.data.materials:
    if m.node_tree:
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        t = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
        if b and t:
            e = m.node_tree.nodes.new('ShaderNodeEmission'); out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
            m.node_tree.links.new(t.outputs['Color'], e.inputs['Color']); m.node_tree.links.new(e.outputs[0], out.inputs['Surface'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, 0, 3); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.0
sc.render.resolution_x = sc.render.resolution_y = 2000
sc.render.filepath = r'C:\dev\game\tools\rues_facades\aria\dessus.png'
bpy.ops.render.render(write_still=True)
