"""Rendu d'un GLB hotel_suisse avec camera fixe (angle proche de la reference).
usage: blender -b -t 4 --python render_view.py -- in.glb out.png [view] [res]
view: ref (angle reference) | tq (trois-quarts droit)"""
import bpy,sys,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
src,out=a[0],a[1]; view=a[2] if len(a)>2 else 'ref'; res=int(a[3]) if len(a)>3 else 900
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_x=res; sc.render.resolution_y=int(res*0.62)
sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(0.93,0.94,0.96,1); bg.inputs[1].default_value=0.9
try:
    sc.eevee.use_shadows=True; sc.eevee.use_raytracing=True
except Exception: pass
sd=bpy.data.lights.new('sun','SUN'); sd.energy=4.2; sd.angle=0.02
so=bpy.data.objects.new('sun',sd); sc.collection.objects.link(so)
# soleil venant de gauche-avant-haut (comme la reference : ombres a droite des montants)
so.rotation_euler=(math.radians(48),0,math.radians(-38))
cam=bpy.data.cameras.new('c'); cam.lens=40
co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
if view=='ref':
    co.location=Vector((4,-50,7)); tgt=Vector((28,0,11)); cam.lens=26
else:
    co.location=Vector((85,-55,30)); tgt=Vector((26,2,9)); cam.lens=33
d=tgt-co.location; co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
sc.render.film_transparent=True
sc.render.filepath=out
bpy.ops.render.render(write_still=True)
