"""Reimport the delivered GLB, validate and render it, without touching the asset."""
from pathlib import Path
import bpy, json, struct, hashlib, math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'assets/custom_buildings/vespucci_beach_cafe'
p=OUT/'vespucci_beach_cafe_3d_v2.glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
lo=Vector([min(v[i] for v in pts) for i in range(3)]); hi=Vector([max(v[i] for v in pts) for i in range(3)])
raw=p.read_bytes();size=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+size])
checks={'glb_imported':bool(objects),'finite_vertices':all(math.isfinite(c) for o in objects for v in o.data.vertices for c in v.co),'textures_embedded':all('bufferView' in im for im in g.get('images',[])),'building_width':38 < hi.x-lo.x < 40,'glass_exported':any(m.get('alphaMode')=='BLEND' for m in g['materials'])}
(OUT/'validation.json').write_text(json.dumps({'checks':checks,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'bounds_min':list(lo),'bounds_max':list(hi)},indent=2));assert all(checks.values()),checks
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True
s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='AgX'
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.9,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.5
bpy.ops.object.light_add(type='AREA',location=(0,-12,18));o=bpy.context.object;o.data.energy=7000;o.data.shape='DISK';o.data.size=20;o.rotation_euler=(Vector((0,2,0))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN',location=(0,0,20));o=bpy.context.object;o.data.energy=2;o.data.angle=.12;o.rotation_euler=(.4,-.4,-.4)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.025));o=bpy.context.object
m=bpy.data.materials.new('Studio floor');m.diffuse_color=(.72,.72,.72,1);o.data.materials.append(m)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=500;cam.data.sensor_fit='HORIZONTAL'
for name,direction,res in [('perspective',(1,-1.9,.7),(1600,850)),('facade',(0,-1,.06),(1800,600)),('toiture',(1,-1.5,1.6),(1600,1000)),('arriere',(1,1.5,.65),(1600,850))]:
    center=(lo+hi)/2;cam.location=center+Vector(direction).normalized()*80;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix().transposed();pr=[rot@(v-center) for v in pts];xmin,xmax=min(v.x for v in pr),max(v.x for v in pr);ymin,ymax=min(v.y for v in pr),max(v.y for v in pr)
    cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.13
    s.render.resolution_x,s.render.resolution_y=res;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('VALIDATED', checks)
