import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\rochers_plage\route_avenue_lite.glb')
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
import mathutils
pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print('BORNES', tuple(round(v, 2) for v in mn), tuple(round(v, 2) for v in mx))
sc = bpy.context.scene; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(mx.x - mn.x, mx.y - mn.y)
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); c = (mn + mx) / 2; co.location = (c.x, c.y, mx.z + 50); sc.camera = co
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = 2800; sc.render.resolution_y = 4200; sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0, 0, 0)
for o in objs:
    for s in o.material_slots:
        nt = s.material.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); em = nt.nodes.new('ShaderNodeEmission')
        tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and 'Color' in [l.to_socket.name for l in n.outputs['Color'].links] + ['Color'])
        bc = next((l.from_node for l in next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].links), tex)
        nt.links.new(bc.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
sc.render.filepath = r'C:\dev\game\tools\route_avenue\dessus_hd.png'; bpy.ops.render.render(write_still=True)
co.location = (c.x, mn.y - 8, mx.z + 4); co.rotation_euler = (1.2, 0, 0); cam.type = 'PERSP'; cam.lens = 24
sc.render.filepath = r'C:\dev\game\tools\route_avenue\biais.png'; bpy.ops.render.render(write_still=True)

