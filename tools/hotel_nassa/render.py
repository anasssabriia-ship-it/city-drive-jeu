"""Reimport the delivered GLB, validate and render it, without touching the asset."""
from pathlib import Path
import bpy, json, struct, hashlib, math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'assets/custom_buildings/hotel_nassa'
p=OUT/'hotel_nassa_3d_v2.glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world@Vector(v) for o in objects for v in [p.co for p in o.data.vertices]]
lo=Vector([min(v[i] for v in pts) for i in range(3)]); hi=Vector([max(v[i] for v in pts) for i in range(3)])
raw=p.read_bytes();size=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+size])
base_pts=[o.matrix_world@v.co for o in objects if o.name=='Sol' for v in o.data.vertices]
checks={'glb_imported':bool(objects),'finite_vertices':all(math.isfinite(c) for o in objects for v in o.data.vertices for c in v.co),'textures_embedded':all('bufferView' in im for im in g.get('images',[])),'site_width':59.9 < max(v.x for v in base_pts)-min(v.x for v in base_pts) < 60.1,'site_depth':37.9 < max(v.y for v in base_pts)-min(v.y for v in base_pts) < 38.2,'above_grade':lo.z >= -.02,'bedroom_reveals':any(o.name.startswith('Joues de fenetres') for o in objects),'self_contained':all('uri' not in buf for buf in g.get('buffers',[]))}
from mathutils.bvhtree import BVHTree
def tree_for(prefix):
    oo=[o for o in objects if o.name.startswith(prefix)]; vv=[];ff=[]
    for o in oo:
        offset=len(vv);vv.extend([o.matrix_world@v.co for v in o.data.vertices]);ff.extend([tuple(offset+i for i in f.vertices) for f in o.data.polygons])
    return BVHTree.FromPolygons(vv,ff)
facade_tree=tree_for('Facade principale'); glass_tree=tree_for('Vitrages'); entrance_tree=tree_for('Entree')
clear=0; recessed=0
for floor in range(4):
    for bay in range(13):
        origin=Vector((-10.5+3*bay,3.0,4+2.8*floor+.82));direction=Vector((0,1,0))
        clear+=facade_tree.ray_cast(origin,direction,2)[0] is None
        hit=glass_tree.ray_cast(origin,direction,2)[0]
        recessed+=hit is not None and hit.y>4.5
checks['52_real_window_openings']=clear==52
checks['52_recessed_glazing_panels']=recessed==52
checks['arch_open']=entrance_tree.ray_cast(Vector((-20,-8,3)),Vector((0,1,0)),3)[0] is None
(OUT/'validation.json').write_text(json.dumps({'checks':checks,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'bounds_min':list(lo),'bounds_max':list(hi)},indent=2));assert all(checks.values()),checks
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=True
s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='AgX'
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.9,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.5
bpy.ops.object.light_add(type='AREA',location=(0,-18,30));o=bpy.context.object;o.data.energy=12000;o.data.shape='DISK';o.data.size=30;o.rotation_euler=(Vector((0,2,0))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN',location=(0,0,20));o=bpy.context.object;o.data.energy=2;o.data.angle=.12;o.rotation_euler=(.4,-.4,-.4)
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.025));o=bpy.context.object
m=bpy.data.materials.new('Studio floor');m.diffuse_color=(.92,.92,.92,1);o.data.materials.append(m)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=500;cam.data.sensor_fit='HORIZONTAL'
for name,direction,res in [('perspective',(-.75,-1.9,.50),(1800,1100)),('facade',(0,-1,.04),(1800,800)),('toiture',(-1,-1.5,1.5),(1800,1300)),('arriere',(1,1.5,.65),(1600,1000))]:
    center=(lo+hi)/2;cam.location=center+Vector(direction).normalized()*80;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix().transposed();pr=[rot@(v-center) for v in pts];xmin,xmax=min(v.x for v in pr),max(v.x for v in pr);ymin,ymax=min(v.y for v in pr),max(v.y for v in pr)
    cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.13
    s.render.resolution_x,s.render.resolution_y=res;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('VALIDATED', checks)

center=Vector((-20,-5,3.3));cam.location=center+Vector((-8,-16,5));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=12
s.render.resolution_x=1200;s.render.resolution_y=1200;s.render.filepath=str(OUT/'entree.png');bpy.ops.render.render(write_still=True)
(OUT/'render_manifest.json').write_text(json.dumps({'model_sha256':hashlib.sha256(raw).hexdigest(),'views':{name:hashlib.sha256((OUT/(name+'.png')).read_bytes()).hexdigest() for name in ['perspective','facade','toiture','arriere','entree']}},indent=2))
