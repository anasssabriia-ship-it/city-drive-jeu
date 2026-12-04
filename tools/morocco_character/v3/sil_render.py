# silhouettes du modèle (texture.glb) vues de face / dos / profils, caméra ortho calée sur sa boîte (pour recaler les vues)
import bpy, sys, json
from mathutils import Vector
from pathlib import Path
D = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(D / 'texture.glb'))
o = next(x for x in bpy.context.scene.objects if x.type == 'MESH')
import numpy as np
P = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); lo, hi = P.min(0), P.max(0)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'
sc.display.shading.single_color = (1, 1, 1); sc.render.film_transparent = False
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0, 0, 0)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
c = Vector(((lo + hi) / 2).tolist()); Hh = hi[2] - lo[2]
info = {}
for name, d, width in (('face', (0, -1, 0), hi[0] - lo[0]), ('dos', (0, 1, 0), hi[0] - lo[0]), ('profil_g', (-1, 0, 0), hi[1] - lo[1]), ('profil_d', (1, 0, 0), hi[1] - lo[1])):
    sc.render.resolution_y = 1000; sc.render.resolution_x = int(1000 * width / Hh) + 1
    cam.data.ortho_scale = Hh; cam.data.sensor_fit = 'VERTICAL'
    cam.location = c + Vector(d) * 5; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(D / f'sil_{name}.png'); bpy.ops.render.render(write_still=True)
    info[name] = [float(width), float(Hh)]
json.dump({'lo': lo.tolist(), 'hi': hi.tolist(), 'vues': info}, open(D / 'sil_info.json', 'w'))
