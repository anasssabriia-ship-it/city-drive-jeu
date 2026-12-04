"""Offline preview of the actual city triangles, actual world UVs and mosque.
Not a screenshot of the running game: Blender provides the preview lighting.
"""
import json, math
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'comparaisons/esplanade_hassan2_20261030'
BACK=ROOT/'render-backups/esplanade_hassan2_20261030'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12
scene.cycles.use_denoising=True;scene.render.resolution_x=1500;scene.render.resolution_y=1200
scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.72,.8,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.55
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'

def flat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*color,1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.88
    return m
def photo(path):
    m=flat(str(path),(.7,.65,.5));n=m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image=bpy.data.images.load(str(ROOT/path));n.extension='REPEAT'
    m.node_tree.links.new(n.outputs['Color'],m.node_tree.nodes['Principled BSDF'].inputs['Base Color']);return m
paving=photo('assets/textures/esplanade_hassan2/dalles.jpg')
grey=photo('assets/textures/sidewalk/paving_grey.jpg')
colours={'water':(.035,.24,.31),'green':(.15,.26,.075),'road':(.12,.13,.14),
         'building':(.57,.53,.45),'ground':(.43,.43,.41)}
mats={k:flat(k,c) for k,c in colours.items()}
bpy.ops.mesh.primitive_plane_add(size=6000,location=(0,0,-3))
bpy.context.object.name='Ocean_preview_only';bpy.context.object.data.materials.append(mats['water'])
changed=[]
data=json.loads((BACK/'mapped_geometry.json').read_text())
for item in data:
    name=item['name'];a=item['positions'];vs=[(a[i],-a[i+2],a[i+1]) for i in range(0,len(a),3)]
    if 'Natural' in name:continue # same hidden layer as CASABLANCA_LOOK; ocean below
    for group in item['groups']:
        ii=group['indices'];faces=[ii[i:i+3] for i in range(0,len(ii),3)]
        g=bpy.data.meshes.new(name);g.from_pydata(vs,[],faces);g.update()
        obj=bpy.data.objects.new(name,g);scene.collection.objects.link(obj)
        if 'Natural' in name:material=mats['water']
        elif 'vegetation' in name:material=mats['green']
        elif 'buildings' in name:material=mats['building']
        elif 'roads_' in name and 'roads_pedestrian' not in name:material=mats['road']
        else:material=grey
        textured=group['texture']=='assets/textures/esplanade_hassan2/paving.jpg'
        if textured:changed.append((g,material));material=paving
        g.materials.append(material)
        uv=g.uv_layers.new()
        for poly in g.polygons:
            for li in poly.loop_indices:
                j=g.loops[li].vertex_index
                if textured:u,v=vs[j][0]/16,-vs[j][1]/16
                else:u,v=vs[j][0]/3,-vs[j][1]/3.09
                uv.data[li].uv=(u,v)

before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/mosquee_hassan2.glb'))
added=set(bpy.data.objects)-before
transform=Matrix.Translation((35.9,430.5,0))@Matrix.Rotation(math.pi,4,'Z')
for obj in added:
    if obj.parent not in added:obj.matrix_world=transform@obj.matrix_world
bpy.context.view_layer.update()
for obj in added:
    if obj.type!='MESH' or not obj.name.startswith('Terrasse_dalle'):continue
    g=obj.data;old=g.materials[0];g.materials.append(paving);uv=g.uv_layers.new()
    selected=[]
    for poly in g.polygons:
        n=obj.matrix_world.to_3x3()@poly.normal
        if abs(n.z)<.7:continue
        poly.material_index=len(g.materials)-1;selected.append(poly.index)
        for li in poly.loop_indices:
            v=obj.matrix_world@g.vertices[g.loops[li].vertex_index].co
            uv.data[li].uv=(v.x/16,-v.y/16)
    changed.append((g,old,selected))

bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/esplanade_hassan2_frises.glb'))
light=bpy.data.lights.new('sun','SUN');light.energy=2.5;light.angle=.12
o=bpy.data.objects.new('sun',light);scene.collection.objects.link(o);o.rotation_euler=(.6,-.4,-.6)
cam=bpy.data.cameras.new('camera');o=bpy.data.objects.new('camera',cam);scene.collection.objects.link(o)
scene.camera=o;cam.type='ORTHO';cam.ortho_scale=790;cam.clip_end=4000
o.location=(650,-280,1050);target=Vector((95,300,40))
o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(OUT/'claude_aerien.png');bpy.ops.render.render(write_still=True)
cam.type='ORTHO';cam.ortho_scale=420;o.location=(80,250,900);o.rotation_euler=(0,0,0)
scene.render.filepath=str(OUT/'claude_dessus.png');bpy.ops.render.render(write_still=True)
cam.type='PERSP';cam.lens=24;cam.clip_start=.1
o.location=(156,170,1.7);target=Vector((88,332,0.0))
o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(OUT/'claude_pieton.png');bpy.ops.render.render(write_still=True)
print('PREVIEW_COMPLETE',flush=True)
