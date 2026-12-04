"""Institut Français (2026-12-04, l'utilisateur : « génère ces deux bâtiments », élévation assets/institut_francais/source/
reference.png). Reconstruction en géométrie propre (kit de façades, algorithme Gemini), relevée à 50 px/m (sol y = 945 px,
x0 = 25 px) :
  - grand bloc haut en panneaux de pierre blanche (21,5 x 12 x 17,3 m) : oculus rond creusé et vitré à meneaux,
    lettres 3D « INSTITUT FRANÇAIS », « المعهد الفرنسي », « 121 » (lettres fines en relief), drapeau français sur hampe ;
  - bâtiment bas (10,3 m) : aile gauche à bandeaux de fenêtres, colonnade courbe (quart de cercle) devant un mur-rideau,
    partie droite à 9 pilastres blancs, bandeau haut, garde-corps de l'étage, mur-rideau en verre ;
  - verrière d'exposition en avant (verre clair à fixations d'araignée, poteaux / poutres acier, « EXPOSITION » jaune) ;
  - verre transparent (alpha) devant des fonds d'intérieur tirés de l'élévation (salles éclairées, tableaux) ;
  - pelouse, haies du jeu (haie_basse) ; les deux arbres de l'image ne sont pas modélisés (arbres du jeu posés en ville).
    blender -b --python assets/institut_francais/kit/institut.py -- <sortie.glb>"""
import bpy, sys, math, os
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]
D_ = 'C:/dev/game/assets/institut_francais/'
S, G, XP = 50.0, 945, 25
U = lambda px: (px - XP) / S; Z = lambda py: (G - py) / S
L = U(1425); LX = lambda u: u - L / 2                                 # centré en x
k = K.Kit('institut_francais')
# ---------------------------------------------------------------- fonds d'intérieur (recadrés dans l'élévation)
k.mur('pierre', (0.95, 0.95, 0.94), texture='pierre', taille=(1.5, 1.0))
k.mur('enduit', (0.96, 0.96, 0.95), texture='enduit', taille=2.0)
k.couleur('pilastre', (0.93, 0.93, 0.92), rough=0.5)
k.couleur('acier', (0.72, 0.74, 0.76), rough=0.3, metal=0.9); k.couleur('cadre', (0.8, 0.82, 0.83), rough=0.3, metal=0.7)
k.couleur('lettres', (0.78, 0.78, 0.77), rough=0.35, metal=0.4); k.couleur('jaune', (0.95, 0.85, 0.05), rough=0.4); k.mats['jaune'][0].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0.95, 0.85, 0.05, 1); k.mats['jaune'][0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.4
k.couleur('pelouse', (0.12, 0.3, 0.06), rough=0.95); k.couleur('dallage', (0.72, 0.71, 0.68), rough=0.8); k.couleur('verre_op', (0.03, 0.05, 0.06), rough=0.05, coat=0.5)
k.verre('verre', (0.03, 0.05, 0.06))
k.couleur('glace', (0.55, 0.75, 0.75), rough=0.03, coat=0.6)
gm = k.mats['glace'][0]; gb = gm.node_tree.nodes['Principled BSDF']; gb.inputs['Alpha'].default_value = 0.22
try: gm.surface_render_method = 'BLENDED'
except Exception: gm.blend_method = 'BLEND'
for nom in ('int_atrium', 'int_droite', 'int_courbe', 'drapeau'):
    k.image(nom, D_ + 'kit/%s.jpg' % nom, rough=0.8, emission=0.15 if nom.startswith('int') else 0.0)
UV1 = [(0, 0), (1, 0), (1, 1), (0, 1)]
H1 = Z(432); H2 = Z(80); P1 = 24.0                                    # bâtiment bas, bloc haut, profondeur
# ---------------------------------------------------------------- aile gauche (u 0..3,6) et volume bas
xa, xb = LX(0), LX(U(205))
k.mur_perce((xa, 0), (1, 0), xb - xa, 0, H1, [(U(85), Z(555), U(240) if U(240) < xb - xa else xb - xa - 0.2, Z(490)), (U(85), Z(700), U(205) - 0.4, Z(640)), (U(85), Z(900), U(205) - 0.4, Z(830))], 'enduit')
for (a, b, z0, z1) in ((U(85), min(U(240), xb - xa - 0.2), Z(555), Z(490)), (U(85), U(205) - 0.4, Z(700), Z(640)), (U(85), U(205) - 0.4, Z(900), Z(830))):
    k.fenetre((xa, 0), (1, 0), a, z0, b, z1, 'enduit', prof=0.18, nv=None, nh=1, cadre='cadre', ep=0.05, appui=False)
k.quad((xa, P1), (0, -1), 0, 0, P1, H1, 0, 'enduit')                 # pignon gauche
k.boite((xa, 0), (1, 0), 0, Z(432), xb - xa + 0.2, Z(420), -0.1, 0.25, 'pilastre')      # couvertine
k.boite((xa + 0.9, 0.3), (1, 0), 0, H1, xb - xa - 0.9, H1 + 0.6, -P1 * 0.4, 0, 'enduit')  # gradin du toit de l'aile (vers l'arrière)
# ---------------------------------------------------------------- colonnade courbe (quart de cercle) u 3,6 -> 7,6
cxc, cyc, R = LX(U(405)), 0.0, U(405) - U(205)
arc = [(cxc - R * math.cos(math.radians(a)), cyc - R * 0.65 * math.sin(math.radians(a))) for a in range(0, 91, 10)]
for (p, q) in zip(arc, arc[1:]):                                       # mur-rideau courbe en retrait + fond d'intérieur
    d = (q[0] - p[0], q[1] - p[1]); l_ = math.hypot(*d); d = (d[0] / l_, d[1] / l_); n = (d[1], -d[0])
    o = (p[0] - n[0] * 1.2, p[1] - n[1] * 1.2)
    k.quad(o, d, 0, 0, l_, Z(560), -0.3, 'int_courbe', uvs=[(arc.index(p) / 9, 0), ((arc.index(p) + 1) / 9, 0), ((arc.index(p) + 1) / 9, 1), (arc.index(p) / 9, 1)])
    k.quad(o, d, 0, 0, l_, Z(560), 0.0, 'glace')
for a in range(0, 91, 15):                                             # colonnes rondes
    x = cxc - R * math.cos(math.radians(a)); y = cyc - R * 0.65 * math.sin(math.radians(a))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.22, depth=Z(560), location=(x, y, Z(560) / 2)); bpy.context.active_object.data.materials.append(k.mats['pilastre'][0])
