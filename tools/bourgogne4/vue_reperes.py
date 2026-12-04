"""Bourgogne 4 (2026-11-27, copie de tools/bourgogne3/vue_reperes.py) : rendu Eevee de contrôle des repères posés (assets/bourgogne4/reperes.json) à leurs matrices
(convention du manifeste : lignes [x, haut, z, origine] en coordonnées du jeu, y haut), sur un sol gris, avec le contour
de l'îlot (emprises_posees.json) en trait bleu au sol.
    blender -b --python tools/bourgogne4/vue_reperes.py -- <sortie.png> <cx> <cy> <az> <el> <dist> [filtre1,filtre2...]
  cx, cy : point visé (carte) ; az 0 = caméra au sud regardant le nord ; el en degrés ; filtres : morceaux d'url à garder."""
import bpy, sys, json, math, os
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]
out = os.path.abspath(a[0]); cx, cy, az, el, dist = map(float, a[1:6]); filt = a[6].split(',') if len(a) > 6 else None
R = 'C:/dev/game/'
REP = json.load(open(R + 'assets/bourgogne4/reperes.json'))['reperes']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))                  # jeu (x, y haut, z) -> Blender (x, -z, y)
cache = {}
for r in REP:
    if filt and not any(f in r['url'] for f in filt): continue
    if not os.path.exists(R + r['url']): continue
    M = r['matrice']; Rm = Matrix(((M[0], M[4], M[8]), (M[1], M[5], M[9]), (M[2], M[6], M[10])))   # colonnes = lignes de M
    t = Vector((M[12], M[13], M[14]))
    B = (C @ Rm @ C.inverted()).to_4x4(); B.translation = C @ t
    if r['url'] not in cache:
        avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=R + r['url']); new = [o for o in bpy.data.objects if o not in avant]
        for o in new:
            if o.type == 'MESH': mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
        for o in [o for o in new if o.type != 'MESH']: bpy.data.objects.remove(o)
        cache[r['url']] = [o for o in new if o.type == 'MESH']; first = True
    else: first = False
    for o in cache[r['url']]:
        ob = o if first and not o.get('pose') else o.copy()
        if ob is not o: sc.collection.objects.link(ob)
        ob['pose'] = 1; ob.matrix_world = B
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = 1600, 1100; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.75, .85, 1, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6; sc.world = w
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.6; s.rotation_euler = (math.radians(50), 0, math.radians(30))
bpy.ops.mesh.primitive_plane_add(size=1200, location=(cx, -cy, 0.0)); g = bpy.context.object
mt = bpy.data.materials.new('sol'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.42, 0.41, 0.39, 1); g.data.materials.append(mt)
E = json.load(open(R + 'comparaisons/bourgogne4_20261127/emprises_posees.json'))
for nom, pts in [('ilot', il) for il in E.get('ilots', [])]:
    if not pts: continue
    cu = bpy.data.curves.new(nom, 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], -p[1], 0.3, 1)
    cu.bevel_depth = 0.25; ob = bpy.data.objects.new(nom, cu); sc.collection.objects.link(ob)
    m2 = bpy.data.materials.new(nom); m2.use_nodes = True; m2.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.1, 0.3, 1, 1) if nom == 'ilot' else (0, 0, 0, 1); cu.materials.append(m2)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
A = math.radians(az); El = math.radians(el); c = Vector((cx, -cy, 8))
cam.location = c + Vector((math.sin(A) * math.cos(El), -math.cos(A) * math.cos(El), math.sin(El))) * dist
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 35
sc.render.filepath = out; bpy.ops.render.render(write_still=True); print('RENDU', out)
