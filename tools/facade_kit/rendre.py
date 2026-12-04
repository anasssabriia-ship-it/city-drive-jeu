"""Phase 6 : rendus de contrôle sous un vrai ciel (reflets naturels du verre), caméras relatives à la boîte du modèle :
face, trois-quarts droit, trois-quarts gauche, gros plan, arrière.
    blender -b --python tools/facade_kit/rendre.py -- modele.glb prefixe [hauteur_m]   (hauteur : remet un scan brut en mètres)
-> <prefixe>_{face,34d,34g,gros_plan,arriere}.png"""
import bpy, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; SRC, PRE = a[0], a[1]; HM = float(a[2]) if len(a) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if HM:
    for o in obs: bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)]); s = HM / (mx.z - mn.z)
    for o in obs: o.data.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -mn.y, -mn.z)))); o.data.transform(Matrix.Scale(s, 4))
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); c = (lo + hi) / 2; t = hi - lo
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1200, 800
w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sun_elevation = 0.7; sky.sun_rotation = 2.6
nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.1
sc.view_settings.view_transform = 'AgX'
bpy.ops.object.light_add(type='SUN'); sl = bpy.context.object; sl.data.energy = 3.2; sl.rotation_euler = (math.radians(50), 0, math.radians(-35))
bpy.ops.mesh.primitive_plane_add(size=max(t) * 10, location=(c.x, c.y, lo.z - 0.02)); mt = bpy.data.materials.new('sol'); mt.use_nodes = True
mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.3, 0.3, 0.29, 1); bpy.context.object.data.materials.append(mt)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
R = max(t.x, t.z)
VUES = dict(face=(c + Vector((0, -R * 1.6, 0)), c), _34d=(c + Vector((R * 0.9, -R * 1.25, R * 0.25)), c), _34g=(c + Vector((-R * 0.9, -R * 1.25, R * 0.25)), c),
            gros_plan=(Vector((lo.x + t.x * 0.62, lo.y - 9, lo.z + t.z * 0.45)), Vector((lo.x + t.x * 0.5, lo.y, lo.z + t.z * 0.5))),
            arriere=(c + Vector((R * 0.6, R * 1.5, R * 0.2)), c),
            rdc=(Vector((lo.x + t.x * 0.35, lo.y - 11, 2.2)), Vector((lo.x + t.x * 0.55, lo.y, 2.6))))
for nom, (pos, cible) in VUES.items():
    cam.location = pos; cam.rotation_euler = (cible - pos).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 35
    sc.render.filepath = PRE + '_' + nom.strip('_') + '.png'; bpy.ops.render.render(write_still=True)