arc2 = [(cxc - (R + 0.4) * math.cos(math.radians(a)), cyc - (R + 0.4) * 0.65 * math.sin(math.radians(a))) for a in range(0, 91, 10)]
k.prisme(arc2 + [(cxc, 1.0), (cxc - R - 0.4, 1.0)], Z(560), Z(500), 'pilastre', haut=True, bas=True)   # bandeau courbe
# ---------------------------------------------------------------- partie droite u 18 -> 28 : pilastres + mur-rideau à 2 niveaux
x0r = LX(U(925)); Lr = LX(L) - x0r
k.quad((x0r, 1.0), (1, 0), 0, 0, Lr, Z(520), -0.05, 'int_droite', uvs=UV1)
k.quad((x0r, 1.0), (1, 0), 0, 0, Lr, Z(520), 0.6, 'glace')
for (z0, z1) in ((Z(712), Z(700)), (Z(525), Z(518))):                                                 # nez de dalle
    k.boite((x0r, 1.0), (1, 0), 0, z0, Lr, z1, 0, 0.7, 'pilastre')
k.garde_corps([(x0r, 0.35), (x0r + Lr, 0.35)], Z(700), 0.9, 'barreaux', 'acier')
for px in (940, 997, 1055, 1112, 1170, 1227, 1285, 1342, 1400):                                       # pilastres
    u = LX(U(px)); k.boite((u - 0.18, 0.0), (1, 0), 0, 0, 0.36, Z(520), -0.05, 0.75, 'pilastre')
