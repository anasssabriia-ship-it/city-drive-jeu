"""Rendus de contrôle du personnage (2026-11-23) : corps de face / profil / dos et gros plan du visage, comme la planche de
référence de l'utilisateur. blender -b --python tools/personnage_maroc/rendu.py -- modele.glb dossier_sortie [prefixe]"""
import bpy, sys, math
from mathutils import Vector
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, out = a[0], Path(a[1]); pre = a[2] if len(a) > 2 else 'vue'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for _a in [x for x in bpy.data.objects if x.type == 'ARMATURE']: _a.data.pose_position = 'REST'   # (pose de repos : T)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 900, 1200; sc.render.film_transparent = False
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.55, 0.58, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
for ang, en in ((40, 3.0), (-50, 1.5)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = en; l.rotation_euler = (math.radians(50), 0, math.radians(ang)); sc.collection.objects.link(l)
ms = [o for o in sc.objects if o.type == 'MESH' and len(o.data.vertices) > 1000]
bb = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
zmax = max(v.z for v in bb); zmin = min(v.z for v in bb); H = zmax - zmin
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
def vue(nom, az, cible, dist, lens):
    cam.data.lens = lens
    d = Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0))
    cam.location = cible + d * dist
    cam.rotation_euler = (cible - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(out / ('%s_%s.png' % (pre, nom))); bpy.ops.render.render(write_still=True)
corps = Vector((0, 0, zmin + H * 0.5)); tete = Vector((0, 0, zmax - H * 0.065))
vue('face', 0, corps, 6.0, 50); vue('profil', 90, corps, 6.0, 50); vue('dos', 180, corps, 6.0, 50)
vue('buste', 0, Vector((0, 0, zmin + H * 0.74)), 2.6, 50); vue('buste34', 40, Vector((0, 0, zmin + H * 0.74)), 2.6, 50)
vue('visage', 0, tete, 0.9, 50); vue('visage34', 35, tete, 0.9, 50)
print('RENDU', H)
