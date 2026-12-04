"""Render presentation images from the four manually reconstructed GLBs.

Run from the repository root:
  blender-5.0.0-linux-x64/blender -b --python tools/render_reference_buildings.py
"""
import os
import bpy
from mathutils import Vector

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR=os.path.join(ROOT,"assets","image_models_20261025","manual")
OUT=os.path.join(MODEL_DIR,"renders")
MODELS=[
 ("poste_police_reference","poste_police.png"),
 ("complexe_calypso_reference","complexe_calypso.png"),
 ("immeuble_eurolex_reference","immeuble_eurolex.png"),
 ("hotel_suisse_reference","hotel_suisse.png"),
]

def clear_scene():
 bpy.ops.wm.read_factory_settings(use_empty=True)

def world_and_lights(center,span):
 sc=bpy.context.scene
 world=bpy.data.worlds.new("soft studio environment");sc.world=world;world.use_nodes=True
 bg=world.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.55,.59,.64,1);bg.inputs["Strength"].default_value=.45
 def area(name,loc,power,size,color):
  bpy.ops.object.light_add(type="AREA",location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape="DISK";o.data.size=size;o.data.color=color
  o.rotation_euler=(Vector(center)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
 area("large soft key",(center[0]-span,center[1]-span,center[2]+span*1.4),span*span*5,span*.85,(1.0,.91,.82))
 area("cool fill",(center[0]+span,center[1]-span*.4,center[2]+span*.55),span*span*3,span*.7,(.78,.86,1.0))
 area("rear rim",(center[0],center[1]+span,center[2]+span),span*span*4,span*.65,(1.0,.97,.9))

def render_one(stem,outname):
 clear_scene()
 path=os.path.join(MODEL_DIR,stem+".glb")
 bpy.ops.import_scene.gltf(filepath=path)
 meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
 corners=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
 lo=Vector(tuple(min(v[i] for v in corners) for i in range(3)))
 hi=Vector(tuple(max(v[i] for v in corners) for i in range(3)))
 center=(lo+hi)/2
 span=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)
 # Neutral ground catches soft shadows while leaving the model easy to read.
 ground_mat=bpy.data.materials.new("matte studio floor");ground_mat.diffuse_color=(.68,.69,.70,1);ground_mat.use_nodes=True
 ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.68,.69,.70,1)
 ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.92
 bpy.ops.mesh.primitive_plane_add(size=span*9,location=(center.x,center.y,lo.z-.04));bpy.context.object.name="studio floor";bpy.context.object.data.materials.append(ground_mat)
 # Front faces -Y; move right to expose the right-hand elevation in the reference.
 cam_loc=(center.x+span*.95,center.y-span*1.62,center.z+span*.28)
 bpy.ops.object.camera_add(location=cam_loc);cam=bpy.context.object;cam.name="three-quarter presentation camera"
 cam.rotation_euler=(center-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
 cam.data.type="ORTHO";cam.data.ortho_scale=span*1.10;bpy.context.scene.camera=cam
 world_and_lights(center,span)
 sc=bpy.context.scene;sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=40;sc.cycles.use_denoising=True
 sc.render.resolution_x=1500;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA"
 sc.render.film_transparent=False
 sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=0;sc.view_settings.gamma=1
 sc.render.filepath=os.path.join(OUT,outname)
 bpy.ops.render.render(write_still=True)
 print("RENDERED",sc.render.filepath)

def main():
 os.makedirs(OUT,exist_ok=True)
 for stem,outname in MODELS:render_one(stem,outname)

if __name__=="__main__":main()
