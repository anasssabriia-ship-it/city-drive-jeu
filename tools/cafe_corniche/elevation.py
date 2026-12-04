"""Élévation orthographique de la rangée café + « Restaurant le » vue de la rue, et vue de haut (contrôle des vides
entre bâtiments, 2026-11-09). Repère de la rangée : s le long de D (du commissariat vers le café), t en travers.
    blender -b --python tools/cafe_corniche/elevation.py -- <sortie_dir> [restaurant_le.glb] [cafe.glb]"""
import bpy, json, sys, os, math
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[0]; os.makedirs(out, exist_ok=True)
rl = argv[1] if len(argv) > 1 else '/home/videtics/mygame/models8/restaurant_le.glb'
cf = argv[2] if len(argv) > 2 else 'assets/cafe_corniche/cafe.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
e = json.load(open('assets/godot/edits.json'))
def mat4(m): return Matrix([[m[0], m[4], m[8], m[12]], [m[1], m[5], m[9], m[13]], [m[2], m[6], m[10], m[14]], [0, 0, 0, 1]])
Y = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # glTF y-up monde -> Blender z-up
for path, m in ((rl, [a for a in e['added'] if a.get('name') == 'restaurant_le2'][0]['matrix']),
                (cf, json.load(open('assets/cafe_corniche/place.json'))['matrix'])):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    W = Y @ mat4(m) @ Y.inverted()
    for o in set(bpy.context.scene.objects) - before:
        if o.parent is None: o.matrix_world = W @ o.matrix_world
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[0].default_value = (.8, .85, .95, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.collection.objects.link(sun); sun.data.energy = 4
sun.rotation_euler = (math.radians(50), 0, math.radians(200))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
cam.data.type = 'ORTHO'
D = Vector((-0.774, 0.632, 0)).normalized()          # (jeu (x, z) -> Blender (x, -z))
C = Vector((-3420, -840, 4))
N = Vector((-D.y, D.x, 0))
if N.dot(Vector((0, 1, 0))) > 0: N = -N               # (vers la rue, au sud)
for name, eye, up, scale, res in (('elevation_rue', C + N * 80, Vector((0, 0, 1)), 90, (2400, 700)),
                                  ('dessus', C + Vector((0, 0, 120)), D, 90, (2400, 1000))):
    cam.location = eye; cam.data.ortho_scale = scale
    cam.rotation_euler = (C - eye).to_track_quat('-Z', 'Y').to_euler() if name == 'elevation_rue' else Vector((0, 0, -1)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'dessus':
        cam.rotation_euler = Matrix.Rotation(math.atan2(D.y, D.x), 4, 'Z').to_euler()
    cam.data.clip_end = 500
    s.render.resolution_x, s.render.resolution_y = res; s.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
print('ok')
