"""Rendus de contrôle Eevee (2026-11-26, d'après tools/zerktouni/vue.py) d'un ou plusieurs glb.
    blender -b --python tools/bourgogne_retouches/vue.py -- <sortie.png> <az> <el> <zoom> <glb> [<glb> ...] [cote]
  az / el en degrés (az 0 = caméra au sud regardant le nord ; el 90 = vue de dessus) ; zoom < 1 rapproche ;
  « cote » : les glb sont recentrés et alignés côte à côte (planche de variantes), sinon importés tels quels (monde)."""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; cote = a[-1] == 'cote'; a = a[:-1] if cote else a
import os; out, az, el, zoom = os.path.abspath(a[0]), float(a[1]), float(a[2]), float(a[3]); glbs = a[4:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
x = 0.0
for g in glbs:
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in bpy.data.objects if o not in avant]
    if cote:
        ms = [o for o in new if o.type == 'MESH']; pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
        lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
        for o in new:
            if o.parent is None: o.location += Vector((x - lo.x, -(lo.y + hi.y) / 2, -lo.z))
        x += (hi.x - lo.x) + 4
bpy.context.view_layer.update()
obs = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith(('lod1', 'lod2')) and '.lod1' not in o.name]
for o in sc.objects:
    if o.type == 'MESH' and o not in obs: o.hide_render = True
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); c = (lo + hi) / 2; size = hi - lo
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = 1400, 1000; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.75, .85, 1, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6; sc.world = w
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.6; s.data.angle = math.radians(3)
s.rotation_euler = (math.radians(50), 0, math.radians(30))
bpy.ops.mesh.primitive_plane_add(size=max(size) * 8, location=(c.x, c.y, lo.z - 0.03)); g = bpy.context.object
mt = bpy.data.materials.new('sol'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.42, 0.41, 0.39, 1); g.data.materials.append(mt)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
A = math.radians(az); E = math.radians(el); r = max(size.x, size.y, size.z * 1.5) * 1.6 * zoom
if os.environ.get('VUE_CIBLE'):                       # (cible carte « x,y,z » et distance en m : vue rapprochée)
    cx, cy, cz = map(float, os.environ['VUE_CIBLE'].split(',')); c = Vector((cx, -cy, cz)); r = float(os.environ.get('VUE_DIST', 15))
cam.location = c + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * r
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 40
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
print('RENDU', out)
