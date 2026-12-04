"""Fixed-camera actual-model comparison, including transparent glazing."""
import bpy,sys,math,os,json
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
for name in NAMES:
    framing=None
    for mode in os.environ.get('CAR_RENDER_MODES','before,after').split(','):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path=DOWNLOADS/(name+'.glb')if mode=='before'else OUT/(name+'-candidate.glb')
        bpy.ops.import_scene.gltf(filepath=str(path));bpy.context.view_layer.update()
        objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
        points=[o.matrix_world@Vector(v)for o in objects for v in o.bound_box]
        lo=Vector([min(v[i]for v in points)for i in range(3)]);hi=Vector([max(v[i]for v in points)for i in range(3)])
        if framing is None:
            saved=OUT/(name+'-before-bounds.json')
            framing=tuple(Vector(v)for v in json.loads(saved.read_text()))if mode=='after'and saved.exists()else(lo.copy(),hi.copy())
        (OUT/(name+'-'+mode+'-bounds.json')).write_text(json.dumps([list(lo),list(hi)]))
        lo,hi=framing;factor=5/max(hi-lo)
        # The A45 source uses a very small root scale. Normalize the studio only,
        # otherwise the camera's near plane clips the entire 4 cm source model.
        roots={o for o in bpy.context.scene.objects if not o.parent}
        for o in roots:o.matrix_world=Matrix.Scale(factor,4)@o.matrix_world
        bpy.context.view_layer.update();lo=lo*factor;hi=hi*factor
        center=(lo+hi)/2;size=max(hi-lo);long=0 if hi.x-lo.x>hi.y-lo.y else 1
        scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=True
        scene.world=bpy.data.worlds.new('Neutral studio');scene.world.color=(.45,.45,.45)
        scene.view_settings.view_transform='AgX';scene.render.resolution_x=1100;scene.render.resolution_y=750;scene.render.resolution_percentage=100
        bpy.ops.mesh.primitive_plane_add(size=size*200,location=(center.x,center.y,lo.z-.002*size))
        mat=bpy.data.materials.new('Neutral studio floor');mat.diffuse_color=(.18,.18,.18,1);bpy.context.object.data.materials.append(mat)
        for offset,power in [((-.8,-.7,1.4),700),((.7,.5,1.1),1000),((.6,-.6,.7),500)]:
            bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*size)
            light=bpy.context.object;light.data.energy=power*(size/5)**2;light.data.shape='DISK';light.data.size=size*.9;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
        for side in [1,-1]:
            offset=Vector((.75*side,1*side,.42))if long==0 else Vector((1*side,.75*side,.42))
            bpy.ops.object.camera_add(location=center+offset*size*1.25);cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=size*1.22;scene.camera=cam
            scene.render.filepath=str(OUT/(name+'-'+mode+('-front.png'if side==1 else'-rear.png')));bpy.ops.render.render(write_still=True)
