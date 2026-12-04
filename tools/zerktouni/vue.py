"""Zerktouni (2026-11-26) : rendus de contrôle d'un immeuble (face, trois-quarts avant droit, trois-quarts arrière, vue
plongeante) -> assets/zerktouni/rendus/<cle>_<vue>.png, puis planche de comparaison (référence à gauche, rendus à droite)
-> assets/zerktouni/rendus/<cle>_comparaison.jpg.
    blender -b --python tools/zerktouni/vue.py -- <cle> [vue,vue,...]"""
import bpy, sys, math, os
from mathutils import Vector
R = 'C:/dev/game/'
a = sys.argv[sys.argv.index('--') + 1:]; cle = a[0]
VUES = dict(face=(0, 4, 1.0, 'ORTHO'), trois_quarts=(38, 14, 1.05, 'PERSP'), trois_quarts_g=(-38, 14, 1.05, 'PERSP'), arriere=(200, 12, 1.05, 'PERSP'), arriere_g=(160, 12, 1.05, 'PERSP'), dessus=(32, 42, 1.1, 'PERSP'))
choix = a[1].split(',') if len(a) > 1 else list(VUES)
import glob as _g; DOS = lambda c: 'assets/%s/' % _g.glob('C:/dev/game/assets/*/planches/%s.png' % c)[0].replace(chr(92), '/').split('/')[-3]   # (dossier de la planche : zerktouni, bourgonne...)
OUT = R + DOS(cle) + 'rendus/'; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=R + DOS(cle) + '%s.glb' % cle)
sc = bpy.context.scene; obs = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); c = (lo + hi) / 2; size = hi - lo
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = 1100, 1000; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55; sc.world = w
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.4; s.data.angle = math.radians(4)
s.rotation_euler = (math.radians(52), 0, math.radians(28))
try: sc.eevee.use_shadows = True
except Exception: pass
bpy.ops.mesh.primitive_plane_add(size=max(size) * 8, location=(c.x, c.y, lo.z - 0.02)); g = bpy.context.object
mt = bpy.data.materials.new('sol'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.95, 0.95, 0.95, 1); g.data.materials.append(mt)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
for v in choix:
    az, el, k, typ = VUES[v]; A = math.radians(az); E = math.radians(el)
    cam.data.type = typ; r = max(size.x, size.y, size.z) * 2.2 * k
    cam.location = c + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * r
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if typ == 'ORTHO': cam.data.ortho_scale = max(size.x, size.z) * 1.08
    else: cam.data.lens = 50 * 1.0
    sc.render.filepath = OUT + '%s_%s.png' % (cle, v); bpy.ops.render.render(write_still=True)
print('RENDUS', cle, choix)
