"""V2 GLB validation/rendering with a wide frontal view and centred frames."""
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2');os.environ['BUILDING_V2_NO_STUDIO_GROUND']='1'
p=ROOT/'tools/render_other_buildings_3d_v2.py';source=p.read_text()
changes={"('facade', info['views']['direction'], None, (1600,1050), False)":"('facade', (0,-1,.035), None, (1800,650), False)","cam.data.ortho_scale = max(width,height*aspect)*1.12":"""cam.data.ortho_scale = max(width,height*aspect)*1.08
                offset = Vector(((min(p.x for p in projected)+max(p.x for p in projected))/2, (min(p.y for p in projected)+max(p.y for p in projected))/2, 0))
                cam.location += rotation.transposed() @ offset"""}
for old,new in changes.items():
 if old not in source:raise RuntimeError('V2 renderer changed; update residence adapter')
 source=source.replace(old,new)
source=source.replace("        scene.view_layers[0].material_override = clay if override else None", "        if name == 'facade':cam.data.ortho_scale *= .58\n        scene.view_layers[0].material_override = clay if override else None")
exec(compile(source,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
