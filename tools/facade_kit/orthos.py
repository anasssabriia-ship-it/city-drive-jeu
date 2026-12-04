"""Phase 1 de l'algorithme (gemini_results/hi3d_immeuble_facade/ALGORITHME.md) : vues orthographiques « albedo pur » d'un
scan Hi3D (shaders remplacés par Emission(couleur de base) : ni ombre ni reflet), à échelle connue, fond transparent.
Le scan est d'abord mis en mètres (hauteur donnée), base au sol, centré en x, façade avant (côté -y de Blender) en y = 0.
    blender -b --python tools/facade_kit/orthos.py -- source.glb dossier_sortie hauteur_m [px_par_m=40]
-> dossier/{avant,arriere,gauche,droite,dessus}.png + orthos.json (bornes en m, px/m, sens des axes de chaque vue)"""
import bpy, sys, json, os, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, HM = a[0], a[1], float(a[2]); PXM = float(a[3]) if len(a) > 3 else 40.0
ZRDC = float(a[4]) if len(a) > 4 else None      # (option : bandes du rez-de-chaussée seules, z 0..ZRDC, -> rdc_<vue>.png)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in obs: bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
s = HM / (mx.z - mn.z)
for o in obs:
    o.data.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -mn.y, -mn.z)))); o.data.transform(Matrix.Scale(s, 4))
L, P, H = (mx.x - mn.x) * s, (mx.y - mn.y) * s, HM
# shaders -> émission de la couleur de base (texture)
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not b or not out: continue
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    em = nt.nodes.new('ShaderNodeEmission')
    if src: nt.links.new(src, em.inputs['Color'])
    else: em.inputs['Color'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 2000
VUES = {  # nom : (direction de la caméra vers le modèle, largeur m, hauteur m, centre, haut de l'image)
    'avant': (Vector((0, 1, 0)), L, H, Vector((0, P / 2, H / 2)), 'z'), 'arriere': (Vector((0, -1, 0)), L, H, Vector((0, P / 2, H / 2)), 'z'),
    'gauche': (Vector((1, 0, 0)), P, H, Vector((0, P / 2, H / 2)), 'z'), 'droite': (Vector((-1, 0, 0)), P, H, Vector((0, P / 2, H / 2)), 'z'),
    'dessus': (Vector((0, 0, -1)), L, P, Vector((0, P / 2, H / 2)), 'y')}
if ZRDC:
    VUES = {('rdc_' + k): (d, lw, ZRDC, Vector((c_.x, c_.y, ZRDC / 2)), hz) for k, (d, lw, lh, c_, hz) in VUES.items() if k != 'dessus'}
info = dict(L=L, P=P, H=H, px_m=PXM, vues={})
for nom, (d, lw, lh, c, haut) in VUES.items():
    sc.render.resolution_x, sc.render.resolution_y = int(lw * PXM), int(lh * PXM)
    cam.data.ortho_scale = max(lw, lh); cam.location = c - d * 500
    up = Vector((0, 0, 1)) if haut == 'z' else Vector((0, 1, 0))
    zc = -d.normalized(); xc = up.cross(zc).normalized(); yc = zc.cross(xc)          # repère caméra : regarde selon d, haut = up
    cam.rotation_euler = Matrix((xc, yc, zc)).transposed().to_euler()
    sc.render.filepath = os.path.join(OUT, nom + '.png'); bpy.ops.render.render(write_still=True)
    info['vues'][nom] = dict(l=lw, h=lh, px=(sc.render.resolution_x, sc.render.resolution_y))
json.dump(info, open(os.path.join(OUT, 'orthos_rdc.json' if ZRDC else 'orthos.json'), 'w'), indent=1); print('ORTHOS', round(L, 2), round(P, 2), H)
