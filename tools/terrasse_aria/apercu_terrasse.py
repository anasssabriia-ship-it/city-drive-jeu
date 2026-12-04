# Aperçu Blender de la nouvelle terrasse posée sur le café modifié (repère du relevé, m) : contrôle des positions
# avant Unreal (clients = silhouettes assises simplifiées, seulement pour l'aperçu).
#   blender -b --python tools/terrasse_aria/apercu_terrasse.py -- <cafe.glb> <dossier sortie> [avant.glb]
import bpy, sys, os, math, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
CAFE, OUT = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True)
S = 33.687; Z0 = -0.3144
A = r'C:\dev\game\assets\terrasse_aria'
plan = json.load(open(r'C:\dev\game\tools\terrasse_aria\plan.json', encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=CAFE)
for o in bpy.context.selected_objects:
    if o.parent is None: o.scale = (S, S, S); o.location = (0, 0, -Z0*S)
EXTRA = argv[2] if len(argv) > 2 else None   # (2026-12-02) glb posé tel quel dans le repère du relevé (bâche)
if EXTRA: bpy.ops.import_scene.gltf(filepath=EXTRA)
cache = {}
def poser(f, x, y, rz, s=(1, 1, 1)):
    if f not in cache:
        bpy.ops.import_scene.gltf(filepath=os.path.join(A, f + '.glb'))
        o = [o for o in bpy.context.selected_objects if o.type == 'MESH'][0]; cache[f] = o; o.location = (x, y, 0); o.rotation_euler.z = rz; o.scale = s; return o
    o = cache[f].copy(); bpy.context.collection.objects.link(o); o.location = (x, y, 0); o.rotation_euler.z = rz; o.scale = s; return o
import random; random.seed(1)
SETS = ['deco_the', 'deco_cafe', 'deco_mixte', 'deco_plateau']
for t in plan['tables']:
    x, y = t['modele']; a = math.radians(t['yaw'])
    if t['type'] == 'rect':
        poser('table_rect', x, y, a)
        for s in (-1, 1): poser(random.choice(SETS), x+s*0.3*math.cos(a), y+s*0.3*math.sin(a), a)
    else:
        e = {'ronde': 1, 'grande': 1.3, 'petite': 0.86}[t['type']]; poser('table_ronde', x, y, 0, (e, e, 1)); poser(random.choice(SETS), x, y, random.random()*6)
ch = {}
for c in plan['chaises']:
    x, y = c['reel']; ch[c['id']] = c; poser('chaise_' + c['couleur'], x, y, math.radians(c['yaw']))
for p in plan['parasols']:
    poser('parasol_%s_%s' % ('ouvert' if p['type'] == 'ouvert' else 'ferme', p['toile']), p['modele'][0], p['modele'][1], 0)
mc = bpy.data.materials.new('client'); mc.use_nodes = True; mc.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.22, 0.6, 1)
for cl in plan['clients']:
    c = ch[cl['chaise']]; x, y = c['reel']; a = math.radians(c['yaw'])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.6, location=(x-0.05*math.cos(a), y-0.05*math.sin(a), 0.8)); bpy.context.active_object.data.materials.append(mc)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(x-0.03*math.cos(a), y-0.03*math.sin(a), 1.22)); bpy.context.active_object.data.materials.append(mc)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x+0.2*math.cos(a), y+0.2*math.sin(a), 0.55)); o = bpy.context.active_object; o.scale = (0.4, 0.3, 0.12); o.rotation_euler.z = a; o.data.materials.append(mc)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 1600; sc.render.resolution_y = 1000
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.65, 0.75, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (math.radians(40), 0, math.radians(20))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 24; cam.data.clip_start = 0.05
VUES_EXT = [((-14, -26, 9), (0, -8, 4)), ((16, -24, 11), (2, -9, 4.5)), ((0, -26, 4.2), (0, -10, 4.8)), ((-6, -17, 1.7), (-2, -10, 4.5))] if EXTRA else []
VUES = [((0, -20, 2.2), (0, -10, 0.8)), ((-6, -16, 1.6), (-6, -9, 0.8)), ((6, -16, 1.6), (6, -9, 0.8)), ((-18, -6, 1.8), (-11, -5, 0.8)), ((18, -6, 1.8), (11, -5, 0.8))]
for i, (p, t) in enumerate(VUES + VUES_EXT):
    cam.location = p; cam.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, 'vue_%02d.png' % i); bpy.ops.render.render(write_still=True)
# dessus coupé sous l'auvent (orthographique)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 32; cam.location = (0, -6.5, 2.9); cam.rotation_euler = (0, 0, 0); cam.data.clip_start = 0.01; cam.data.clip_end = 10
sc.render.resolution_x = 1600; sc.render.resolution_y = 1000
sc.render.filepath = os.path.join(OUT, 'dessus.png'); bpy.ops.render.render(write_still=True)
