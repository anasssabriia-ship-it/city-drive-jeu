"""Pack de voitures de Codex (resultats_codex/lumieres_ue5, 15 GLB < 3 Mo, Draco, feux préparés) -> voitures du trafic
(2026-11-16, l'utilisateur : « ajoute le pack de véhicules fait par Codex »). Pour chaque nouvelle voiture : avant vers +X,
posée au sol, centrée ; les pièces de chaque roue (sous 0,55 m de haut, dans un coin) réunies en WheelFL/FR/RL/RR, centrées
sur leur axe, maillage ramené au rayon 1 (échelle du nœud = rayon), comme les voitures « légères » ; sans Draco.
    blender -b --python tools/trafic_pack/preparer.py  ->  assets/traffic_pack/<nom>.glb (+ rapport.json)"""
import bpy, json, math, os
from mathutils import Vector, Matrix
ICI = os.path.dirname(os.path.abspath(__file__)); RC = r'C:\dev\game\resultats_codex\lumieres_ue5'
OUT = r'C:\dev\game\assets\traffic_pack'; os.makedirs(OUT, exist_ok=True)
NOUVELLES = {'11_bmw_m8': 'bmw_m8', '13_mercedes_a45': 'mercedes_a45', '25_honda_civic': 'honda_civic',
             '26_ford_fusion': 'ford_fusion', '27_mercedes_cls55': 'mercedes_cls55', '28_lada_jigouli': 'lada_jigouli',
             '30_alfa_romeo_sz': 'alfa_romeo_sz', '1970_chevrolet_camaro_pro_touring_3mo': 'camaro_1970'}
man = {m['id']: m for m in json.load(open(os.path.join(RC, 'manifest.json'), encoding='utf8'))}
def glb_de(i):
    d = os.path.join(RC, 'voitures', i)
    for r, _, fs in os.walk(d):
        for f in fs:
            if f.endswith('.glb'): return os.path.join(r, f)
def boite(objs):
    P = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[k] for p in P) for k in range(3)]), Vector([max(p[k] for p in P) for k in range(3)])
rapport = {}
for i, nom in NOUVELLES.items():
    f = glb_de(i)
    if not f: rapport[nom] = 'glb absent'; continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
    for o in ms:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.select_all(action='DESELECT')
    lo, hi = boite(ms); taille = hi - lo
    # avant : d'après les clignotants préparés par Codex (Indicator_Left / Indicator_Right) : gauche -> avant = gauche x haut
    def centre_mat(cle):
        pts = []
        for o in ms:
            for p in o.data.polygons:
                m = o.data.materials[p.material_index] if p.material_index < len(o.data.materials) else None
                if m and cle.lower() in m.name.lower(): pts.append(o.matrix_world @ p.center)
        return sum(pts, Vector()) / len(pts) if pts else None
    g, d_ = centre_mat('Indicator_Left'), centre_mat('Indicator_Right')
    if g is None or d_ is None: rapport[nom] = 'clignotants absents'; continue
    gauche = Vector((g.x - d_.x, g.y - d_.y, 0)).normalized(); avant = gauche.cross(Vector((0, 0, 1)))
    q = round(math.atan2(avant.y, avant.x) / (math.pi / 2)) * (math.pi / 2)   # (modèles alignés sur leurs axes : quart de tour)
    rot = Matrix.Rotation(-q, 4, 'Z')
    P2 = [rot @ (o.matrix_world @ Vector(cc)) for o in ms for cc in o.bound_box]
    L = max(p.x for p in P2) - min(p.x for p in P2); s = 4.6 / L if not (3.0 < L < 6.0) else 1.0
    c = (lo + hi) / 2
    T = Matrix.Scale(s, 4) @ rot @ Matrix.Translation(Vector((-c.x, -c.y, -lo.z)))
    for o in ms: o.data.transform(T); o.matrix_world = Matrix.Identity(4)
    lo2, hi2 = boite(ms); T = Matrix.Translation(Vector((-(lo2.x + hi2.x) / 2, -(lo2.y + hi2.y) / 2, 0)))
    for o in ms: o.data.transform(T); o.matrix_world = Matrix.Identity(4)
    for o in ms: o.data.update()
    lo, hi = boite(ms); W = hi.y - lo.y; Lg = hi.x - lo.x
    coins = {}
    for o in ms:
        a, b = boite([o]); cc = (a + b) / 2; d = b - a
        if b.z > .95 or d.z < .15 or d.x > 1.0 or d.y > .6: continue
        if abs(cc.y) < W / 2 - .45 or abs(cc.x) < Lg * .18: continue
        k = ('F' if cc.x > 0 else 'R') + ('L' if cc.y > 0 else 'R')
        coins.setdefault(k, []).append(o)
    if len(coins) != 4: rapport[nom] = 'roues non trouvées : %s' % {k: len(v) for k, v in coins.items()}; continue
    infos = {}
    for k, objs in coins.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.data = o.data.copy(); o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        w = bpy.context.view_layer.objects.active; w.name = 'Wheel' + k
        a, b = boite([w]); ctr = (a + b) / 2; r = (b.z - a.z) / 2
        w.data.transform(Matrix.Scale(1 / r, 4) @ Matrix.Translation(-ctr)); w.data.update()
        w.location = ctr; w.scale = (r, r, r)
        infos[k] = [round(x, 3) for x in ctr] + [round(r, 3)]
    corps = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('Wheel')]
    bpy.ops.object.select_all(action='DESELECT')
    for o in corps: o.select_set(True)
    bpy.context.view_layer.objects.active = corps[0]; bpy.ops.object.join(); bpy.context.view_layer.objects.active.name = 'Carrosserie'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, nom + '.glb'), export_format='GLB', use_selection=True, export_draco_mesh_compression_enable=False)
    rapport[nom] = {'longueur': round(Lg, 2), 'largeur': round(W, 2), 'echelle': round(s, 3), 'roues': infos}
json.dump(rapport, open(os.path.join(OUT, 'rapport.json'), 'w'), indent=1)
print('RAPPORT', json.dumps(rapport))
