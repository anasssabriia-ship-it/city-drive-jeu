"""Immeuble de boulevard jaune crème (planche assets/bourgonne/planches/boulevard_jaune.png) : R+6, façade étroite sur le
boulevard (9 m) avec, à gauche, une pile de balcons arrondis en saillie (garde-corps en fer forgé) devant des baies d'angle,
angle avant gauche arrondi, dalle-casquette arrondie en haut, une colonne de fenêtres à droite ; soubassement en pierre et
deux grandes vitrines ; long flanc (40 m) à fenêtres régulières et colonne de loggias à garde-corps verts près de l'avant.
Élévation de face « Frontal elevation » (27,4 px/m) ; flanc droit : « Side / rear elevation » (12,4 px/m) ; flanc gauche :
même flanc en miroir (vue trois-quarts avant : même colonne de fenêtres et de balcons) ; arrière : mur mitoyen aveugle."""
import math
S = 27.4; X = lambda px: (px - 672) / S; Zf = lambda py: (658 - py) / S
W = X(921); H = Zf(43); ZT = H - 0.6; RC = 0.9
SS = 12.43; Us = lambda px: (px - 376) / SS; Zs = lambda py: (1050 - py) / SS    # flanc (élévation de côté)
D = Us(877)
TEXTURES = dict(avant=dict(rect=(672, 43, 921, 658), l=W, h=H),
                cote=dict(rect=(376, 771, 877, 1050), l=D, h=H, px_m=40),
                cote_m=dict(rect=(376, 771, 877, 1050), l=D, h=H, px_m=40, u_noeuds=[(1, 0), (0, 1)]),
                mur=dict(rect=(733, 880, 757, 930), l=2.0, h=4.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             cote_g=dict(tex='cote_m', o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.0, z0=0, z1=4.0))
ARC = [(RC - RC * math.cos(math.radians(a)), RC - RC * math.sin(math.radians(a))) for a in range(0, 91, 6)]   # (0,RC) -> (RC,0)
MURS = [dict(sol=[(RC, 0), (W, 0), (W, D), (0, D)] + ARC[:-1], z0=0, z1=H,
             plans=['avant', 'cote', 'arriere', 'cote_g'] + ['avant'] * (len(ARC) - 1), toit=dict(z=ZT))]
COULEURS = dict(toit=(0.55, 0.53, 0.5), metal=(0.08, 0.09, 0.09), vert=(0.25, 0.55, 0.52))
# avant : vitrines en creux dans le soubassement de pierre
RA = [(X(728), Zf(652), X(805), Zf(579), -0.35), (X(831), Zf(652), X(902), Zf(579), -0.35), (X(672), 0, W, Zf(540), 0.08),
      (X(728), Zf(652), X(805), Zf(579), -0.35), (X(831), Zf(652), X(902), Zf(579), -0.35)]
RELIEFS = dict(avant=RA)
# flanc : colonne de loggias (garde-corps verts) près de l'avant
LOGF = [(786, 815), (823, 855), (863, 894), (902.5, 934), (942, 973), (982, 1011)]
RELIEFS['cote'] = [(Us(463), Zs(yb), Us(500), Zs(yt), -1.2) for (yt, yb) in LOGF]
RELIEFS['cote_g'] = [(D - Us(500), Zs(yb), D - Us(463), Zs(yt), -1.2) for (yt, yb) in LOGF]
# balcons arrondis de la façade : chemin du flanc gauche (arc de l'angle) jusqu'au bout droit de la pile de balcons
XB = X(813)
def chemin_balcon(r=RC):
    arc = [(r - r * math.cos(math.radians(a)), r - r * math.sin(math.radians(a))) for a in range(0, 91, 6)]
    return [(0, r + 0.9)] + arc + [(XB - 0.5, 0)]
CB = chemin_balcon()
ZB = [Zf(131.8), Zf(214), Zf(296.5), Zf(381.8), Zf(470)]           # dessus des balcons à garde-corps
DALLES = [dict(chemin=CB, z=z, ep=0.75, saillie=1.4, plan='avant', gc=dict(h=1.0, style='barreaux')) for z in ZB]
DALLES += [dict(chemin=CB, z=Zf(492), ep=1.4, saillie=1.4, plan='avant'),            # balcon plein du 1er
           dict(chemin=CB, z=Zf(50), ep=0.7, saillie=1.4, plan='avant')]             # casquette arrondie du haut
GARDE_CORPS = ([dict(chemin=[(W + 0.05, Us(464)), (W + 0.05, Us(499))], z=Zs(yb), h=1.0, style='tubes') for (yt, yb) in LOGF] +
               [dict(chemin=[(-0.05, Us(499)), (-0.05, Us(464))], z=Zs(yb), h=1.0, style='tubes') for (yt, yb) in LOGF])
yS = lambda px: Us(px)
OBJETS = [('boite', 1.2, yS(470), W - 2.4, yS(540) - yS(470), ZT, 1.6), ('boite', 2.0, yS(668), 4.0, yS(715) - yS(668), ZT, 1.9),
          ('boite', 3.0, yS(760), 3.0, yS(790) - yS(760), ZT, 2.0), ('boite', 1.5, yS(800), 5.0, yS(838) - yS(800), ZT, 0.7),
          ('parabole', 4.2, yS(775), ZT + 2.0, 90), ('antenne', 6.0, 3.0, ZT, 3.0)]

# ---- vraies fenêtres
HEROS = 'd'
BEIGE = (0.78, 0.74, 0.66)
def fa(x0, y0, x1, y1, v=0.0): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0), etat='roulant' if v else 'vitre', volet=v, c_volet=BEIGE)
RB = [(81.8, 131.8), (164, 214), (243.5, 296.5), (326, 379), (411, 461)]
FA = [fa(696, a, 772, b) for (a, b) in RB] + [fa(713, 499, 752, 529)]
FA += [fa(863.5, 87.6, 906, 131.8), fa(863.5, 170, 906, 214), fa(863.5, 252, 906, 293.5, 0.85), fa(863.5, 334.7, 906, 378.8),
       fa(863.5, 420, 906, 461), fa(863.5, 502, 906, 530.6)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.25, cadre=(0.92, 0.91, 0.88)))
