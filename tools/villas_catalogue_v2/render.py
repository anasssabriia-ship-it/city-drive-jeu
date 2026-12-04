"""Re-import every delivered GLB, check its window void, then render three views."""
import bpy,json,sys,argparse
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/villas_catalogue_v2'
a=argparse.ArgumentParser();a.add_argument('--start',type=int,default=1);a.add_argument('--end',type=int,default=50);args=a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
for n in range(args.start,args.end+1):
 key=f'villa_{n:02d}';d=OUT/key;p=d/(key+'_3d_v2.glb');bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));s=bpy.context.scene;bpy.context.view_layer.update();meshes=[o for o in s.objects if o.type=='MESH']
 # Blender importer restores Z-up; validate against wall geometry only.
 wall=next(o for o in meshes if o.name=='Murs');tree=BVHTree.FromPolygons([wall.matrix_world@v.co for v in wall.data.vertices],[list(f.vertices) for f in wall.data.polygons]);info=json.loads((d/'model_info.json').read_text());checks={}
 for c in info['ray_checks']:checks[c['name']]=(tree.ray_cast(Vector(c['origin']),Vector(c['direction']),c['length'])[0] is not None)==c['hit']
 assert all(checks.values()),(key,checks)
 checks['geometrie_sur_parcelle']=all(-5<q.x<40 and -6<q.y<24 and -.5<q.z<20 for o in meshes for vert in o.data.vertices for q in [o.matrix_world@vert.co]);assert all(checks.values()),(key,checks)
 v=json.loads((d/'validation.json').read_text());v['reimport_checks']=checks;v['mesh_objects']=len(meshes);(d/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
 pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
 s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='Standard';s.world=bpy.data.worlds.new('White');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(1,1,1,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
 nt=s.world.node_tree;bg=nt.nodes['Background'];wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2;sun.data.angle=.15;sun.rotation_euler=Vector((.4,.7,-1)).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.light_add(type='AREA',location=center+Vector((-20,-20,30)));light=bpy.context.object;light.data.energy=1800;light.data.size=30;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.clip_end=1000;s.camera=cam
 for name,dr,res in [('facade',(.65,-1.8,.40),(1000,650)),('hauteur',(1,-1.3,1.6),(800,650)),('arriere',(1,1.7,.6),(800,550))]:
  cam.location=center+Vector(dr).normalized()*span*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
  rot=cam.rotation_euler.to_matrix().transposed();pr=[rot@(v-center) for v in pts];xmin,xmax=min(v.x for v in pr),max(v.x for v in pr);ymin,ymax=min(v.y for v in pr),max(v.y for v in pr);cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.08
  s.render.filepath=str(d/(name+'.png'));bpy.ops.render.render(write_still=True)
 print('RENDERED',n,flush=True)
