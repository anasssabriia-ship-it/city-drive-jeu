"""Le pont de pierre vers la maison sur l'eau (2026-11-14, plan.json, planche reference.png), affiné depuis
assets/models_touche_claude/pont_en_ruine (« il n'est pas en vrai en ruine ») : pierre de taille propre, pas d'éboulis.
Le long de l'axe (x en m depuis le bord de la promenade, y en travers, z vers le haut) :
- entrée : deux piliers de pierre à chapeau, portail en fer à barreaux et arc, sur la promenade ;
- rampe (1:12) au-dessus de la plage jusqu'au tablier (3,2 m), murs latéraux en pierre ;
- arches surbaissées au-dessus de l'eau (piles à avant-becs, archivoltes, pilastres, cordon, parapet à couvertine) ;
- escalier qui descend sur la plateforme de la maison ;
- plateforme : quai de pierre autour de la maison (même pierre), dallage, parapet bas, ouverte au pied de l'escalier.
    python tools/pont_maison/textures.py ; python tools/pont_maison/plan.py
    blender -b --python tools/pont_maison/build.py  ->  assets/pont_maison/pont.glb (coordonnées du monde)"""
import sys, math, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/touche_claude/planches_20261111'))
from common import Model
from mathutils import Vector, Matrix
import bpy
HERE = Path(__file__).resolve().parent; PL = json.load(open(HERE / 'plan.json'))
OUT = ROOT / 'assets/pont_maison'
m = Model('pont_maison'); m.tex = OUT / 'tex'
pierre = m.mat('pm_pierre_taille', (184, 168, 138), .88, image='pierre_taille.jpg')
dalle = m.mat('pm_dallage', (176, 164, 140), .9, image='dallage.jpg')
couv = m.mat('pm_couvertine', (196, 184, 160), .85)
fer = m.mat('pm_fer_forge', (28, 28, 26), .55, .7)
algue = m.mat('pm_pied_algues', (66, 72, 50), .95)

W = 6.0; DECK = 3.2; Z0 = -1.6; SPR = .5; RISE = 2.1; COR = DECK - .45; ZP = .05     # tablier, plateforme (m)
X_eau, X_plat = PL['X_eau'], PL['X_plat']
X_r = 1.6 + (DECK - .2) * 12                         # fin de la rampe (1:12)
NM = 19; HM = (DECK - ZP) / NM; GM = .32              # escalier : marches
X_esc = X_plat - NM * GM - .6                         # début de l'escalier (palier 0,6 m)
A0 = X_eau - 3                                        # première pile un peu avant l'eau
L_ar = X_esc - A0; P = 2.0
N = max(3, round((L_ar - P) / 10.0)); S = (L_ar - (N + 1) * P) / N
spans = [A0 + P + i * (S + P) for i in range(N)]
R = (S * S / 4 + RISE * RISE) / (2 * RISE); ZC = SPR + RISE - R
print('PONT : rampe 0-%.0f m, %d arches de %.1f m de %.0f à %.0f m, escalier %.0f-%.0f m' % (X_r, N, S, A0, X_esc, X_esc, X_plat))

def zdeck(x):
    if x < 1.6: return .2
    if x < X_r: return .2 + (x - 1.6) / 12
    if x < X_esc: return DECK
    return max(ZP, DECK - math.floor((x - X_esc - .6) / GM + 1) * HM) if x > X_esc + .6 else DECK

def profil(group, mat, ya, yb, xs, zb, zt):
    """Mur suivant le profil : faces y = ya et y = yb, dessus et bouts, de zb(x) à zt(x)."""
    for y, s in ((ya, -1), (yb, 1)):
        for xa, xb in zip(xs, xs[1:]):
            v = [(xa, y, zb(xa)), (xb, y, zb(xb)), (xb, y, zt(xb)), (xa, y, zt(xa))]
            m.mesh(group, mat, v, [(0, 1, 2, 3)] if s < 0 else [(1, 0, 3, 2)])
    for xa, xb in zip(xs, xs[1:]):
        m.mesh(group, mat, [(xa, ya, zt(xa)), (xb, ya, zt(xb)), (xb, yb, zt(xb)), (xa, yb, zt(xa))], [(0, 1, 2, 3)])
    for x in (xs[0], xs[-1]):
        m.mesh(group, mat, [(x, ya, zb(x)), (x, yb, zb(x)), (x, yb, zt(x)), (x, ya, zt(x))], [(0, 1, 2, 3)])

# ---------------------------------------------------------------- arches (comme le pont d'origine, sans ruine)
def arch(x0, k=36):
    cx = x0 + S / 2; half = math.asin(S / 2 / R)
    return [(cx + R * math.sin(-half + 2 * half * i / k), ZC + R * math.cos(-half + 2 * half * i / k)) for i in range(k + 1)]