# flanc droit : baies relevées à la main sur la texture redressée 'cote' (1612 x 897 px) ; état des volets d'après la photo
_uc = lambda x: x / 1612 * D; _zc = lambda y: (1 - y / 897) * H
_RG = [(60, 132), (185, 258), (318, 388), (448, 517), (575, 640), (700, 765)]
_CL = [(143, 232), (500, 567), (665, 746), (862, 942), (1067, 1143), (1240, 1276)]
_VOL = {(0, 2): 0.55, (4, 2): 0.5, (5, 2): 0.4, (5, 3): 0.35, (2, 4): 0.7, (4, 4): 0.3, (5, 4): 0.45, (2, 0): 0.6}
FC = []
for i, (y0, y1) in enumerate(_RG):
    for j, (a, b) in enumerate(_CL):
        v = _VOL.get((i, j), 0.0)
        FC.append(dict(u0=_uc(a), u1=_uc(b), z0=_zc(y1), z1=_zc(y0), etat='roulant' if v else 'vitre', volet=v, c_volet=BEIGE))
    FC.append(dict(u0=_uc(300), u1=_uc(372), z0=_zc(y1 + 12), z1=_zc(y0 + 4)))          # porte-fenêtre de la loggia
FC += [dict(u0=_uc(a), u1=_uc(b), z0=_zc(845), z1=_zc(818)) for (a, b) in ((668, 724), (790, 808), (873, 928), (1108, 1140), (1427, 1484))]
OUVERTURES['cote'] = dict(auto=False, ajouter=FC, profondeur=0.25, cadre=(0.92, 0.91, 0.88))
# flanc gauche (miroir) : mêmes baies, fenêtres légères (baie en creux + vitre + appui) pour tenir le budget de triangles
FG = [dict(o, u0=D - o['u1'], u1=D - o['u0']) for o in FC]
RELIEFS['cote_g'] += [(o['u0'], o['z0'], o['u1'], o['z1'], -0.22) for o in FG]
def EXTRA(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']
    for o in FG:          # plan 'cote_g' : x = 0, y = D - u, normale -x
        ya, yb = D - o['u0'], D - o['u1']
        face([(-0.0 + 0.2, ya, o['z0']), (0.2, yb, o['z0']), (0.2, yb, o['z1']), (0.2, ya, o['z1'])], 'verre', None, np.array([-1, 0, 0.0]))
        ba((-0.05, ya + 0.05), (-0.05, yb - 0.05), o['z0'] - 0.06, o['z0'], 0.14, 'beton')
        if o.get('volet', 0) > 0:
            face([(0.15, ya, o['z1'] - o['volet'] * (o['z1'] - o['z0'])), (0.15, yb, o['z1'] - o['volet'] * (o['z1'] - o['z0'])), (0.15, yb, o['z1']), (0.15, ya, o['z1'])],
                 'volet_clair', None, np.array([-1, 0, 0.0]))
        ym = (ya + yb) / 2; ba((0.17, ym - 0.025), (0.17, ym + 0.025), o['z0'], o['z1'], 0.04, 'blanc')
COULEURS['volet_clair'] = BEIGE
# (passe 2) garde-corps en FER FORGÉ de la façade : motif pris sur le zoom « Balcony detail » de la planche, redressé et
# découpé (tools : textures/boulevard_jaune/fer_forge.png, alpha = fer), posé sur un plan qui suit l'arc du balcon
# (répétition tous les 2,6 m) + main courante ; remplace les barreaux génériques
for _d in DALLES: _d.pop('gc', None)
FF_PAS = 2.6
_EXTRA_FF = EXTRA
def EXTRA(k):
    _EXTRA_FF(k)
    import bpy
    np = k['np']; face = k['face']
    if 'fer_forge' not in k['NOMS']:
        mt = bpy.data.materials.new('fer_forge'); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes['Principled BSDF']
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(k['TEX'] + 'fer_forge.png')
        nt.links.new(t.outputs['Color'], b.inputs['Base Color']); rd = nt.nodes.new('ShaderNodeMath'); rd.operation = 'ROUND'; nt.links.new(t.outputs['Alpha'], rd.inputs[0]); nt.links.new(rd.outputs[0], b.inputs['Alpha'])   # (arrondi = découpe nette, glTF alphaMode MASK)
        b.inputs['Roughness'].default_value = 0.6; b.inputs['Metallic'].default_value = 0.5
        mt.use_backface_culling = False
        for at, v in (('blend_method', 'CLIP'), ('surface_render_method', 'DITHERED')):
            try: setattr(mt, at, v)
            except Exception: pass
        k['NOMS'].append('fer_forge'); k['MATS'].append(mt)
    for z in ZB:
        I = k['decaler'](CB, 1.4 - 0.05, ferme=False); I = [np.array(p, float) for p in I]
        s = 0.0
        for a, b_ in zip(I, I[1:]):
            L = float(np.linalg.norm(b_ - a))
            if L < 1e-4: continue
            e = (b_ - a) / L; n = np.array([e[1], -e[0], 0.0])
            face([(*a, z), (*b_, z), (*b_, z + 1.0), (*a, z + 1.0)], 'fer_forge', [(s / FF_PAS, 0), ((s + L) / FF_PAS, 0), ((s + L) / FF_PAS, 1), (s / FF_PAS, 1)], n)
            q0, q1 = a + n[:2] * 0.03, b_ + n[:2] * 0.03; r0, r1 = a - n[:2] * 0.03, b_ - n[:2] * 0.03   # main courante plate (budget)
            face([(*r0, z + 1.02), (*r1, z + 1.02), (*q1, z + 1.02), (*q0, z + 1.02)], 'metal', None, np.array([0, 0, 1.0])); s += L
# (passe 2) flanc gauche : la vue trois-quarts avant montre, depuis l'avant, la colonne de fenêtres puis la colonne de
# loggias, comme le flanc droit en miroir -> mêmes baies, mais maintenant en MENUISERIES complètes (budget libéré par
# les garde-corps en fer forgé)
RELIEFS['cote_g'] = [r for r in RELIEFS['cote_g'] if r[4] != -0.22]
OUVERTURES['cote_g'] = dict(auto=False, ajouter=[dict(o) for o in FG], profondeur=0.25, cadre=(0.92, 0.91, 0.88))
FG = []
