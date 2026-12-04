"""Inspect and render the delivered GLB after reimport, Blender 5."""
from pathlib import Path
import bpy, json, struct, hashlib, math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/custom_buildings/contemporary_coffee_shop'
p=OUT/'contemporary_coffee_shop_3d_v2.glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)])
raw=p.read_bytes();size=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+size])
checks={'glb_imported':bool(objects),'finite_vertices':all(math.isfinite(c) for o in objects for v in o.data.vertices for c in v.co),'textures_embedded':all('bufferView' in im for im in g.get('images',[])),'width':28<hi.x-lo.x<30,'glass_exported':any(m.get('alphaMode')=='BLEND' for m in g['materials'])}
(OUT/'validation.json').write_text(json.dumps({'checks':checks,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'bounds_min':list(lo),'bounds_max':list(hi)},indent=2));assert all(checks.values()),checks
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='AgX'
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.8,.85,.95,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.55
bpy.ops.object.light_add(type='AREA',location=(-4,-12,18));o=bpy.context.object;o.data.energy=6500;o.data.shape='DISK';o.data.size=15;o.rotation_euler=(Vector((0,2,0))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.data.energy=2;o.data.angle=.1;o.rotation_euler=(.45,-.35,-.4)
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.02));o=bpy.context.object;m=bpy.data.materials.new('Studio floor');m.diffuse_color=(.78,.78,.78,1);o.data.materials.append(m)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=1000;cam.data.sensor_fit='HORIZONTAL'
for name,direction,res in [('perspective',(1,-2,.63),(1600,950)),('facade',(0,-1,.12),(1600,800)),('toiture',(1,-1.5,1.6),(1600,1100)),('arriere',(1,1.7,.65),(1500,900))]:
    center=(lo+hi)/2;cam.location=center+Vector(direction).normalized()*80;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix().transposed();pr=[rot@(v-center) for v in pts];xmin,xmax=min(v.x for v in pr),max(v.x for v in pr);ymin,ymax=min(v.y for v in pr),max(v.y for v in pr)
    cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.12
    s.render.resolution_x,s.render.resolution_y=res;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('VALIDATED',checks)
