"""Immeuble crème à balcons (planche assets/bourgonne/planches/creme_balcons.png, vues petites et floues : l'élévation
« Façade principale » fait foi) : R+4, tour centrale plus haute (attique à frise de petites arcades, corniche), deux travées
de balcons filants à garde-corps (celle de droite tourne l'angle sur le flanc droit), aile gauche à fenêtres et terrasse ;
rez-de-chaussée de boutiques à rideaux métalliques et enseignes (gardées, photo).
Mesures : « Façade principale » (28,3 px/m) ; flancs : « Côté gauche » / « Côté droit » ; arrière : « Arrière » ; toit :
« Vue aérienne » (terrasse rouge)."""
S = 28.3; X = lambda px: (px - 112) / S; Zf = lambda py: (607 - py) / S
W = X(745); D = 14.0; H1 = Zf(117); HT = Zf(32); ZB = Zf(477)
XL, XC, XD, XR = X(262), X(380), X(600), X(610)        # fin aile gauche, début / fin tour centrale, début travée droite
DT = 9.0                                                 # profondeur de l'attique de la tour
HEROS = 'd'
TEXTURES = dict(avant=dict(rect=(112, 32, 745, 607), l=W, h=HT),
                gauche=dict(quad=((158, 705), (272, 735), (272, 930), (158, 926)), l=D, h=H1),
                droite=dict(quad=((555, 690), (647, 735), (647, 930), (555, 935)), l=D, h=H1),
                arriere=dict(rect=(742, 734, 1007, 934), l=W, h=H1),
                mur=dict(rect=(200, 790, 240, 830), l=2.5, h=2.5),
                toit=dict(rect=(1190, 785, 1235, 815), l=4.0, h=4.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=HT),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H1),
             droite=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H1),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H1),
             attique=dict(tex='avant', o=(0, -0.35), d=(1, 0), l=W, z0=0, z1=HT),
             m_t=dict(tex='mur', o=(XD + 0.35, 0), d=(0, 1), l=4.0, z0=0, z1=4.0))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H1, plans=['avant', 'droite', 'arriere', 'gauche'], toit=dict(z=H1 - 0.8)),
        dict(sol=[(XC, -0.35), (XD + 0.35, -0.35), (XD + 0.35, DT), (XC, DT)], z0=H1 - 0.8, z1=HT, plans=['attique', 'm_t', None, None],
             toit=dict(z=HT - 0.5))]
# tour centrale en légère saillie (pilastres d'angle) ; rideaux des boutiques en creux
RA = [(XC, ZB, XD + 0.35, H1, 0.35)]
RA += [(X(a), 0, X(b), ZB, 0.3) for (a, b) in ((112, 145), (247, 275), (385, 405), (500, 520), (597, 622), (707, 745))]   # piliers du rez-de-chaussée
RA += [(X(a), 0, X(b), Zf(535), -0.25) for (a, b) in ((145, 247), (275, 385), (405, 500), (520, 597), (622, 707))]
RELIEFS = dict(avant=RA)
YB = (203, 288, 373, 458)                                 # dessus des dalles de balcon (px)
DALLES = [dict(chemin=[(XL, 0), (XC, 0)], z=Zf(y), ep=0.22, saillie=1.25, plan='avant', gc=dict(h=1.0)) for y in YB]
DALLES += [dict(chemin=[(XR, 0), (W, 0), (W, 4.0)], z=Zf(y), ep=0.22, saillie=1.25, plan='avant', gc=dict(h=1.0)) for y in YB]
DALLES += [dict(chemin=[(XL, 0), (XC, 0)], z=Zf(115), ep=0.35, saillie=1.25, plan='avant'),
           dict(chemin=[(XR, 0), (W, 0), (W, 4.0)], z=Zf(118), ep=0.35, saillie=1.25, plan='avant'),
           dict(chemin=[(-0.01, 0), (XL, 0)], z=Zf(117), ep=0.3, saillie=0.35, plan='avant'),                    # corniche de l'aile gauche
           dict(chemin=[(XC, -0.35), (XD + 0.35, -0.35)], z=HT, ep=0.45, saillie=0.3, plan='avant'),             # corniche de la tour
           dict(chemin=[(XC, -0.35), (XD + 0.35, -0.35)], z=Zf(477), ep=0.2, saillie=0.25, plan='avant')]        # bandeau sur les boutiques
GARDE_CORPS = [dict(chemin=[(0.2, 0.3), (XC - 0.2, 0.3)], z=H1, h=0.9), dict(chemin=[(XD + 0.6, 0.3), (W - 0.2, 0.3), (W - 0.2, 5.0)], z=H1, h=1.0)]
COULEURS = dict(enduit=(0.92, 0.84, 0.72), tableau=(0.86, 0.78, 0.66), beton=(0.9, 0.84, 0.74))
OBJETS = [('clim', 'gauche', 6.2, 7.2), ('boite', 4.0, 8.0, 3.0, 3.0, H1 - 0.8, 2.4, 'beton'), ('boite', 18.5, 9.0, 2.5, 2.5, H1 - 0.8, 1.2, 'beton'),
          ('parabole', 2.0, 4.0, H1 - 0.8, 190), ('cylindre', 20.0, 11.0, 0.6, H1 - 0.8, 1.2)]

# ---- vraies fenêtres (px de la planche, élévation)
def f(x0, y0, x1, y1, v=0.0):
    o = dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0))
    if v: o.update(etat='roulant', volet=v, c_volet=(0.88, 0.82, 0.7))
    return o
FA = []
for k, (y0, y1) in enumerate(((150, 187), (232, 270), (317, 355), (402, 442))):           # tour : 2 colonnes, volets aux 2e et 4e rangs
    FA += [f(420, y0, 472, y1, 0.8 if k in (1, 3) else 0), f(520, y0, 572, y1, 0.8 if k in (1, 3) else 0)]
for k, (y0, y1) in enumerate(((160, 190), (242, 275), (327, 365), (415, 450))):           # aile gauche
    FA.append(f(147, y0, 227, y1, 0.85 if k == 2 else 0))
for (y0, y1) in ((165, 202), (250, 287), (330, 372), (415, 457)):                         # portes-fenêtres des balcons
    FA += [f(300, y0, 350, y1), f(642, y0, 697, y1)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.25, cadre=(0.9, 0.88, 0.84)),
                  # Les arcades de l'attique sont des niches décoratives, pas des baies vitrées.
                  attique=dict(auto=False, ajouter=[], profondeur=0.2, appui=False),
                  gauche=dict(auto=False, ajouter=[dict(u0=11.7, u1=13.2, z0=15.5, z1=16.9)]),
                  droite=dict(exclure=[(0, 4.5, D, 5.8)]),
                  arriere=dict(zmin=2.0, exclure=[(12.8, 13.4, 13.6, 14.6), (9.8, 3.2, 10.8, 4.8)], ajouter=[dict(u0=2.13, u1=3.97, z0=3.47, z1=5.15)]))
