# (2026-11-30) Véhicule City Sample exporté en FBX (cs_exporter.py) -> glb « comme les voitures du jeu » : une
# carrosserie + 4 roues nommées WheelFL/FR/RL/RR, en mètres, pour voiture_squelette.py. Si la carrosserie a ses roues
# fixes (pas de version No_Wheel), les îlots qui tombent dans la boîte d'une roue sont retirés.
#   blender -b -P tools/voitures_toutes/cs_assembler.py -- export_unreal/voitures_cs/<v> sortie.glb
import bpy, bmesh, sys, os, json
from mathutils import Vector, Matrix

dossier, dst = sys.argv[sys.argv.index('--') + 1:][:2]
info = json.load(open(dossier.rstrip('/\\') + '.json', encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)

def importer(nom):
    avant = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(dossier, nom + '.fbx'))
    objs = [o for o in bpy.context.scene.objects if o not in avant and o.type == 'MESH']
    for o in [o for o in bpy.context.scene.objects if o not in avant and o.type != 'MESH']:
        for c in o.children: c.matrix_parent_inverse = Matrix();
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        o.data = o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    for o in [o for o in bpy.context.scene.objects if o not in avant and o.type != 'MESH']: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.active_object; o.name = nom
    return o

corps = importer('corps'); corps.name = 'Carrosserie'
roues = {k: importer(k) for k in ('WheelFL', 'WheelFR', 'WheelRL', 'WheelRR')}
objs = [corps] + list(roues.values())

def boite(o):
    vs = [v.co for v in o.data.vertices]
    return Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))), Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))

# échelle : longueur de la carrosserie = celle d'Unreal (cm) en mètres
p = info['pieces']['corps']; long_ue = max(p['max'][i] - p['min'][i] for i in range(3)) / 100
a, b = boite(corps); long_b = max(b - a)
e = long_ue / long_b
if abs(e - 1) > 0.02:
    for o in objs: o.data.transform(Matrix.Scale(e, 4))
print('échelle FBX corrigée x%.4f (longueur %.2f m)' % (e, long_ue))

def centre(o): a, b = boite(o); return (a + b) / 2
c = {k: centre(o) for k, o in roues.items()}
# haut : Z (les roues sous le milieu de la caisse)
ca, cb = boite(corps)
print('roues', {k: [round(x, 2) for x in v] for k, v in c.items()}, 'caisse', [round(x, 2) for x in ca], [round(x, 2) for x in cb])
avant = (c['WheelFL'] + c['WheelFR']) / 2 - (c['WheelRL'] + c['WheelRR']) / 2
gauche = c['WheelFL'] - c['WheelFR']
if avant.cross(gauche).z < 0:   # repère miroir (conversion main gauche / main droite) : on retourne Y
    print('repère miroir : Y retourné')
    for o in objs:
        o.data.transform(Matrix.Scale(-1, 4, Vector((0, 1, 0)))); o.data.flip_normals()
    c = {k: centre(o) for k, o in roues.items()}

# avant vers +X (même rotation que voiture_squelette.py, qui n'aura plus rien à tourner : repère commun pour la
# portière ci-dessous), autour de l'origine (celle de la voiture de la circulation)
import math
avant = (c['WheelFL'] + c['WheelFR']) / 2 - (c['WheelRL'] + c['WheelRR']) / 2
R = Matrix.Rotation(-math.atan2(avant.y, avant.x), 4, 'Z')
for o in objs: o.data.transform(R)
c = {k: centre(o) for k, o in roues.items()}

# utilitaires, camions, bus : la coupe générique de la portière (voiture) tomberait au milieu ; contour de la portière
# du conducteur et siège d'après les roues avant -> tools/unreal/voitures_fiches.json (clé cs_<v>), lu par le squelette
v = info['vehicule']; genre = 'bus' if 'Bus' in v else 'camion' if 'Truck' in v else 'utilitaire' if 'Van' in v else 'voiture'
if genre != 'voiture':
    ra = boite(roues['WheelFL']); rayon = (ra[1].z - ra[0].z) / 2
    sol = min(boite(o)[0].z for o in roues.values())
    xf = (c['WheelFL'].x + c['WheelFR'].x) / 2
    ca, cb = boite(corps); W = max(abs(ca.y), abs(cb.y))
    if genre == 'bus': x0, x1, z0, z1, siege = xf + 0.35, cb.x - 0.25, sol + 0.35, sol + 2.3, [cb.x - 1.3, 0.5 * W, sol + 1.25]
    elif genre == 'camion': x0, x1, z0, z1, siege = xf - 1.0, xf + 0.25, sol + 0.75, sol + 2.4, [xf - 0.6, 0.45 * W, sol + 1.45]
    else: x0, x1, z0, z1, siege = xf - 1.0, xf + 0.2, sol + 0.45, sol + 1.95, [xf - 0.7, 0.43 * W, sol + 0.95]
    chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'unreal', 'voitures_fiches.json')
    F = json.load(open(chemin, encoding='utf8'))
    e2 = F.setdefault('cs_' + v, {})
    e2['porte_contour'] = [[round(x0, 3), round(z0, 3)], [round(x1, 3), round(z0, 3)], [round(x1, 3), round(z1, 3)], [round(x0, 3), round(z1, 3)]]
    e2['siege'] = [round(x, 3) for x in siege]
    json.dump(F, open(chemin, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print('portière (%s) : contour x %.2f..%.2f z %.2f..%.2f, siège %s' % (genre, x0, x1, z0, z1, e2['siege']))

# roues fixes dans la carrosserie : îlots contenus dans la boîte d'une roue (+8 %) retirés
if info.get('carrosserie_avec_roues'):
    boites = []
    for k, o in roues.items():
        a, b = boite(o); m = (b - a) * 0.08
        boites.append((a - m, b + m))
    bm = bmesh.new(); bm.from_mesh(corps.data); bm.faces.ensure_lookup_table()
    vu = set(); retirer = []
    for f in bm.faces:
        if f.index in vu: continue
        pile = [f]; ilot = []; vu.add(f.index)
        while pile:
            g = pile.pop(); ilot.append(g)
            for ed in g.edges:
                for h in ed.link_faces:
                    if h.index not in vu: vu.add(h.index); pile.append(h)
        vs = [v.co for g in ilot for v in g.verts]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        if any(all(a[i] <= mn[i] and mx[i] <= b[i] for i in range(3)) for a, b in boites): retirer += ilot
    print('roues fixes retirées de la carrosserie : %d faces' % len(retirer))
    bmesh.ops.delete(bm, geom=list(set(retirer)), context='FACES')
    bm.to_mesh(corps.data); bm.free()

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format='GLB', use_selection=True)
print('cs ->', dst, 'longueur %.2f m' % long_ue)
