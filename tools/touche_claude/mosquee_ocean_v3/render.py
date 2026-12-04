"""Same-camera views of a mosque GLB (front, three-quarter, top over the minaret).
    blender -b -t 4 --python render.py -- <in.glb> <out_prefix>"""
import bpy,math,sys
from mathutils import Vector
glb,pre=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1200;sc.render.resolution_y=900
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.82,.9,1)
w.node_tree.nodes['Background'].inputs[1].default_value=.8
s=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));s.data.energy=3.5;s.rotation_euler=(math.radians(50),0,math.radians(-35));sc.collection.objects.link(s)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.clip_end=5000
def shot(name,loc,tgt,ortho=None,lens=50):
    cam.location=loc;cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO' if ortho else 'PERSP'
    if ortho:cam.data.ortho_scale=ortho
    else:cam.data.lens=lens
    sc.render.filepath=pre+name+'.png';bpy.ops.render.render(write_still=True)
shot('face',(0,-900,80),(0,0,80),ortho=420)
shot('dos',(0,900,80),(0,0,80),ortho=420)
shot('trois_quarts',(330,-520,260),(0,0,60),lens=40)
shot('dessus',(0,-30,600),(0,-30,0),ortho=180)