k.boite((x0r - 0.2, 0.0), (1, 0), 0, Z(520), Lr + 0.2, H1, -0.1, 0.9, 'enduit', ('avant', 'haut', 'bas', 'dr'))    # bandeau haut
k.quad((LX(L), 0), (0, 1), 0, 0, P1, H1, 0, 'enduit')                                                # pignon droit
# fond derrière l'atrium et la colonnade, arrière, toit du bâtiment bas
k.quad((LX(U(405)), 1.0), (1, 0), 0, 0, U(925) - U(405), H1, -0.5, 'enduit')
k.quad((LX(L), P1), (-1, 0), 0, 0, L, H1, 0, 'enduit')
k.face([(LX(0), 0, H1), (LX(L), 0, H1), (LX(L), P1, H1), (LX(0), P1, H1)], 'enduit')
# ---------------------------------------------------------------- bloc haut : panneaux de pierre, oculus, lettres, drapeau
xh0, xh1, yh = LX(U(312)), LX(U(1385)), 1.5; Lh = xh1 - xh0; yh1 = yh + 12.0
ocx, ocz, ocr = U(600) - U(312), Z(290), 85 / S
# façade avant : percée d'un carré autour de l'oculus, refermée par un anneau (le kit ne perce que des rectangles)
k.mur_perce((xh0, yh), (1, 0), Lh, H1, H2, [(ocx - ocr, ocz - ocr, ocx + ocr, ocz + ocr)], 'pierre')
n = 32; P_ = K.Kit.P
for i in range(n):
    a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
    def carre(a):                                                           # point du carré englobant sur le même rayon
        c, s_ = math.cos(a), math.sin(a); m = max(abs(c), abs(s_)); return (ocx + ocr * c / m, ocz + ocr * s_ / m)
    c0, c1 = (ocx + ocr * math.cos(a0), ocz + ocr * math.sin(a0)), (ocx + ocr * math.cos(a1), ocz + ocr * math.sin(a1))
    q0, q1 = carre(a0), carre(a1)
    k.face([P_((xh0, yh), (1, 0), q0[0], q0[1], 0), P_((xh0, yh), (1, 0), q1[0], q1[1], 0), P_((xh0, yh), (1, 0), c1[0], c1[1], 0), P_((xh0, yh), (1, 0), c0[0], c0[1], 0)], 'pierre')
    k.face([P_((xh0, yh), (1, 0), c0[0], c0[1], 0), P_((xh0, yh), (1, 0), c1[0], c1[1], 0), P_((xh0, yh), (1, 0), c1[0], c1[1], -1.2), P_((xh0, yh), (1, 0), c0[0], c0[1], -1.2)], 'pierre')
    k.face([P_((xh0, yh), (1, 0), ocx, ocz, -1.2), P_((xh0, yh), (1, 0), c0[0], c0[1], -1.2), P_((xh0, yh), (1, 0), c1[0], c1[1], -1.2)], 'verre')
for (du, dz, w_, h_) in ((-0.03, -ocr, 0.06, 2 * ocr), (ocr * 0.45 - 0.03, -ocr * 0.9, 0.06, 1.8 * ocr), (-ocr, -0.4, 2 * ocr, 0.06), (-ocr, -0.7, 2 * ocr, 0.06)):   # meneaux + garde-corps vus à travers
    k.boite((xh0, yh), (1, 0), ocx + du, ocz + dz, ocx + du + w_, ocz + dz + h_, -1.15, -1.1, 'acier')
k.quad((xh1, yh), (0, 1), 0, H1, 12.0, H2, 0, 'pierre'); k.quad((xh0, yh1), (0, -1), 0, H1, 12.0, H2, 0, 'pierre')
k.quad((xh1, yh1), (-1, 0), 0, H1, Lh, H2, 0, 'pierre')
k.face([(xh0, yh, H2), (xh1, yh, H2), (xh1, yh1, H2), (xh0, yh1, H2)], 'enduit')
def texte(corps, police, taille, x, z, ext=0.06, mat='lettres', y=None, ancrage='LEFT'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = corps; cu.font = bpy.data.fonts.load('C:/Windows/Fonts/' + police)
    cu.size = taille; cu.extrude = ext; cu.align_x = ancrage; cu.space_character = 1.15 if corps.isupper() else 1.0
    ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, 0); ob.location = (x, (yh if y is None else y) - ext, z)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.convert(target='MESH'); ob.select_set(False)
    ob.data.materials.clear(); ob.data.materials.append(k.mats[mat][0]); return ob
texte('INSTITUT  FRANÇAIS', 'segoeuil.ttf', 1.15, LX(U(752)), H1 + 0.25)
AR = ''.join(['\uFEF2', '\uFEB4', '\uFEE8', '\uFEAE', '\uFED4', '\uFEDF', '\uFE8D']) + ' ' + ''.join(['\uFEAA', '\uFEEC', '\uFECC', '\uFEE4', '\uFEDF', '\uFE8D'])   # المعهد الفرنسي (ordre visuel)
texte(AR, 'tahoma.ttf', 1.35, LX(U(352)), H1 + 0.3)
texte('121', 'segoeuil.ttf', 4.7, LX(U(1085)), Z(245), ext=0.08)
# drapeau : hampe inclinée + toile tricolore
hx, hz = LX(U(690)), Z(385)
k.boite((hx, yh - 0.05), (0.8, 0.6), 0, hz, 0.05, hz + 0.05, 0, 0.05, 'acier')
o_d = (hx, yh - 0.35); k.face([(hx, yh - 0.3, hz), (hx + 1.1, yh - 0.3, hz + 0.75), (hx + 1.1, yh - 0.3, hz + 1.55), (hx, yh - 0.3, hz + 0.8)], 'drapeau', [(0, 0), (1, 0), (1, 1), (0, 1)])
# ---------------------------------------------------------------- verrière d'exposition u 7,6 -> 18 (en avant de 3 m)
xv0, xv1, yv0, yv1, hv = LX(U(405)), LX(U(925)), -3.0, 1.0, Z(432)
k.quad((xv0, yv0 + 3.2), (1, 0), 0, 0, xv1 - xv0, hv, 0, 'int_atrium', uvs=UV1)            # fond de salle (exposition)
for (o, d, l_) in (((xv0, yv0), (1, 0), xv1 - xv0), ((xv1, yv0), (0, 1), yv1 - yv0), ((xv0, yv1), (0, -1), yv1 - yv0)):
    k.quad(o, d, 0, 0, l_, hv, 0, 'glace')