for y, sg in ((-W / 2, -1), (W / 2, 1)):
    for x0 in spans:
        pts = arch(x0)
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            m.mesh('Tympans', pierre, [(xa, y, za), (xb, y, zb), (xb, y, COR), (xa, y, COR)], [(0, 1, 2, 3)] if sg < 0 else [(1, 0, 3, 2)])
            ca = Vector((xa - x0 - S / 2, 0, za - ZC)).normalized(); cb = Vector((xb - x0 - S / 2, 0, zb - ZC)).normalized()
            oa = Vector((xa, 0, za)) + ca * .45; ob = Vector((xb, 0, zb)) + cb * .45; yy = y + sg * .06
            v = [(xa, yy, za), (xb, yy, zb), (ob.x, yy, ob.z), (oa.x, yy, oa.z), (xa, y, za), (xb, y, zb), (ob.x, y, ob.z), (oa.x, y, oa.z)]
            m.mesh('Archivoltes', couv, v, [(0, 1, 2, 3) if sg < 0 else (1, 0, 3, 2), (0, 4, 5, 1) if sg < 0 else (4, 0, 1, 5), (3, 2, 6, 7) if sg < 0 else (2, 3, 7, 6)])
    for i in range(N + 1):                                     # faces des piles entre arches
        xa = A0 + i * (S + P); xb = xa + P
        m.mesh('Piles_faces', pierre, [(xa, y, Z0), (xb, y, Z0), (xb, y, COR), (xa, y, COR)], [(0, 1, 2, 3)] if sg < 0 else [(1, 0, 3, 2)])
        m.box('Pilastres', pierre, ((xa + xb) / 2, y + sg * .15, (SPR + COR) / 2 + .2), (P * .7, .3, COR - SPR - .4))
    m.box('Cordon', couv, ((A0 + X_esc) / 2, y + sg * .12, COR + .12), (X_esc - A0, .26, .24))
for x0 in spans:
    pts = arch(x0)
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        m.mesh('Voutes', pierre, [(xa, -W / 2, za), (xb, -W / 2, zb), (xb, W / 2, zb), (xa, W / 2, za)], [(1, 0, 3, 2)])
for i in range(N + 1):
    cx = A0 + i * (S + P) + P / 2
    m.box('Piles_noyau', pierre, (cx, 0, (Z0 + SPR) / 2), (P, W, SPR - Z0))
    for y in (-W / 2, W / 2):
        m.rod('Avant_becs', pierre, (cx, y, Z0), (cx, y, SPR - .25), P / 2, 20)
        m.rod('Avant_becs_chapeaux', couv, (cx, y, SPR - .25), (cx, y, SPR + .3), P / 2 + .05, 20, .22)
        m.rod('Pieds_algues', algue, (cx, y, -.62), (cx, y, -.3), P / 2 + .03, 20)
m.box('Remplissage', pierre, ((A0 + X_esc) / 2, 0, (COR + DECK) / 2 - .1), (X_esc - A0, W - .2, DECK - COR))

# ---------------------------------------------------------------- tablier, rampe, escalier, parapets
xs = [0, 1.6] + list(np.arange(2.6, X_r, 1.0)) + [X_r, A0, X_esc, X_esc + .6]
xs = sorted(set(round(x, 3) for x in xs if x <= X_esc + .6))
# dallage du tablier (rampe + plat)
for xa, xb in zip(xs, xs[1:]):
    m.mesh('Tablier', dalle, [(xa, -W / 2 + .4, zdeck(xa) + .02), (xb, -W / 2 + .4, zdeck(xb) + .02), (xb, W / 2 - .4, zdeck(xb) + .02), (xa, W / 2 - .4, zdeck(xa) + .02)], [(0, 1, 2, 3)])
# corps plein de la rampe (au-dessus de la plage) et murs latéraux
profil('Rampe', pierre, -W / 2, W / 2, [x for x in xs if x <= A0], lambda x: -.6, lambda x: zdeck(x))
# escalier
for j in range(NM):
    x0 = X_esc + .6 + j * GM; z = DECK - (j + 1) * HM
    m.box('Marches', dalle, (x0 + GM / 2, 0, (z + Z0) / 2 + .02), (GM + .01, W - .8, z - Z0 + .04))
