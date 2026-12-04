"""Villa Art déco reconstruite en géométrie propre (algorithme Gemini), relevée à la main sur les vues orthographiques
albedo (kit/orthos, grilles kit/grille_*.png). Repère : x 0..13,8 m de gauche à droite (vue avant), y 0 = devant du
jardin -> 17,9 m au fond, z = hauteur. Maison : x 0,5..13,3, y 7,6..17,6 ; jardin devant (murets, portail, jardinières).
    blender -b --python assets/villa_art_deco/kit/villa.py -- <sortie.glb>"""
import bpy, sys, math
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
OUT = sys.argv[sys.argv.index('--') + 1]
Lt = 13.8; X = lambda u: u - Lt / 2                                   # (centré en x comme le scan)
k = K.Kit('villa_art_deco')
k.mur('enduit', (1.0, 0.92, 0.82), texture='enduit', taille=2.0)
k.mur('corniche', (0.97, 0.89, 0.79), texture='enduit', taille=2.0)
k.mur('soubassement', (0.78, 0.68, 0.58), texture='enduit', taille=2.0)
k.mur('dallage', (0.86, 0.72, 0.6), texture='pierre', taille=(1.5, 1.0), patine=False)
k.mur('toit', (0.5, 0.43, 0.38), texture='toit', taille=4.0, patine=False)
k.verre('verre', (0.03, 0.05, 0.06)); k.couleur('cadre', (0.86, 0.84, 0.78), rough=0.45)
k.couleur('fer', (0.05, 0.05, 0.05), rough=0.45, metal=0.7); k.couleur('alu', (0.08, 0.08, 0.08), rough=0.4, metal=0.7)
k.couleur('porte', (0.12, 0.07, 0.05), rough=0.5); k.couleur('brique', (0.55, 0.3, 0.2), rough=0.8)
k.couleur('feuillage', (0.12, 0.25, 0.08), rough=0.9); k.couleur('feuillage2', (0.2, 0.35, 0.1), rough=0.9)
k.couleur('lanterne', (0.05, 0.05, 0.05), rough=0.3, metal=0.8); k.couleur('pierre_noire', (0.25, 0.27, 0.27), rough=0.6)
Y0, Y1 = 7.6, 17.6; XG, XD = 0.5, 13.3
def F(u0, z0, u1, z1, nv=2, nh=2): return dict(u0=u0, z0=z0, u1=u1, z1=z1, nv=nv, nh=nh)
# ---------------------------------------------------------------- corps principal (0 .. 9,0 m)
H1 = 9.0
# façade avant (y = 7,6) : porche en creux au centre (x 3,9..9,9 sur 4,2 m)
fen_av = [F(1.85 - XG, 2.9, 3.1 - XG, 3.95, 2, 1), F(10.6 - XG, 2.9, 11.85 - XG, 3.95, 2, 1),
          F(1.9 - XG, 4.95, 3.1 - XG, 6.95, 2, 2), F(10.6 - XG, 4.95, 11.85 - XG, 6.95, 2, 2),
          F(4.95 - XG, 5.0, 5.45 - XG, 6.95, 1, 2), F(5.75 - XG, 5.0, 6.25 - XG, 6.95, 1, 2), F(7.6 - XG, 5.0, 8.1 - XG, 6.95, 1, 2), F(8.45 - XG, 5.0, 8.95 - XG, 6.95, 1, 2)]
o_av = (X(XG), Y0); Lf = XD - XG
k.mur_perce(o_av, (1, 0), Lf, 0, H1, [(f['u0'], f['z0'], f['u1'], f['z1']) for f in fen_av] + [(3.9 - XG, 0, 9.9 - XG, 4.2)], 'enduit')
for f in fen_av: k.fenetre(o_av, (1, 0), f['u0'], f['z0'], f['u1'], f['z1'], 'enduit', prof=0.22, nv=f['nv'], nh=f['nh'], cadre='cadre', ep=0.05)
# porche : creux de 1,6 m, porte d'entrée, deux fenêtres, colonnes rondes, lanterne
PR = 1.6; ua, ub = 3.9 - XG, 9.9 - XG
for q in ([K.Kit.P(o_av, (1, 0), ua, 0, 0), K.Kit.P(o_av, (1, 0), ua, 0, -PR), K.Kit.P(o_av, (1, 0), ua, 4.2, -PR), K.Kit.P(o_av, (1, 0), ua, 4.2, 0)][::-1],
          [K.Kit.P(o_av, (1, 0), ub, 0, 0), K.Kit.P(o_av, (1, 0), ub, 0, -PR), K.Kit.P(o_av, (1, 0), ub, 4.2, -PR), K.Kit.P(o_av, (1, 0), ub, 4.2, 0)]):
    k.face(q, 'enduit')
