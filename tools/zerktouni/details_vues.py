"""Deux cadrages de contrôle complémentaires : depuis la rue et au droit des façades."""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

key=sys.argv[sys.argv.index("--")+1]
root=Path(__file__).resolve().parents[2]/"assets/immeubles_planches"
rose=key=="balcons_saumon"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/(key+".glb")))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=8
scene.cycles.use_denoising=True
scene.view_settings.view_transform="AgX"
world=bpy.data.worlds.new("Jour")
world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(.80,.85,.94,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.85
scene.world=world
bpy.ops.object.light_add(type="SUN",rotation=(math.radians(33),math.radians(-25),-.32))
bpy.context.object.data.energy=2.2
bpy.context.object.data.angle=math.radians(9)
bpy.ops.mesh.primitive_plane_add(size=500,location=(0,0,-.02))
bpy.ops.object.camera_add()
cam=bpy.context.object
scene.camera=cam
scene.render.resolution_x,scene.render.resolution_y=1280,850
scene.render.resolution_percentage=100
shots=(("rue",(-30,-62,7),(22,6,10),42),("detail",(2,-20,9),(12,.1,12),48)) if rose else (
       ("rue",(-22,-42,6),(11,4,13),35),("detail",(-8,-19,16),(6,0,17),42))
for name,position,target,lens in shots:
    cam.location=position
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=lens
    scene.render.filepath=str(root/"rendus"/(key+"_"+name+".jpg"))
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=94
    bpy.ops.render.render(write_still=True)