profil('Escalier_joues', pierre, -W / 2, -W / 2 + .4, [X_esc, X_esc + .6, X_plat], lambda x: Z0, lambda x: DECK + .9 if x <= X_esc + .6 else ZP + .9)
profil('Escalier_joues', pierre, W / 2 - .4, W / 2, [X_esc, X_esc + .6, X_plat], lambda x: Z0, lambda x: DECK + .9 if x <= X_esc + .6 else ZP + .9)
m.box('Escalier_masse', pierre, ((X_esc + X_plat) / 2, 0, (Z0 + .2) / 2), (X_plat - X_esc, W - .8, .2 - Z0))
# parapets (0,9 m) le long de la rampe et du tablier, couvertine débordante
for ya, yb in ((-W / 2, -W / 2 + .4), (W / 2 - .4, W / 2)):
    xp = [x for x in xs if 1.6 <= x <= X_esc]
    profil('Parapets', pierre, ya, yb, xp, lambda x: zdeck(x), lambda x: zdeck(x) + .82)
    profil('Couvertines', couv, ya - .05, yb + .05, xp, lambda x: zdeck(x) + .82, lambda x: zdeck(x) + .92)

# ---------------------------------------------------------------- entrée : piliers + portail
for y in (-W / 2 - .1, W / 2 + .1):
    m.box('Entree_piliers', pierre, (.8, y, 1.75), (1.0, 1.0, 3.5))
    m.box('Entree_chapeaux', couv, (.8, y, 3.6), (1.2, 1.2, .2))
    m.box('Entree_chapeaux', couv, (.8, y, 3.78), (.8, .8, .16))
xg = .8
for y0, y1 in ((-W / 2 + .4, -.03), (.03, W / 2 - .4)):              # deux vantaux, barreaux + lisses + arc
    for z in (.25, 1.3, 2.35): m.box('Portail', fer, (xg, (y0 + y1) / 2, z), (.06, y1 - y0, .06))
    for y in np.arange(y0 + .06, y1, .13): m.box('Portail', fer, (xg, y, 1.3 + .0), (.035, .035, 2.2))
    for k in range(12):                                               # arc au sommet
        ya_ = y0 + (y1 - y0) * k / 12; yb_ = y0 + (y1 - y0) * (k + 1) / 12; c = (y0 + y1) / 2; hw = (y1 - y0) / 2
        za = 2.35 + .35 * (1 - ((ya_ - c) / hw) ** 2); zb = 2.35 + .35 * (1 - ((yb_ - c) / hw) ** 2)
        m.mesh('Portail', fer, [(xg - .03, ya_, za), (xg - .03, yb_, zb), (xg - .03, yb_, zb + .05), (xg - .03, ya_, za + .05)], [(0, 1, 2, 3)])

# ---------------------------------------------------------------- plateforme de la maison (même pierre)
d = np.array(PL['d']); S0 = np.array(PL['S0']); nl = np.array([d[1], -d[0]])
loc = lambda p: (float((np.array(p) - S0) @ d), float((np.array(p) - S0) @ nl))
contour = [loc(p) for p in PL['plateforme']]
if sum(contour[i][0] * contour[(i + 1) % len(contour)][1] - contour[(i + 1) % len(contour)][0] * contour[i][1] for i in range(len(contour))) < 0: contour = contour[::-1]
m.prism('Plateforme_quai', pierre, contour, -1.8, ZP - .02)
m.prism('Plateforme_dallage', dalle, contour, ZP - .02, ZP)
for (xa, ya), (xb, yb) in zip(contour, contour[1:] + contour[:1]):    # parapet bas, ouvert au pied de l'escalier
    mx, my = (xa + xb) / 2, (ya + yb) / 2
    if mx < X_plat + 3 and abs(my) < W / 2 + .5: continue
    L_ = math.hypot(xb - xa, yb - ya); ang = math.atan2(yb - ya, xb - xa)
    m.box('Plateforme_parapet', pierre, (mx, my, ZP + .4), (L_ + .05, .35, .8), ang)
    m.box('Plateforme_couvertine', couv, (mx, my, ZP + .84), (L_ + .1, .45, .08), ang)
    m.rod('Plateforme_algues', algue, (mx, my, -.6), (mx, my, -.35), .02, 4)

# ---------------------------------------------------------------- export, dans le monde
for (group, name), part in m.parts.items():
    me = bpy.data.meshes.new(group); me.from_pydata(part['v'], [], part['f']); me.update()
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [v for pair in part['uv'] for v in pair])
    for poly, sm in zip(me.polygons, part['smooth']): poly.use_smooth = sm
    ob = bpy.data.objects.new(group, me); bpy.context.collection.objects.link(ob); me.materials.append(part['material'])
    ob.matrix_world = Matrix(((d[0], nl[0], 0, S0[0]), (-d[1], -nl[1], 0, -S0[1]), (0, 0, 1, 0), (0, 0, 0, 1)))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for ob in meshes:
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
for ob in meshes: ob.select_set(True)
OUT.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT / 'pont.glb'), export_format='GLB', use_selection=True, export_apply=True)
print('écrit pont.glb', (OUT / 'pont.glb').stat().st_size // 1024, 'ko,', sum(len(o.data.polygons) for o in meshes), 'faces')
