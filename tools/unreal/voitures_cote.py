# Vue de côté (côté conducteur, gauche) d'un modèle de voiture + noms des roues et dimensions, 2026-11-13 :
# sert à remplir la fiche de chaque voiture (tools/unreal/voitures_fiches.json : zone de la portière, siège).
#   blender -b -P tools/unreal/voitures_cote.py -- modele.glb sortie.png
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
roues = {o.name: o for o in objs if o.name.lower().startswith('wheel')}
info = {'roues': {}}
for n, o in roues.items():
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = sum(pts, Vector()) / 8
    info['roues'][n] = [round(v, 3) for v in c] + [round((max(p.z for p in pts) - min(p.z for p in pts)) / 2, 3)]
def _c(o): return sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8   # centre de la boîte (origines parfois toutes à 0)
avant = [_c(o) for n, o in roues.items() if 'F' in n[5:]]
arriere = [_c(o) for n, o in roues.items() if 'R' in n[5:6]]
rot = Matrix()
if len(avant) == 2 and len(arriere) == 2:
    d = sum(avant, Vector()) / 2 - sum(arriere, Vector()) / 2; d.z = 0; d.normalize()
    rot = Matrix.Rotation(-math.atan2(d.y, d.x), 4, 'Z')
    for o in objs:
        if o.parent is None: o.matrix_world = rot @ o.matrix_world
bpy.context.view_layer.update()
pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
info['min'] = [round(v, 3) for v in mn]; info['max'] = [round(v, 3) for v in mx]
info['objets'] = len(objs)
print('INFO', json.dumps(info))
# caméra orthographique côté gauche (+Y regarde vers -Y), grille tous les 10 cm en x
sc = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = (mx.x - mn.x) * 1.1
cam.location = ((mn.x + mx.x) / 2, mx.y + 5, (mn.z + mx.z) / 2); cam.rotation_euler = (math.radians(90), 0, math.radians(180))
sc.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.rotation_euler = (math.radians(60), 0, math.radians(200)); sc.collection.objects.link(sun)
sun.data.energy = 4
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.5
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 1600; sc.render.resolution_y = int(1600 * (mx.z - mn.z + .3) / ((mx.x - mn.x) * 1.1)) + 1
cam.data.ortho_scale = (mx.x - mn.x) * 1.1
sc.render.filepath = os.path.abspath(dst)
bpy.ops.render.render(write_still=True)
# repères : x en m sur l'image
from PIL import Image, ImageDraw
im = Image.open(dst).convert('RGB'); dr = ImageDraw.Draw(im); W, H = im.size
echelle = W / ((mx.x - mn.x) * 1.1); cx = (mn.x + mx.x) / 2; cz = (mn.z + mx.z) / 2
for i in range(int(mn.x * 10) - 1, int(mx.x * 10) + 2):
    x = i / 10; u = W / 2 - (x - cx) * echelle   # vue depuis +Y : +X vers la gauche de l'image
    dr.line([(u, H - 25), (u, H - (12 if i % 5 else 0))], fill=(255, 0, 0) if i % 5 == 0 else (0, 0, 255))
    if i % 5 == 0: dr.text((u + 2, H - 22), '%.1f' % x, fill=(255, 0, 0))
for j in range(int(mn.z * 10), int(mx.z * 10) + 2):
    z = j / 10; v = H / 2 - (z - cz) * echelle
    dr.line([(0, v), (10 if j % 5 else 20, v)], fill=(255, 0, 0))
    if j % 5 == 0: dr.text((22, v - 6), '%.1f' % z, fill=(255, 0, 0))
im.save(dst)