k.face([(xv0, yv0, hv), (xv1, yv0, hv), (xv1, yv1, hv), (xv0, yv1, hv)], 'glace')
nb = 8
for i in range(nb + 1):                                               # poteaux verticaux + fixations, poutres du toit
    x = xv0 + (xv1 - xv0) * i / nb
    k.boite((x - 0.04, yv0), (1, 0), 0, 0, 0.08, hv, -0.12, 0.0, 'acier')
    k.boite((x - 0.04, yv0), (1, 0), 0, hv - 0.15, 0.08, hv, -(yv1 - yv0), 0, 'acier')      # poutres du toit (vers la façade)
    for z in (hv * 0.33, hv * 0.66, hv - 0.4):
        k.boite((x - 0.18, yv0), (1, 0), 0, z - 0.02, 0.36, z + 0.02, -0.06, -0.02, 'acier')
for z in (hv * 0.33, hv * 0.66): k.boite((xv0, yv0), (1, 0), 0, z - 0.03, xv1 - xv0, z + 0.03, -0.02, 0.0, 'acier')
for (a, b) in ((U(430), U(500)), (U(630), U(705))):                  # portes vitrées (cadres)
    for (u0, z0, u1, z1) in ((a, 0, a + 0.05, Z(820)), (b - 0.05, 0, b, Z(820)), (a, Z(820) - 0.05, b, Z(820))):
        k.boite((LX(0), yv0), (1, 0), u0, z0, u1, z1, -0.06, 0.0, 'acier')
texte('EXPOSITION', 'segoeui.ttf', 1.75, LX(U(452)), Z(698), ext=0.05, mat='jaune', y=yv0 - 0.02)          # (lettres collées devant la verrière, comme sur l'image)
# ---------------------------------------------------------------- sol : pelouse, allée, haies du jeu
k.face([(LX(0) - 0.5, -8.0, 0.02), (LX(L) + 0.5, -8.0, 0.02), (LX(L) + 0.5, 0.0, 0.02), (LX(0) - 0.5, 0.0, 0.02)], 'pelouse')
k.face([(xv0, -8.0, 0.04), (xv1, -8.0, 0.04), (xv1, yv0, 0.04), (xv0, yv0, 0.04)], 'dallage')
k.boite((LX(0) - 0.5, -8.4), (1, 0), 0, 0, L + 1.0, 0.25, -0.4, 0, 'dallage')
k.patiner(sol=0.0)
avant = set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/plants/haie_basse.glb')
Hs = [o for o in bpy.context.scene.objects if o not in avant and o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in Hs: o.select_set(True)
bpy.context.view_layer.objects.active = Hs[0]
if len(Hs) > 1: bpy.ops.object.join()
haie = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bb = [Vector(c) for c in haie.bound_box]; lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
haie.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))); lg = max(hi.x - lo.x, hi.y - lo.y); ax = (hi.x - lo.x) >= (hi.y - lo.y)
def rangee(x0, x1, y, h):
    n_ = max(1, round((x1 - x0) / (lg * 1.0)))
    for j in range(n_):
        ob = haie.copy(); bpy.context.scene.collection.objects.link(ob); ob.location = (x0 + (x1 - x0) * (j + 0.5) / n_, y, 0.0)
        ob.rotation_euler = (0, 0, 0 if ax else math.pi / 2); s = h / max(hi.z - lo.z, 0.1); ob.scale = (1.0, 1.0, s)
rangee(LX(U(10)), LX(U(1430)), -7.2, 1.1); rangee(LX(U(15)), LX(U(245)), -1.2, 0.9); rangee(LX(U(1240)), LX(U(1430)), -1.2, 0.8)
bpy.data.objects.remove(haie)
k.exporter(OUT)
