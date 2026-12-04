"""Vraies fenêtres sur un scan Hi3D allégé (2026-12-03, l'utilisateur : « pour les autres immeubles, est-ce que tu peux
juste remplacer les fenêtres ? ») : le scan est gardé tel quel ; devant chaque fenêtre VITRÉE relevée sur les vues
orthographiques (analyser.py, type 'verre', 4 faces), on pose une vraie fenêtre : vitrage PBR (reflets naturels du ciel et
de la ville), dormant et meneaux, appui. La surface de la façade est trouvée par lancers de rayons (5 points par baie) ;
baies sans surface nette (balcons, renfoncements profonds, arêtes) laissées au scan.
    blender -b --python tools/facade_kit/fenetres_scan.py -- <scan allégé.glb> <dossier kit> <sortie.glb>"""
import bpy, sys, json, math, statistics
from mathutils import Vector
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DK, OUT = a
LAY = json.load(open(DK + '/layout.json')); L, P = LAY['L'], LAY['P']
k = K.Kit('fenetres')                                     # (scène vide + maillage des fenêtres)
bpy.ops.import_scene.gltf(filepath=SRC)
scan = [o for o in bpy.context.scene.objects if o.type == 'MESH']
dg = bpy.context.evaluated_depsgraph_get()
k.verre('verre', (0.03, 0.05, 0.06)); k.couleur('cadre', (0.86, 0.86, 0.84), rough=0.4, metal=0.2)
# (point de la vue (u, z) -> monde) ; direction du rayon (vers le modèle) ; repère de façade (o, d) avec normale = -rayon
VUES = {'avant': (lambda u, z: Vector((u - L / 2, -6.0, z)), Vector((0, 1, 0))),
        'arriere': (lambda u, z: Vector((L / 2 - u, P + 6.0, z)), Vector((0, -1, 0))),
        'gauche': (lambda u, z: Vector((-L / 2 - 6.0, P - u, z)), Vector((1, 0, 0))),
        'droite': (lambda u, z: Vector((L / 2 + 6.0, u, z)), Vector((-1, 0, 0)))}
def tirer(org, dirv):
    ok, loc, nrm, idx, ob, mat = bpy.context.scene.ray_cast(dg, org, dirv, distance=60.0)
    return loc if ok else None
pose = rejet = 0
H_TOIT = statistics.median([s_['haut'] for s_ in LAY['vues']['avant']['immeubles']])   # au-dessus : locaux techniques du toit
for vue, (pt, ray) in VUES.items():
    nrm = -ray                                                                # normale extérieure de la façade
    d = Vector((-nrm.y, nrm.x, 0))                                            # le long de la façade (normale à droite de d)
    for op in LAY['vues'][vue]['ouvertures']:
        if op['type'] != 'verre': continue
        u0, u1, z0, z1 = op['u0'], op['u1'], op['z0'], op['z1']
        if u1 - u0 < 0.35 or z1 - z0 < 0.35 or z1 > H_TOIT - 0.2: continue
        pts = []
        for (fu, fz) in ((0.5, 0.5), (0.2, 0.2), (0.8, 0.2), (0.2, 0.8), (0.8, 0.8)):
            h = tirer(pt(u0 + (u1 - u0) * fu, z0 + (z1 - z0) * fz), ray)
            if h is not None: pts.append(h.dot(ray))
        if len(pts) < 4 or max(pts) - min(pts) > 0.35: rejet += 1; continue  # pas de surface nette (balcon, arête)
        prof = statistics.median(pts)                                         # profondeur du fond de la baie dans le scan
        # bord de la baie, au nu du mur : le plus proche des points relevés autour de la baie (5 cm hors du cadre)
        bord = []
        for (fu, fz) in ((-0.08, 0.5), (1.08, 0.5), (0.5, 1.12), (0.5, -0.12)):
            h = tirer(pt(u0 + (u1 - u0) * fu, z0 + (z1 - z0) * fz), ray)
            if h is not None: bord.append(h.dot(ray))
        nu = min(bord) if bord else prof - 0.1
        nu = min(nu, prof - 0.02)
        c0 = pt(u0, 0); o_world = c0 + ray * (nu - c0.dot(ray))                   # origine de la façade, au nu du mur
        o = (o_world.x, o_world.y); dd = (d.x, d.y)
        # u le long de dd depuis o : la baie va de 0 à (u1 - u0) dans le sens de dd ou à rebours
        sens = 1 if (pt(u1, 0) - pt(u0, 0)).dot(d) > 0 else -1
        W = u1 - u0; a0, a1 = (0.0, W) if sens > 0 else (-W, 0.0)
        r = max(0.04, min(0.4, prof - nu + 0.02))                                  # profondeur du tableau jusqu'au vitrage
        k.fenetre(o, dd, a0, z0, a1, z1, 'cadre', prof=r, nv=None, nh=None, ep=0.055, appui=True)
        pose += 1
print('FENETRES posées', pose, 'laissées au scan', rejet)
k.exporter(OUT)
