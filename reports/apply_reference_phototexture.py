import bpy, os
from mathutils import Vector
SRC=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model.usdz'
OUT=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model_textured.glb'
REF=r'C:\dev\game\reports\usdz_reference_photos'
MAPS={role:os.path.join(REF,'enduit_sable_raccord.jpg') for role in ('front','side','rear')}
WALLS={'rodin_material_3','rodin_material_5','rodin_material_7'}
FRONT=('Central_bow_frontage','West_loggia_elevation','East_ribbon_elevation')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=SRC)
mesh=[o for o in bpy.context.scene.objects if o.type=='MESH']
# Determine image-to-building UV extents in the USDZ world coordinates (Z is vertical).
def family(names):return [o for o in mesh if any(t in o.name for t in names)]
def bounds(objects):
 p=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
 return ((min(v.x for v in p),max(v.x for v in p)),(min(v.y for v in p),max(v.y for v in p)),(min(v.z for v in p),max(v.z for v in p)))
front_objs=family(FRONT);rear_objs=family(('Rear_elevation',));east_objs=family(('East_return',));west_objs=family(('West_return',));side_objs=east_objs+west_objs
bfront= bounds(front_objs); brear=bounds(rear_objs); bside=bounds(side_objs)
print('UV_RANGES','front',bfront,'side',bside,'rear',brear)
# One photo material per existing wall finish and facade orientation; window / trim / metal materials remain intact.
tex_images={}
for role,path in MAPS.items():
 im=bpy.data.images.load(path,check_existing=True);im.colorspace_settings.name='sRGB';im.filepath=path;tex_images[role]=im
variants={}
def textured_material(src,role):
 key=(src.name,role)
 if key in variants:return variants[key]
 m=src.copy();m.name=src.name+'_photo_'+role
 bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not bs: return src
 for link in list(m.node_tree.links):
  if link.to_node==bs and link.to_socket==bs.inputs['Base Color']:m.node_tree.links.remove(link)
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.name='Enduit reference '+role;tex.image=tex_images[role];tex.extension='REPEAT';tex.interpolation='Linear'
 m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 variants[key]=m
 return m
# Keep the original material on every polygon, then apply the photo only to broad,
# outward-facing wall polygons. This avoids painting the image onto balcony soffits,
# returns, glazing, and the opposite side of each elevation.
for ob in mesh:
 if any(t in ob.name for t in FRONT):role='front';bb=bfront
 elif 'Rear_elevation' in ob.name:role='rear';bb=brear
 elif 'East_return' in ob.name:role='side_east';bb=bside
 elif 'West_return' in ob.name:role='side_west';bb=bside
 else:continue
 role_map='side' if role.startswith('side') else role
 source_slots=list(ob.data.materials)
 photo_slots={}
 for i,mat in enumerate(source_slots):
  if mat and mat.name in WALLS:
   photo_slots[i]=len(ob.data.materials)
   ob.data.materials.append(textured_material(mat,role_map))
 uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
 (xmin,xmax),(ymin,ymax),(zmin,zmax)=bb
 normal_matrix=ob.matrix_world.to_3x3()
 for poly in ob.data.polygons:
  if poly.material_index not in photo_slots: continue
  n=normal_matrix @ poly.normal
  # Main elevations face along Y; returns face along X. Ignore oblique/recessed faces.
  if role=='front' and n.y > -0.30: continue
  if role=='rear' and n.y < 0.30: continue
  if role=='side_east' and n.x < 0.30: continue
  if role=='side_west' and n.x > -0.30: continue
  poly.material_index=photo_slots[poly.material_index]
  for li in poly.loop_indices:
   p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co
   # World-aligned 8 m tiles keep plaster grain the same size on every elevation.
   u=(p.y if role.startswith('side') else p.x)/8.0
   v=p.z/8.0
   uv.data[li].uv=(u,v)
print('TEXTURED_MATERIAL_VARIANTS',len(variants),'WALL_FAMILIES',len(front_objs),len(side_objs),len(rear_objs))
# Render preview with a proper Z-up floor and camera.
sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1400;sc.render.resolution_y=1200;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.filepath=r'C:\dev\game\reports\agentic_usdz_reference_texture_preview.png'
sc.view_settings.view_transform='Standard';sc.view_settings.look='Medium High Contrast';sc.view_settings.exposure=0.0
sc.world=bpy.data.worlds.new('PreviewWorld');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.8,0.8,0.8,1);sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.55
pts=[o.matrix_world@Vector(c) for o in mesh for c in o.bound_box];lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)));hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)));center=(lo+hi)/2
fm=bpy.data.materials.new('Preview floor');fm.diffuse_color=(0.75,0.75,0.75,1)
bpy.ops.mesh.primitive_plane_add(size=140,location=(center.x,center.y,lo.z-0.2));floor=bpy.context.object;floor.name='Preview floor';floor.data.materials.append(fm)
for name,loc,power,size in [('Key',(center.x+20,center.y-30,center.z+40),9000,25),('Fill',(center.x-35,center.y-5,center.z+18),3500,20)]:
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;ob=bpy.data.objects.new(name,ld);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Preview camera');cam=bpy.data.objects.new('Preview camera',camd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=center+Vector((42,-58,35));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();camd.type='ORTHO';camd.ortho_scale=max((hi-lo).x,(hi-lo).z)*1.25
bpy.ops.render.render(write_still=True)
# Exclude preview-only helpers from the delivered model.
for ob in list(sc.objects):
 if ob.name in {'Preview floor','Key','Fill','Preview camera'}:bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_texcoords=True,export_normals=True,export_materials='EXPORT',export_cameras=False,export_lights=False,export_image_format='AUTO',export_apply=False)
print('EXPORTED',OUT,os.path.getsize(OUT))
