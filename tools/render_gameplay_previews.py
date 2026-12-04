"""Render actual Three pedestrian geometry, not AI-generated reference images."""
import bpy, json, math
from pathlib import Path
from mathutils import Matrix, Vector

R=Path(__file__).resolve().parents[1];O=R/'render-backups/gameplay_20261029'
data=json.loads((O/'pedestrians-preview.json').read_text())
def texture_image(name,record):
    image=bpy.data.images.new(name,record['width'],record['height'],alpha=True)
    image.alpha_mode='CHANNEL_PACKED';image.colorspace_settings.name='sRGB'
    image.pixels.foreach_set([v/255 for v in record['data']]);image.update()
    # Blender image pixel rows and DataTexture rows both start at V=0.
    return image
def material(name,color,record,images):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF');shader.inputs['Roughness'].default_value=record['roughness']
    shader.inputs['Base Color'].default_value=(*color,1)
    if record['texture']:
        nodes=mat.node_tree.nodes;links=mat.node_tree.links
        tex=nodes.new('ShaderNodeTexImage');tex.image=images[record['texture']]
        multiply=nodes.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1
        multiply.inputs[1].default_value=(*color,1);links.new(tex.outputs['Color'],multiply.inputs[2])
        if record['name']=='head':
            mix=nodes.new('ShaderNodeMixRGB');links.new(tex.outputs['Alpha'],mix.inputs[0]);links.new(tex.outputs['Color'],mix.inputs[1]);links.new(multiply.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],shader.inputs['Base Color'])
        else:links.new(multiply.outputs[0],shader.inputs['Base Color'])
    return mat
def look(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for mode,records in data['modes'].items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.render.resolution_x=1000;scene.render.resolution_y=750;scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Soft studio');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.46,.48,.5,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.7
    scene.view_settings.view_transform='Standard'
    images={name:texture_image(name,r) for name,r in data['textures'].items()}
    conversion=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    for record in records:
        pos=record['positions'];vertices=[pos[i:i+3] for i in range(0,len(pos),3)]
        index=record['index'];faces=[index[i:i+3] for i in range(0,len(index),3)]
        for k,instance in enumerate(record['instances']):
            me=bpy.data.meshes.new(record['name']);me.from_pydata(vertices,[],faces);me.update()
            layer=me.uv_layers.new(name='UVMap')
            for polygon in me.polygons:
                polygon.use_smooth=record['name']!='shoe' and record['name']!='gun'
                for loop in polygon.loop_indices:
                    v=me.loops[loop].vertex_index;layer.data[loop].uv=record['uv'][v*2:v*2+2]
            obj=bpy.data.objects.new(record['name'],me);scene.collection.objects.link(obj)
            array=instance['matrix'];world=Matrix([[array[col*4+row] for col in range(4)] for row in range(4)])
            obj.matrix_world=conversion@world
            obj.data.materials.append(material(record['name'],instance['color'],record,images))
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.025))
    floor=bpy.data.materials.new('Ground');floor.diffuse_color=(.32,.34,.36,1);bpy.context.object.data.materials.append(floor)
    for location,power,size in [((2,-4,6),650,5),((-4,-1,3),220,4)]:
        light=bpy.data.lights.new('Area','AREA');light.energy=power;light.shape='DISK';light.size=size
        obj=bpy.data.objects.new('Area',light);scene.collection.objects.link(obj);obj.location=location;look(obj,(0,0,1))
    camera=bpy.data.cameras.new('Camera');obj=bpy.data.objects.new('Camera',camera);scene.collection.objects.link(obj);scene.camera=obj
    for name,eye,target,lens in [('group',(3,-8,2.7),(0,0,1),52),('face',(-1.6,-1.3,1.72),(-1.6,0,1.68),90)]:
        obj.location=eye;look(obj,target);camera.lens=lens
        scene.render.filepath=str(O/f'{mode}_pedestrians_{name}.png');bpy.ops.render.render(write_still=True)
print('PEDESTRIAN PREVIEWS COMPLETE',flush=True)