k.face([K.Kit.P(o_av, (1, 0), ua, 4.2, 0), K.Kit.P(o_av, (1, 0), ub, 4.2, 0), K.Kit.P(o_av, (1, 0), ub, 4.2, -PR), K.Kit.P(o_av, (1, 0), ua, 4.2, -PR)][::-1], 'enduit')
o_fd = (X(XG), Y0 + PR)
fen_po = [F(4.8 - XG, 1.0, 5.4 - XG, 3.2, 1, 2), F(8.6 - XG, 1.0, 9.2 - XG, 3.2, 1, 2)]
k.mur_perce(o_fd, (1, 0), ub, 0, 4.2, [(f['u0'], f['z0'], f['u1'], f['z1']) for f in fen_po] + [(6.1 - XG, 0, 7.7 - XG, 3.3)], 'enduit')
for f in fen_po: k.fenetre(o_fd, (1, 0), f['u0'], f['z0'], f['u1'], f['z1'], 'enduit', prof=0.18, nv=1, nh=2, cadre='cadre', ep=0.05, appui=False)
k.porte(o_fd, (1, 0), 6.1 - XG, 0, 7.7 - XG, 3.3, 'enduit', 'porte')
for cx in (5.05, 7.85):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.22, depth=4.2, location=(X(cx), Y0 - 0.25, 2.1)); c_ = bpy.context.active_object; c_.data.materials.append(k.mats['enduit'][0])
    k.boite((X(cx) - 0.3, Y0 - 0.55), (1, 0), 0, 0, 0.6, 0.25, 0, 0.6, 'corniche')
k.boite((X(6.9) - 0.12, Y0 + 0.6), (1, 0), 0, 3.55, 0.24, 3.95, 0, 0.24, 'lanterne'); k.boite((X(6.9) - 0.01, Y0 + 0.7), (1, 0), 0, 3.95, 0.02, 4.2, 0, 0.02, 'lanterne')
k.face([(X(3.9), 0, 0.02), (X(9.9), 0, 0.02), (X(9.9), Y0 + PR, 0.02), (X(3.9), Y0 + PR, 0.02)], 'dallage')
# dalle du balcon au-dessus du porche + garde-corps en fer ; balconnets des fenêtres hautes
arc1 = [(X(6.85) + 3.35 * math.cos(math.radians(a)), Y0 + 0.2 - 1.7 * math.sin(math.radians(a))) for a in range(0, 181, 10)]   # balcon arrondi du 1er étage (vue de biais du scan)
k.prisme(arc1, 4.2, 4.75, 'corniche', haut=True, bas=True)
k.garde_corps([(x_ + (0.0), y_) for (x_, y_) in [(X(6.85) + 3.2 * math.cos(math.radians(a)), Y0 + 0.2 - 1.55 * math.sin(math.radians(a))) for a in range(0, 181, 10)]], 4.75, 0.75, 'barreaux', 'fer')
for (a, b) in ((1.85, 3.15), (10.55, 11.9)):
    k.boite((X(a), Y0), (1, 0), 0, 4.85, b - a, 4.95, 0, 0.12, 'corniche')
    k.garde_corps([(X(a), Y0 - 0.1), (X(b), Y0 - 0.1)], 4.95, 0.55, 'barreaux', 'fer')
