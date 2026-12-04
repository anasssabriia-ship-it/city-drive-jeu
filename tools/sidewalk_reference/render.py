"""CPU studio comparison of the before/after textures on identical pavement geometry.

This is a material preview, not an Electron capture. Uses the actual colour/normal/ORM.
"""
import bpy
from mathutils import Vector
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'comparaisons/trottoirs_20261110'
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = 16
s.cycles.use_denoising = True
s.world = bpy.data.worlds.new('Daylight')
s.world.color = (.5, .5, .5)
s.render.resolution_x, s.render.resolution_y = 1100, 750
s.render.resolution_percentage = 100
s.view_settings.view_transform = 'AgX'


def material(name, color, normal, orm, size, repeat=(1,1), strength=.55):
    m=bpy.data.materials.new(name); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; bs=n.get('Principled BSDF')
    uv=n.new('ShaderNodeTexCoord')
    mapping=n.new('ShaderNodeVectorMath'); mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=(1/size[0],1/size[1],1)
    l.new(uv.outputs['UV'],mapping.inputs[0])
    for path, kind in [(color,'color'),(normal,'normal'),(orm,'orm')]:
        im=n.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(str(ROOT/path),check_existing=True)
        if kind!='color': im.image.colorspace_settings.name='Non-Color'
        if kind=='color': l.new(mapping.outputs[0],im.inputs['Vector']);l.new(im.outputs['Color'],bs.inputs['Base Color'])
        else:
            det=n.new('ShaderNodeVectorMath');det.operation='MULTIPLY';det.inputs[1].default_value=(*repeat,1)
            l.new(mapping.outputs[0],det.inputs[0]);l.new(det.outputs[0],im.inputs['Vector'])
            if kind=='normal':
                nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=strength
                l.new(im.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs[0],bs.inputs['Normal'])
            else:
                sep=n.new('ShaderNodeSeparateColor');l.new(im.outputs['Color'],sep.inputs[0]);l.new(sep.outputs['Green'],bs.inputs['Roughness'])
    return m


def strip(name, verts, faces, uv, mat):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces)
    if mat: mesh.materials.append(mat)
    ob=bpy.data.objects.new(name,mesh);s.collection.objects.link(ob)
    layer=mesh.uv_layers.new()
    for poly in mesh.polygons:
        for li in poly.loop_indices: layer.data[li].uv=uv[mesh.loops[li].vertex_index]
    return ob


floor=strip('Trottoir',[(0,0,.2),(3,0,.2),(3,12,.2),(0,12,.2)],[(0,1,2,3)],[(0,0),(3,0),(3,12),(0,12)],None)
curb=strip('Bordure',[(0,0,.05),(0,12,.05),(0,12,.2),(0,0,.2)],[(0,1,2,3)],[(0,0),(12,0),(12,.15),(0,.15)],None)
roadmat=bpy.data.materials.new('Asphalte');roadmat.diffuse_color=(.065,.069,.074,1)
strip('Route',[(-4,-1,.04),(0,-1,.04),(0,13,.04),(-4,13,.04)],[(0,1,2,3)],[(-4,-1),(0,-1),(0,13),(-4,13)],roadmat)
bpy.ops.object.light_add(type='SUN',rotation=(.45,-.55,-.4));bpy.context.object.data.energy=2.3
bpy.ops.object.camera_add(location=(-3.7,-2.6,3.6));cam=bpy.context.object
cam.rotation_euler=(Vector((1,3,.1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=38;s.camera=cam
for mode in ['avant','apres']:
    if mode=='avant':
        pave=material('Avant dalles','assets/textures/sidewalk/paving_grey.jpg','assets/textures/pbr/concrete034_n.jpg','assets/textures/pbr/concrete034_orm.jpg',(3,3.09),(1.5,3),.7)
        edge=material('Avant bordure','assets/textures/sidewalk/curb_grey.jpg','assets/textures/sidewalk/curb_grey_n.jpg','assets/textures/sidewalk/curb_grey_orm.jpg',(3,.15),strength=.4)
    else:
        base='assets/textures/sidewalk/reference/'
        pave=material('Après dalles',base+'paving.jpg',base+'paving_n.jpg',base+'paving_orm.jpg',(1.2,1.2))
        edge=material('Après bordure',base+'curb.jpg',base+'curb_n.jpg',base+'curb_orm.jpg',(1.2,.15),strength=.35)
    floor.data.materials.clear();floor.data.materials.append(pave)
    curb.data.materials.clear();curb.data.materials.append(edge)
    s.render.filepath=str(OUT/(mode+'.png'));bpy.ops.render.render(write_still=True)
