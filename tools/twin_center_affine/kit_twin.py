"""Twin Center refait au kit de façades (2026-12-03) : les deux tours de assets/twin_center.glb sont remplacées par des tours
en géométrie propre : panneaux de pierre blanche à agrafes (texture 'twin'), ouvertures relevées sur la photo
(layout.json) en vraies fenêtres 3D à vrai verre (reflets naturels), triangles en creux en haut de la tour gauche, bandeau
violet « ibwi » en saillie sur les 4 faces de la tour droite, toit, deux mâts d'antennes. Socle, marches et enseignes du
modèle d'origine gardés.
    blender -b --python tools/twin_center_affine/kit_twin.py   -> assets/twin_center_affine/twin_center.glb"""
import bpy, bmesh, sys, json, math
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
from mathutils import Vector
D = 'C:/dev/game/assets/twin_center_affine/'
L = json.load(open(D + 'layout.json'))
TOURS = [('G', 6.0, (27.04, 27.93), (-22.95, 14.13), 122.5), ('D', 82.5, (31.38, 28.54), (23.3, 16.0), 119.5)]
k = K.Kit('twin_center')
# ---- socle d'origine (tours retirées : faces dont le centre tombe dans l'emprise des tours)
bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/twin_center.glb')
def axes(ang):
    r = math.radians(ang); return (math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r))
def dedans(p, t, marge=2.5):
    u, v = axes(t[1]); dx, dy = p.x - t[3][0], p.y - t[3][1]
    return abs(dx * u[0] + dy * u[1]) < t[2][0] / 2 + marge and abs(dx * v[0] + dy * v[1]) < t[2][1] / 2 + marge
for o in [x for x in bpy.context.scene.objects if x.type == 'MESH']:
    if not o.name.startswith('twin_'): continue
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(dedans(M @ f.calc_center_median(), t) for t in TOURS) or max((M @ v.co).z for v in f.verts) > 12], context='FACES')   # (+ restes hauts : poteau d'angle de l'ancienne tour)
    bm.to_mesh(o.data); bm.free()
# ---- matériaux
k.mur('pierre_twin', (1.0, 1.0, 1.0), texture='twin', taille=(2.25, 3.4))
k.verre('verre', (0.025, 0.06, 0.07))
k.couleur('cadre', (0.80, 0.81, 0.82), rough=0.35, metal=0.6)
k.couleur('alu', (0.6, 0.61, 0.63), rough=0.3, metal=0.85)
k.couleur('toit', (0.62, 0.61, 0.6), rough=0.9)
k.image('bandeau', D + 'bandeau_ibwi.jpg', rough=0.45)
k.couleur('violet', (0.30, 0.05, 0.35), rough=0.45)
k.couleur('antenne', (0.3, 0.3, 0.32), rough=0.4, metal=0.7)
for nom, ang, (lu, lv), (cx, cy), H in TOURS:
    u, v = axes(ang)
    C = [(cx + su * lu / 2 * u[0] + sv * lv / 2 * v[0], cy + su * lu / 2 * u[1] + sv * lv / 2 * v[1]) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lay = L[nom]; zb = lay.get('bande', 1.0) * H if nom == 'D' else H
    for i in range(4):
        a, b = C[i], C[(i + 1) % 4]; Lf = math.dist(a, b); d = ((b[0] - a[0]) / Lf, (b[1] - a[1]) / Lf)
        F = []
        for f in lay['fenetres']:
            g = dict(u0=f['u0'] * Lf, u1=f['u1'] * Lf, z0=f['z0'] * H, z1=min(f['z1'] * H, zb - 0.3))
            if f.get('triangle'): g['triangle'] = True; g['prof'] = 0.45
            Wm, Hm = g['u1'] - g['u0'], g['z1'] - g['z0']
            if Wm < 3.2 and Hm < 4.5: g['nv'], g['nh'] = 1, 0                     # petites fenêtres : un meneau
            else: g['nv'], g['nh'] = max(1, round(Wm / 1.6) - 1), max(1, round(Hm / 2.3) - 1)   # murs-rideaux : un module / niveau
            F.append(g)
        k.facade(a, d, Lf, 0.0, zb, 'pierre_twin', F, prof=0.3, ep=0.07, appui=False)
        if nom == 'D':                                                               # bandeau violet en saillie de 15 cm
            k.quad(a, d, 0, zb, Lf, H, 0.15, 'bandeau', uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            k.quad(a, d, 0, zb - 0.01, Lf, zb, 0.15, 'violet')
            k.face([K.Kit.P(a, d, 0, zb, 0.15), K.Kit.P(a, d, 0, zb, 0), K.Kit.P(a, d, Lf, zb, 0), K.Kit.P(a, d, Lf, zb, 0.15)], 'violet')
    k.face([(*p, H) for p in C], 'toit')
    if nom == 'D':
        for (fu, fv, hm) in ((-0.18, 0.15, 9.0), (0.2, 0.15, 13.0)):
            px, py = cx + fu * lu * u[0] + fv * lv * v[0], cy + fu * lu * u[1] + fv * lv * v[1]
            k.boite((px, py), u, -0.3, H, 0.3, H + hm, -0.3, 0.3, 'antenne')
            for z in (0.55, 0.8):
                for s in (-1, 1): k.boite((px, py), u, s * 0.7 - 0.2, H + hm * z - 0.9, s * 0.7 + 0.2, H + hm * z + 0.9, -0.2, 0.2, 'antenne')
    elif nom == 'G':
        k.boite(C[0], (u[0], u[1]), 0, H, lu, H + 0.6, -lv, 0, 'toit', ('haut',))
k.patiner(sol=0.0, haut=None, pied=(0.9, 1.0), coulure=0.95)
k.exporter(D + 'twin_center.glb')