# pignons gauche / droit : grandes fenêtres vers le fond, petite au milieu (vue de côté : u = 17,9 - y)
for (xf, d_, o_) in ((XG, (0, -1), (X(XG), Y1)), (XD, (0, 1), (X(XD), Y0))):
    L_ = Y1 - Y0
    if d_ == (0, -1): fen = [F(17.9 - 2.85 - Y0 - 0.0, 4.0, 17.9 - 1.4 - Y0, 6.9, 2, 2), F(17.9 - 2.85 - Y0, 0.6, 17.9 - 1.4 - Y0, 3.4, 2, 2), F(17.9 - 7.4 - Y0, 4.4, 17.9 - 6.3 - Y0, 6.15, 1, 2)]
    else: fen = [F(17.9 - 2.85 - Y0, 4.0, 17.9 - 1.4 - Y0, 6.9, 2, 2), F(17.9 - 2.85 - Y0, 0.6, 17.9 - 1.4 - Y0, 3.4, 2, 2), F(17.9 - 7.4 - Y0, 4.4, 17.9 - 6.3 - Y0, 6.15, 1, 2)]
    if d_ == (0, -1): fen = [dict(f, u0=L_ - f['u1'], u1=L_ - f['u0']) for f in fen]     # (pignon gauche parcouru de l'arrière vers l'avant)
    k.mur_perce(o_, d_, L_, 0, H1, [(f['u0'], f['z0'], f['u1'], f['z1']) for f in fen], 'enduit')
    for f in fen: k.fenetre(o_, d_, f['u0'], f['z0'], f['u1'], f['z1'], 'enduit', prof=0.22, nv=f['nv'], nh=f['nh'], cadre='cadre', ep=0.05)
k.quad((X(XD), Y1), (-1, 0), 0, 0, Lf, H1, 0, 'enduit')                              # arrière : mur lisse (comme le scan)
k.boite((X(XG), Y0), (1, 0), 0, 0, Lf, 0.35, -(Y1 - Y0), 0.04, 'soubassement', ('avant',))
# ---------------------------------------------------------------- corniches en gradins + niveaux en retrait
def anneau(x0, y0, x1, y1, z0, z1, mat='corniche'):
    k.prisme([(X(x0), y0), (X(x1), y0), (X(x1), y1), (X(x0), y1)], z0, z1, mat, haut=True, bas=True)
