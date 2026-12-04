import bpy, os, math
from mathutils import Vector
SRC = r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model.usdz'
OUT = r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model_textured.usdz'
TEXDIR = r'C:\dev\game\reports\agentic_usdz_textures'
HEIGHT = os.path.join(TEXDIR,'wall_height.png')
os.makedirs(TEXDIR,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=SRC)
# Photo-derived, seamless plaster tiles from the real beige_climatiseurs wall sample.
for mat in bpy.data.materials:
    if mat.name not in {'rodin_material_3','rodin_material_5','rodin_material_7','rodin_material_8'} or not mat.use_nodes: continue
    bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs: continue
    path=os.path.join(TEXDIR,mat.name+'_plaster.png')
    teximg=bpy.data.images.load(path, check_existing=False); teximg.colorspace_settings.name='sRGB'; teximg.filepath=path
    node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.name='Photo plaster - beige_climatiseurs';node.image=teximg;node.extension='REPEAT';node.interpolation='Linear'
    heightimg=bpy.data.images.load(HEIGHT,check_existing=True);heightimg.colorspace_settings.name='Non-Color'
    hnode=mat.node_tree.nodes.new('ShaderNodeTexImage');hnode.name='Plaster micro relief';hnode.image=heightimg;hnode.extension='REPEAT';hnode.interpolation='Linear'
    bump=mat.node_tree.nodes.new('ShaderNodeBump');bump.name='Subtle plaster relief';bump.inputs['Strength'].default_value=0.12;bump.inputs['Distance'].default_value=0.006
    coord=mat.node_tree.nodes.new('ShaderNodeTexCoord');mapping=mat.node_tree.nodes.new('ShaderNodeVectorMath');mapping.operation='SCALE';mapping.inputs[3].default_value=1/2.5
    mat.node_tree.links.new(coord.outputs['UV'],mapping.inputs[0]);mat.node_tree.links.new(mapping.outputs['Vector'],node.inputs['Vector']);mat.node_tree.links.new(mapping.outputs['Vector'],hnode.inputs['Vector'])
    mat.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color']);mat.node_tree.links.new(hnode.outputs['Color'],bump.inputs['Height']);mat.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    print('TEXTURE_APPLIQUEE',mat.name,path)
# Stable world-space 2.5 m UVs on all facade, return, and horizontal faces; USD model had no facade UVs.
for ob in bpy.context.scene.objects:
    if ob.type!='MESH':continue
    uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
    for poly in ob.data.polygons:
        normal=ob.matrix_world.to_3x3() @ poly.normal
        if abs(normal.y)>=max(abs(normal.x),abs(normal.z)):
            axes=(0,2) # roof / horizontal face
        elif abs(normal.x)>=abs(normal.z):
            axes=(2,1) # east / west return
        else:
            axes=(0,1) # front / rear elevation
        for li in poly.loop_indices:
            v=ob.matrix_world @ ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv=(v[axes[0]]/2.5,v[axes[1]]/2.5)
# Save a review render with brighter neutral light.
sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1400;sc.render.resolution_y=1200;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.filepath=r'C:\dev\game\reports\agentic_usdz_textured_preview.png'
sc.view_settings.view_transform='Standard';sc.view_settings.look='Medium High Contrast';sc.view_settings.exposure=0.0
sc.world=bpy.data.worlds.new('PreviewWorld');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.8,0.8,0.8,1);sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.5
objs=[o for o in sc.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)));hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)));center=(lo+hi)/2
plane_mat=bpy.data.materials.new('Preview floor');plane_mat.diffuse_color=(0.82,0.82,0.82,1)
bpy.ops.mesh.primitive_plane_add(size=100,location=(center.x,lo.y-0.2,center.z),rotation=(math.radians(90),0,0));floor=bpy.context.object;floor.name='Preview floor';floor.data.materials.append(plane_mat)
for name,loc,power,size in [('Key',(center.x+18,center.y+35,center.z+32),8500,24),('Fill',(center.x-30,center.y+18,center.z+8),3500,18)]:
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Preview camera');cam=bpy.data.objects.new('Preview camera',camd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=center+Vector((48,45,42));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();camd.type='ORTHO';camd.ortho_scale=max((hi-lo).x,(hi-lo).y)*1.3
bpy.ops.render.render(write_still=True)
# Blender's USD exporter writes and packages referenced images when the target suffix is .usdz.
for ob in list(bpy.context.scene.objects):
    if ob.name.startswith('Preview floor') or ob.name in {'Key','Fill','Preview camera'}:
        bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.wm.usd_export(filepath=OUT,selected_objects_only=False,export_materials=True,export_uvmaps=True,export_textures_mode='NEW',relative_paths=True,overwrite_textures=True,convert_orientation=False,meters_per_unit=1.0,export_lights=False,export_cameras=False)
print('EXPORTED_USDZ',OUT,os.path.getsize(OUT))
