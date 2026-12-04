"""L'A45 pour le jeu (2026-11-09) : le modèle allégé (assets/cars/mercedes_a45.glb, logos retirés par sans_logos.py) est
à l'échelle 1/100 et ses roues ont des noms disparates (Ani_Wheel_FL, SK_Tyre, Ani_Disc_Scale_BL...) : src/carGltf.js
cherchait alors des îlots ronds et retournait la voiture. Ici : transformations appliquées, longueur réelle 4,445 m,
posée au sol, centrée ; par coin, pneu + jante + disque réunis en WheelFL/FR/RL/RR, étriers en CaliperFL... (tournent
avec la direction sans rouler). Avant = -y dans Blender (+z dans le jeu), gauche = +x.
    blender -b --python tools/mercedes_jeu/a45_jeu.py   -> assets/cars/mercedes_a45.glb (réécrit)"""
import bpy, re
from pathlib import Path
from mathutils import Vector, Matrix
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'assets/cars/mercedes_a45.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
    M = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(M); o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
mn = Vector((1e9,) * 3); mx = -mn
for o in meshes:
    for v in o.data.vertices: mn = Vector(map(min, mn, v.co)); mx = Vector(map(max, mx, v.co))
S = 4.445 / (mx.y - mn.y); T = Matrix.Scale(S, 4) @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
for o in meshes: o.data.transform(T)
print('échelle', round(S, 2), 'taille', [round((mx[i] - mn[i]) * S, 3) for i in range(3)])
# les marques en relief (étoile de calandre, plaquette AMG avant, étoile du hayon, lettrages AMG et A45 S) : des îlots
# détachés du maillage chromé A45MI_Exhaust1, posés devant la calandre et le hayon ; retirés s'ils tiennent dans leur boîte
import bmesh
BOITES = [(-.13, .13, .42, .70, 'av'), (.22, .40, .46, .58, 'av'), (-.10, .10, .89, 1.05, 'ar'), (.20, .50, .60, .72, 'ar'), (-.50, -.18, .60, .72, 'ar')]
retires = 0
for o in meshes:
    if not any(s_.material and s_.material.name == 'A45MI_Exhaust1' for s_ in o.material_slots): continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen = set(); kill = []
    for f in bm.faces:
        if f.index in seen: continue
        isl, stack = [], [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        vs = [v.co for g in isl for v in g.verts]
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))); hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        for x0, x1, z0, z1, s_ in BOITES:
            if x0 < lo.x and hi.x < x1 and z0 < lo.z and hi.z < z1 and ((s_ == 'av' and hi.y < -1.9) or (s_ == 'ar' and lo.y > 1.95)):
                kill += isl; break
    if kill:
        bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES'); bm.to_mesh(o.data); retires += len(set(kill))
    bm.free()
print('marques retirées :', retires, 'faces')
def centre(o):
    vs = [v.co for v in o.data.vertices]; return sum(vs, Vector()) / max(1, len(vs))
corners = {}
for o in meshes:
    mats = ' '.join(s.material.name for s in o.material_slots if s.material)
    if not re.search(r'Tyre|Rim|Brake', mats): continue
    c = centre(o)
    if abs(c.x) < .5 or abs(c.y) < .8: continue                       # (le reste des freins, au milieu)
    k = ('F' if c.y < 0 else 'R') + ('L' if c.x > 0 else 'R')
    kind = 'Caliper' if 'Caliper' in o.name or (o.name.startswith('A45:SK_Brake') ) else 'Wheel'
    corners.setdefault((kind, k), []).append(o)
for (kind, k), objs in sorted(corners.items()):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = kind + k; objs[0].data.name = kind + k
    print(kind + k, len(objs), 'pièces', [round(x, 2) for x in centre(objs[0])])
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=str(SRC), export_format='GLB', use_selection=True, export_image_format='AUTO')
print('écrit', SRC, SRC.stat().st_size // 1024, 'ko')