anneau(0.0, Y0 - 0.8, 13.8, Y1 + 0.3, 7.75, 8.05)                      # grande corniche (débord 0,5-0,8 m)
anneau(0.3, Y0 - 0.25, 13.5, Y1 + 0.1, 8.95, 9.2)
k.prisme([(X(1.1), 10.3), (X(12.6), 10.3), (X(12.6), 17.0), (X(1.1), 17.0)], 9.2, 10.0, 'enduit', haut=False)
anneau(0.6, 9.7, 13.0, 17.3, 9.95, 10.15)
k.prisme([(X(1.3), 10.5), (X(12.5), 10.5), (X(12.5), 16.7), (X(1.3), 16.7)], 10.15, 10.9, 'enduit', haut=False)
anneau(1.2, 10.4, 12.6, 16.8, 10.9, 11.1)
k.face([(X(1.3), 10.5, 11.1), (X(12.5), 10.5, 11.1), (X(12.5), 16.7, 11.1), (X(1.3), 16.7, 11.1)], 'toit')
for (a, b) in ((3.3, 3.9), (9.4, 10.0)): k.boite((X(a), 11.2), (1, 0), 0, 11.1, b - a, 11.7, 0, 0.6, 'corniche')       # souches
k.boite((X(5.2), 12.0), (1, 0), 0, 11.1, 3.4, 11.6, 0, 2.6, 'corniche')                                               # édicule
# balcon arrondi du sommet (au-dessus du porche) : demi-ellipse + garde-corps
arc = [(X(6.85) + 2.25 * math.cos(math.radians(a)), Y0 - 0.9 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
k.prisme(arc, 8.75, 8.95, 'corniche', haut=True, bas=True)
k.garde_corps(arc, 8.95, 0.5, 'barreaux', 'fer')
# ---------------------------------------------------------------- jardin de devant
k.face([(X(1.0), 0.0, 0.03), (X(12.8), 0.0, 0.03), (X(12.8), Y0, 0.03), (X(1.0), Y0, 0.03)], 'dallage')
for (a, b) in ((1.0, 4.0), (9.6, 12.8)):                                                    # murets avant + piliers à chapeau brique
    k.boite((X(a), 0.0), (1, 0), 0, 0, b - a, 2.0, -0.35, 0, 'enduit')
for (a, b) in ((1.9, 3.25), (9.8, 11.1)):
    k.boite((X(a), 0.0), (1, 0), 0, 0, b - a, 2.75, -0.4, 0.05, 'enduit'); k.boite((X(a) - 0.05, 0.0), (1, 0), 0, 2.75, b - a + 0.1, 2.9, -0.45, 0.1, 'brique')
for xs in (3.45, 10.25): k.boite((X(xs) - 0.15, 0.0), (1, 0), 0, 0.3, 0.3, 2.3, 0, 0.06, 'pierre_noire')
# portail en fer forgé à barreaux (Art déco : cadres carrés)
og = (X(4.0), -0.05); LG = 5.6
for u in [i * 0.115 for i in range(int(LG / 0.115) + 1)]: k.boite(og, (1, 0), u, 0.05, u + 0.025, 2.55, -0.02, 0.02, 'fer')
for z in (0.05, 0.45, 1.3, 2.15, 2.55): k.boite(og, (1, 0), 0, z, LG, z + 0.05, -0.025, 0.025, 'fer')
for i in range(4):
    a = i * LG / 4
    for (m_, z0_, z1_) in ((0.25, 0.6, 1.15), (0.25, 1.45, 2.0)):
        k.boite(og, (1, 0), a + m_, z0_, a + LG / 4 - m_, z0_ + 0.04, -0.03, 0.03, 'fer'); k.boite(og, (1, 0), a + m_, z1_ - 0.04, a + LG / 4 - m_, z1_, -0.03, 0.03, 'fer')
        k.boite(og, (1, 0), a + m_, z0_, a + m_ + 0.04, z1_, -0.03, 0.03, 'fer'); k.boite(og, (1, 0), a + LG / 4 - m_ - 0.04, z0_, a + LG / 4 - m_, z1_, -0.03, 0.03, 'fer')
# jardinières latérales (murets de 2,2 m, brique / grilles en façade de rue) + massifs
for (xa, xb) in ((1.6, 4.0), (9.2, 12.2)):
    k.prisme([(X(xa), 0.4), (X(xb), 0.4), (X(xb), 6.6), (X(xa), 6.6)], 0, 1.9, 'enduit', haut=False)
    k.face([(X(xa) + 0.15, 0.55, 1.85), (X(xb) - 0.15, 0.55, 1.85), (X(xb) - 0.15, 6.45, 1.85), (X(xa) + 0.15, 6.45, 1.85)], 'brique')   # terre
for (xa, xb, d_) in ((0.5, 1.6, None), (12.2, 13.3, None)):
    k.prisme([(X(xa), 0.4), (X(xb), 0.4), (X(xb), Y0), (X(xa), Y0)], 0, 2.2, 'enduit', haut=True)                  # murs latéraux du jardin
k.patiner(sol=0.0)
# haies des jardinières : haie basse du jeu (assets/plants/haie_basse.glb), copies liées (un seul maillage dans le glb)
from mathutils import Vector
avant = set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/plants/haie_basse.glb')
H_ = [o for o in bpy.context.scene.objects if o not in avant and o.type == 'MESH']
for o in H_: bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.select_all(action='DESELECT')
for o in H_: o.select_set(True)
bpy.context.view_layer.objects.active = H_[0]
if len(H_) > 1: bpy.ops.object.join()
haie = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bb = [Vector(c) for c in haie.bound_box]; lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
haie.data.transform(__import__('mathutils').Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
long_ = max(hi.x - lo.x, hi.y - lo.y); axe_x = (hi.x - lo.x) >= (hi.y - lo.y)
for (xa, xb) in ((1.6, 4.0), (9.2, 12.2)):
    n = max(1, round(5.9 / long_))
    for j_ in range(n):
        ob = haie.copy(); bpy.context.scene.collection.objects.link(ob)
        ob.location = (X((xa + xb) / 2), 0.55 + 5.9 * (j_ + 0.5) / n, 1.85); ob.rotation_euler = (0, 0, 0 if not axe_x else math.pi / 2)
        sx = min(2.0, (xb - xa - 0.3) / ((hi.y - lo.y) if axe_x else (hi.x - lo.x))); ob.scale = (sx, sx, min(sx, 1.0 / max(hi.z - lo.z, 0.1)))
bpy.data.objects.remove(haie)
k.exporter(OUT)
