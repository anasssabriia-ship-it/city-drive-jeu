"""Use the V2 import/validation/render pipeline with a wide, centred frame."""
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[2]
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2')
os.environ['BUILDING_V2_NO_STUDIO_GROUND']='1'
p=ROOT/'tools/render_other_buildings_3d_v2.py';source=p.read_text()
changes={"None, (1600,1050), False)":"None, (1942,900), False)","cam.data.ortho_scale = max(width,height*aspect)*1.12":"""cam.data.ortho_scale = max(width,height*aspect)*1.12
                offset = Vector(((min(p.x for p in projected)+max(p.x for p in projected))/2, (min(p.y for p in projected)+max(p.y for p in projected))/2, 0))
                cam.location += rotation.transposed() @ offset"""}
for old,new in changes.items():
 if old not in source:raise RuntimeError('V2 renderer changed: update Gusto framing adapter')
 source=source.replace(old,new)
old="        scene.render.filepath = str(folder / (name+'.png'))"
new="""        if name == 'facade':
            from bpy_extras.object_utils import world_to_camera_view
            cam.data.type='PERSP';cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.lens=36
            cam.location=(-10,-40,6.7)
            cam.rotation_euler=(Vector((20,1,4.7))-cam.location).to_track_quat('-Z','Y').to_euler()
            cam.data.shift_x=0;cam.data.shift_y=0
            for _ in range(3):
                bpy.context.view_layer.update()
                coords=[world_to_camera_view(scene,cam,p) for p in points]
                xmin,xmax=min(p.x for p in coords),max(p.x for p in coords)
                ymin,ymax=min(p.y for p in coords),max(p.y for p in coords)
                cam.data.lens *= .91/max(xmax-xmin,ymax-ymin)
                bpy.context.view_layer.update()
                coords=[world_to_camera_view(scene,cam,p) for p in points]
                cam.data.shift_x += (min(p.x for p in coords)+max(p.x for p in coords))/2-.5
                cam.data.shift_y += ((min(p.y for p in coords)+max(p.y for p in coords))/2-.5)/(scene.render.resolution_x/scene.render.resolution_y)
            cam.data.lens *= 1.9
        scene.render.filepath = str(folder / (name+'.png'))"""
if old not in source:raise RuntimeError('V2 render output hook changed')
source=source.replace(old,new)
exec(compile(source,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
