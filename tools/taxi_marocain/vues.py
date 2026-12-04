"""Vues orthographiques du taxi IA (assets/taxi_marocain/source/taxi_ia.glb), en couleur seule (texture sans éclairage),
à l'échelle réelle (4,07 m, Sandero II) : 400 px/m. Elles servent à placer les décalques (emblème, 472, plaques,
badges) et donnent la texture de la roue (vue de gauche, roue avant).
    blender -b --python tools/taxi_marocain/vues.py   -> tools/taxi_marocain/vues/{gauche,droite,avant,arriere,dessus}.png"""
import bpy, json
from pathlib import Path
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; OUT = Path(__file__).resolve().parent / 'vues'; OUT.mkdir(exist_ok=True)
K = 4.07 / 1.9; PPM = 400
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/taxi_marocain/source/taxi_ia.glb'))
o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
o.scale = (K, K, K)
m = o.active_material; nt = m.node_tree
tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diffuse' in n.image.name][0]
out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(tex.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 0, 1, 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
# (x, y blender : x = gauche(-)/droite(+), y = avant(-)/arrière(+) ; z haut)
V = {'gauche': ((-5, 0, .9), (-1, 0, 0), 4.4, 2.0), 'droite': ((5, 0, .9), (1, 0, 0), 4.4, 2.0),
     'avant': ((0, -5, .9), (0, -1, 0), 2.2, 2.0), 'arriere': ((0, 5, .9), (0, 1, 0), 2.2, 2.0), 'dessus': ((0, 0, 6), (0, 0, 1), 2.2, 4.4)}
info = {}
for name, (pos, d, w_, h_) in V.items():
    cam.location = pos; cam.rotation_euler = (-Vector(d)).to_track_quat('-Z', 'Y' if name != 'dessus' else 'Y').to_euler()
    cam.data.ortho_scale = max(w_, h_); sc.render.resolution_x = int(w_ * PPM); sc.render.resolution_y = int(h_ * PPM)
    sc.render.filepath = str(OUT / f'{name}.png'); bpy.ops.render.render(write_still=True)
    info[name] = {'cam': list(pos), 'w': w_, 'h': h_}
json.dump({'ppm': PPM, 'vues': info}, open(OUT / 'vues.json', 'w'), indent=1)
