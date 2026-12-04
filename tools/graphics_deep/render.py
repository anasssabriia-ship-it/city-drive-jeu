"""Actual photos and surround geometry; Blender diagnostic, not Electron."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2];O=R/'render-backups/graphics_deep_20261109';data=json.loads((O/'photo-review.json').read_text())
for sample in data['samples'][:2]:
 for mode in ('before','after'):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  m=bpy.data.materials.new('Original photograph');m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.8
  tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(R/'assets/textures/v3'/sample['file']));tex.extension='REPEAT';m.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
  for item in sample['objects'][:1] if mode=='before' else sample['objects']:
   me=bpy.data.meshes.new('Actual runtime geometry');me.from_pydata([(v[0],-v[2],v[1]) for v in item['vertices']],[],[item['indices'][i:i+3] for i in range(0,len(item['indices']),3)]);me.update()
   uv=me.uv_layers.new(name='UVMap')
   for poly in me.polygons:
    for li in poly.loop_indices:uv.data[li].uv=item['uv'][me.loops[li].vertex_index]
   ob=bpy.data.objects.new('Facade',me);bpy.context.collection.objects.link(ob);ob.data.materials.append(m);ob.visible_shadow=item['shadow']
  s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=True;s.world=bpy.data.worlds.new('Studio');s.world.color=(.5,.5,.5);s.view_settings.view_transform='AgX'
  bpy.ops.object.light_add(type='AREA',location=(-4,-5,10));light=bpy.context.object;light.data.energy=1500;light.data.size=6;target=Vector((sample['width']/2,0,sample['height']/2));light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
  bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';s.camera=cam;cam.location=target+Vector((sample['width']*.7,-sample['width']*.9,sample['height']*.4));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=sample['width']*1.05
  s.render.resolution_x=1600;s.render.resolution_y=750;s.render.resolution_percentage=100;s.render.filepath=str(O/(sample['file'].replace('.jpg','')+'_'+mode+'.png'));bpy.ops.render.render(write_still=True)
