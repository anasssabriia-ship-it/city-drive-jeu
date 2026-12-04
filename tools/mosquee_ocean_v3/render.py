"""Same camera/light for reference-aligned grey and final render; other real views."""
from pathlib import Path
import sys,json,math
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/image_models_20261030/mosquee_ocean_v3'
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'final'
data=json.loads((OUT/'silhouette.json').read_text());k=data['frame']['metres_per_pixel']
bpy.ops.wm.open_mainfile(filepath=str(OUT/('silhouette.blend' if mode=='silhouette' else 'final.blend')))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24 if mode=='silhouette' else 40
scene.cycles.use_denoising=True;scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_x=1448;scene.render.resolution_y=1086;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Neutral daylight');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.73,.80,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.3

def look(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
sun=bpy.data.lights.new('Sun','SUN');sun.energy=2.0;sun.angle=math.radians(7)
obj=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(obj);obj.location=(-180,-240,380);look(obj,(0,0,35))
camera=bpy.data.cameras.new('Reference camera');obj=bpy.data.objects.new('Reference camera',camera);scene.collection.objects.link(obj);scene.camera=obj
camera.type='ORTHO';camera.ortho_scale=1448*k
height=(781.5-1086/2)*k
obj.location=(0,-950,height);look(obj,(0,0,height))

if mode=='silhouette':
    gray=bpy.data.materials.new('Grey volumes only');gray.use_nodes=True
    gray.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.5,.5,.5,1)
    gray.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    scene.view_layers[0].material_override=gray
    views=[('gris_reference',obj.location.copy(),(0,0,height),camera.ortho_scale)]
elif mode=='final':
    views=[
      ('final_reference',(0,-950,height),(0,0,height),1448*k),
      ('trois_quarts',(420,-610,300),(0,29,69),465),
      ('arriere',(-420,620,230),(0,30,62),465),
      ('detail_portails',(35,-128,42),(6,-5,18),112),
      ('detail_minaret',(65,-115,159),(0,0,145),111),
    ]
elif mode=='context':
    # Render-only ocean. The GLB contains the architecture, never this plane.
    camera.type='PERSP';camera.lens=36*1000/(1448*k);camera.clip_end=60000
    water_z=-23.3
    bpy.ops.mesh.primitive_plane_add(size=100000,location=(0,0,water_z))
    water=bpy.context.object;water.name='Ocean_apercu_seulement'
    mat=bpy.data.materials.new('Ocean_preview');mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links;shader=nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.24;shader.inputs['Metallic'].default_value=.16
    coord=nodes.new('ShaderNodeNewGeometry')
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.18;noise.inputs['Detail'].default_value=4
    links.new(coord.outputs['Position'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18
    ramp.color_ramp.elements[0].color=(.008,.075,.11,1);ramp.color_ramp.elements[1].position=.82
    ramp.color_ramp.elements[1].color=(.025,.24,.29,1);links.new(noise.outputs['Fac'],ramp.inputs[0])
    wave=nodes.new('ShaderNodeTexWave');wave.bands_direction='Y';wave.inputs['Scale'].default_value=.45
    wave.inputs['Distortion'].default_value=6;wave.inputs['Detail Scale'].default_value=.5
    links.new(coord.outputs['Position'],wave.inputs['Vector'])
    foam=nodes.new('ShaderNodeMath');foam.operation='GREATER_THAN';foam.inputs[1].default_value=.97
    links.new(wave.outputs['Color'],foam.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB');mix.inputs[2].default_value=(.58,.77,.78,1)
    links.new(foam.outputs[0],mix.inputs[0]);links.new(ramp.outputs['Color'],mix.inputs[1]);links.new(mix.outputs[0],shader.inputs['Base Color'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.3;bump.inputs['Distance'].default_value=.7
    links.new(wave.outputs['Color'],bump.inputs['Height']);links.new(bump.outputs[0],shader.inputs['Normal'])
    water.data.materials.append(mat)
    views=[('apercu_ocean',(0,-1000,2),(0,0,height),1448*k)]
else:raise ValueError(mode)
for name,eye,target,scale in views:
    obj.location=eye;look(obj,target);camera.ortho_scale=scale
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('RENDER_COMPLETE',name,flush=True)
