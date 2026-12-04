"""Vues de contrôle d'une voiture (2026-11-10) : 4 angles, Cycles, ciel gris + soleil.

    blender -b --python tools/s600_lite/render.py -- <voiture.glb> <dossier> <préfixe>
"""
import bpy, math, os, sys
from mathutils import Vector

glb, outdir, prefix = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
# levels of detail in the file: only LOD0 (the normal model) unless VL_LOD asks for another level
_lv = int(os.environ.get('VL_LOD', '0'))
for o in list(sc.objects):
    if o.type != 'MESH':
        continue
    m = __import__('re').match(r'LOD(\d)_', o.name)
    if (m and int(m.group(1)) != _lv) or (not m and _lv > 0):
        bpy.data.objects.remove(o)
objs = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
root = bpy.data.objects.new('root', None)
sc.collection.objects.link(root)
for o in sc.objects:
    if o.parent is None and o is not root:
        o.parent = root
c = (lo + hi) / 2
root.location = (-c.x, -c.y, -lo.z)
L = max(hi.x - lo.x, hi.y - lo.y)

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 800, 450
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.68, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
sc.world = w
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
sc.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=40)
ground = bpy.context.object
gm = bpy.data.materials.new('g')
gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.35, 0.35, 1)
ground.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.lens = 50
sc.collection.objects.link(cam)
sc.camera = cam
along_y = (hi.y - lo.y) > (hi.x - lo.x)
VIEWS = [('avant34', 35, 12, 1.25), ('arriere34', 215, 15, 1.25), ('cote', 90, 4, 1.35), ('roue', 60, 3, 0.45)]
if len(sys.argv[sys.argv.index('--') + 1:]) > 3:  # gros plans : portière, pare-chocs arrière, jante de face
    VIEWS = [('porte', 90, 2, 0.32), ('parechoc_ar', 190, 10, 0.4), ('jante', 90, 0, 0.17)]
for name, az, el, dist in VIEWS:
    a = math.radians(az + (0 if along_y else -90))
    target = Vector((0, 0, 0.6))
    if name == 'porte':
        target = Vector((0, 0, 0.45)) + (Vector((0, (hi.y - lo.y) * 0.12, 0)) if along_y else Vector(((hi.x - lo.x) * 0.12, 0, 0)))
    if name == 'parechoc_ar':
        target = Vector((0, 0, 0.5)) - (Vector((0, (hi.y - lo.y) * 0.45, 0)) if along_y else Vector(((hi.x - lo.x) * 0.45, 0, 0)))
    if name in ('roue', 'jante'):
        target = Vector((0, 0, 0.35))
        # front wheel, left side seen from the 3/4 front
        d = (hi.y - lo.y if along_y else hi.x - lo.x) * 0.33
        if name == 'jante':
            target += (Vector((-(hi.x - lo.x) / 2, 0, 0)) if along_y else Vector((0, -(hi.y - lo.y) / 2, 0)))
        target += Vector((0, d, 0)) if along_y else Vector((d, 0, 0))
    r = L * dist * 1.4
    cam.location = target + Vector((r * math.sin(a) * math.cos(math.radians(el)), r * math.cos(a) * math.cos(math.radians(el)), r * math.sin(math.radians(el))))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, f'{prefix}_{name}.png')
    bpy.ops.render.render(write_still=True)
