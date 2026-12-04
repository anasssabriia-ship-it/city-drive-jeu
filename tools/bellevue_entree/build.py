"""L'entrée de l'Hôtel Bellevue tournée à 45° vers la promenade, avec sa clôture (2026-11-09, l'utilisateur) : dans le
modèle du Bellevue (~/mygame/props/plants/hotel_bellevue_3d_v2.glb ; original : ~/mygame/originals/
hotel_bellevue_3d_v2_avant_entree45_20261109.glb), l'angle nord-est de la clôture (côté Nassa / côté rue) coupé à 45°,
le portail d'entrée (piliers, panneaux, lampes) posé sur ce pan coupé, son ancienne ouverture au milieu de la clôture nord
fermée par un morceau de la même clôture. Repère du terrain (u vers le nord le long de la rue, w vers l'intérieur) :
celui de tools/touche_claude/bellevue_extension (matrice du Bellevue : u = 27,02 - 1,3 y, w = 0,5 + 1,3 x, Blender).
    blender -b --python tools/bellevue_entree/build.py"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from pathlib import Path
SRC = Path.home() / 'mygame/originals/hotel_bellevue_3d_v2_avant_entree45_20261109.glb'
OUT = Path.home() / 'mygame/props/plants/hotel_bellevue_3d_v2.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
U0, SU, W0, SW = 27.02, 1.3, 0.5, 1.3
to_uw = lambda p: (U0 - SU * p.y, W0 + SW * p.x)
to_xy = lambda u, w: ((w - W0) / SW, (U0 - u) / SU)
meshes = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
for n, o in meshes.items():
    ws = [o.matrix_world @ v.co for v in o.data.vertices]
    if ws:
        us = [to_uw(p)[0] for p in ws]; wv = [to_uw(p)[1] for p in ws]
        print('%-22s u %.1f..%.1f w %.1f..%.1f' % (n, min(us), max(us), min(wv), max(wv)))
GATE = ('Piliers_entree', 'Panneaux_entree')
CH = 29.4                                               # (le pan coupé : u - w = CH, de (29,7 ; 0,3) à (34 ; 4,6))
GU, GW = 33.8, 15.55                                     # (le milieu de l'ancienne entrée)
MU, MW = 31.85, 2.45                                     # (le milieu du pan coupé)
FENCE = ('Cloture', 'Cloture_bleue', 'Piliers', 'Luminaires', 'Vegetation')
for n, o in meshes.items():
    base = n.split('.')[0]
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); mw = o.matrix_world; inv = mw.inverted()
    if base in GATE:                                     # (le portail : tourné de -45° autour de son milieu, posé sur le pan coupé)
        a = math.radians(-45); ca, sa = math.cos(a), math.sin(a)
        for v in bm.verts:
            p = mw @ v.co; u, w = to_uw(p); du, dw = u - GU, w - GW
            nu, nw = MU + du * ca - dw * sa, MW + du * sa + dw * ca
            x, y = to_xy(nu, nw); v.co = inv @ Vector((x, y, p.z))
    elif base in FENCE:
        # l'angle coupé : les faces dans le coin (u - w > CH + 0,3, près de la rue et de la clôture nord) retirées
        # (coupée par le plan vertical du pan coupé : u - w = CH <=> x + y = (U0 - W0 - CH) / 1,3 ; le coin, x + y plus petit, retiré)
        k = (U0 - W0 - CH) / SU
        co = inv @ Vector((k, 0.0, 0.0)); no = (inv.to_3x3() @ Vector((1.0, 1.0, 0.0))).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
        # l'ancienne ouverture (w 12,3 .. 18,8 sur la clôture nord) : un morceau de clôture copié de w 19 .. 25,5, décalé
        if base in ('Cloture', 'Cloture_bleue', 'Piliers'):
            src = [f for f in bm.faces if (lambda c: (to_uw(c)[0] > 32.5 and 19.0 <= to_uw(c)[1] <= 25.5))(mw @ f.calc_center_median())]
            if src:
                res = bmesh.ops.duplicate(bm, geom=src)
                vs = [e for e in res['geom'] if isinstance(e, bmesh.types.BMVert)]
                for v in vs:
                    p = mw @ v.co; u, w = to_uw(p); x, y = to_xy(u, w - 6.6); v.co = inv @ Vector((x, y, p.z))
    bm.to_mesh(me); bm.free()
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', OUT)
