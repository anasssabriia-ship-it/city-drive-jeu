"""Immeuble « Pluriel » (planche assets/bourgonne/planches/pluriel.png, découpée et agrandie x 1,9 : vues petites et floues) :
long immeuble beige R+6 sur rez-de-chaussée commercial (rideaux métalliques, enseignes), corps central plus haut et en
avancée avec l'enseigne « Pluriel » (lettres sur la façade et bandeau noir au-dessus de la boutique), ailes gauche et
droite à travées de fenêtres et colonnes de balcons en saillie ; angle avant gauche arrondi (vue aérienne) ; pignons
aveugles ; façade arrière à 4 étages de fenêtres et une colonne de balcons.
Façade : grande vue (la seule nette), redressée en trois morceaux (aile gauche et aile droite en quad, corps central en
rect) ; pignons : vues « Côté gauche / Côté droit » ; arrière : vue « Façade arrière » (répétée deux fois sur la longueur).
Palmiers devant la façade : retouches (couronnes recopiées deux étages plus haut, troncs recopiés à côté)."""
import math
WL, WC, WR = 19.0, 6.5, 16.5; W = WL + WC + WR; D = 13.0; AV = 0.8
SC = 26.7; ZfC = lambda py: (640 - py) / SC          # corps central (rect 512..682 de la grande vue)
HC = ZfC(50); H = 21.0; ZG = ZfC(540); ZT = H - 0.6; RA = 3.0
HEROS = 'd'
RETOUCHES = []
TEXTURES = dict(gauche_av=dict(quad=((30, 342), (510, 85), (510, 640), (30, 622)), l=WL, h=H),
                centre=dict(rect=(512, 50, 682, 640), l=WC, h=HC),
                droite_av=dict(quad=((682, 55), (1050, 228), (1050, 612), (682, 640)), l=WR, h=H),
                cote_g=dict(rect=(459, 694, 571, 882), l=D, h=H),
                cote_d=dict(rect=(698, 694, 800, 882), l=D, h=H),
                arriere=dict(rect=(845, 705, 1093, 882), l=W, h=H,          # (haut de la vue coupé sous la ligne de toit : plus de ciel)
                             # (affinage) pas de répétition de toute la façade arrière : vue entière (21 m) puis trois fois
                             # la travée courante de droite (14,7..21 m : fenêtre double + simple) et la travée de bord
                             u_noeuds=[(0, 0), (1, 0.5), (0.7, 0.5001), (1, 27.3 / 42), (0.7, 27.3 / 42 + 1e-4), (1, 33.6 / 42),
                                       (0.7, 33.6 / 42 + 1e-4), (1, 39.9 / 42), (0, 39.9 / 42 + 1e-4), (0.1, 1)]),
                mur=dict(rect=(480, 715, 560, 790), l=5.0, h=5.0))
PLANS = dict(gauche_av=dict(o=(0, 0), d=(1, 0), l=WL, z0=0, z1=H),
             centre=dict(o=(WL, -AV), d=(1, 0), l=WC, z0=0, z1=HC),
             droite_av=dict(o=(WL + WC, 0), d=(1, 0), l=WR, z0=0, z1=H),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             cote_d=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H))
ARC = [(RA - RA * math.cos(math.radians(90 * i / 14)), RA - RA * math.sin(math.radians(90 * i / 14))) for i in range(15)]   # (0,RA) -> (RA,0)
MURS = [dict(sol=ARC[-1:] + [(WL, 0), (WL, D), (0, D)] + ARC[:-1], z0=0, z1=H, plans=['gauche_av', None, 'arriere', 'cote_g'] + ['gauche_av'] * 14, toit=dict(z=ZT)),
        dict(sol=[(WL, -AV), (WL + WC, -AV), (WL + WC, D), (WL, D)], z0=0, z1=HC, plans=['centre', None, 'arriere', None], toit=dict(z=HC - 0.6)),
        dict(sol=[(WL + WC, 0), (W, 0), (W, D), (WL + WC, D)], z0=0, z1=H, plans=['droite_av', 'cote_d', 'arriere', None], toit=dict(z=ZT))]
COULEURS = dict(toit=(0.6, 0.57, 0.53))
OBJETS = [('boite', 8.0, 5.0, 4.0, 3.0, ZT, 2.2), ('boite', 21.5, 4.0, 3.0, 3.0, HC - 0.6, 2.0), ('boite', 31.0, 6.0, 3.5, 3.0, ZT, 2.0),
          ('boite', 36.0, 7.0, 3.0, 3.0, ZT, 1.6, 'blanc'), ('parabole', 40.0, 2.0, ZT, 180), ('parabole', 12.0, 2.5, ZT, 170)]

# ---- fenêtres (px des textures redressées, 32 px/m ; pas d'étage = 100 px) : baies relevées colonne par colonne
zt = lambda y: H * (1 - y / 672)
def col(x0, x1, tops, h, n=5, pas=100): return [(x0 / 32, zt(t + k * pas + h), x1 / 32, zt(t + k * pas)) for t in tops for k in range(n)]
FG = (col(5, 22, [45], 45) + col(40, 70, [45], 45) + col(80, 100, [45], 45) + col(140, 165, [45], 45) + col(180, 205, [45], 45) + col(225, 245, [45], 45)
      + col(250, 275, [45], 45) + col(360, 400, [20], 40) + col(420, 465, [20], 40) + col(495, 530, [20], 40)
      + col(303, 340, [30], 68) + col(575, 602, [30], 68))
FD = (col(40, 66, [50], 37) + col(140, 190, [20], 43) + col(288, 298, [37], 45) + col(325, 353, [40], 46)
      + col(400, 420, [50], 47) + col(435, 443, [73], 50) + col(485, 505, [50], 40))
LOGG = col(213, 280, [23], 52)                                     # loggias de l'aile droite (creux + garde-corps)
zc = lambda y: HC * (1 - y / 707)
FC = [(a / 32, zc(b1), b / 32, zc(b0)) for (a, b) in ((30, 80), (110, 170)) for (b0, b1) in ((60, 105), (150, 205), (245, 300), (340, 400), (440, 495))]
BEIGE = (0.86, 0.83, 0.76)
OUVERTURES = dict(centre=dict(auto=False, ajouter=[dict(u0=a, z0=b, u1=c, z1=d, etat='roulant', volet=0.35, c_volet=BEIGE) for (a, b, c, d) in FC],
                              cadre=(0.9, 0.9, 0.88), profondeur=0.2))
# balcons en saillie (colonnes de balcons des deux ailes) : dalle + garde-corps
DALLES = []
for (pl, x0, x1, ys) in (('gauche_av', 285, 345, (100, 200, 300, 400, 495)), ('gauche_av', 548, 608, (100, 200, 300, 400, 495)),
                         ('droite_av', 30, 115, (87, 187, 283, 380, 475)), ('droite_av', 475, 528, (87, 187, 283, 380, 475))):
    ox = PLANS[pl]['o'][0]
    for y in ys: DALLES.append(dict(chemin=[(ox + x0 / 32, 0), (ox + x1 / 32, 0)], z=zt(y), ep=0.2, saillie=1.1, plan=pl, gc=dict(h=1.0)))
# budget < 25 000 triangles : fenêtres des ailes et de l'arrière « légères » AUX VRAIES POSITIONS (baie creusée, photo de la
# fenêtre et de son volet au fond, appui) ; menuiseries complètes au corps central
import json as _js, os as _os
_f = 'C:/dev/game/assets/bourgonne/textures/pluriel/arriere.ouv.json'
FR = [(o['u0'] * W, o['v0'] * H, o['u1'] * W, o['v1'] * H) for o in _js.load(open(_f)) if o['v1'] < 0.9 and o['v0'] > 0.15] if _os.path.exists(_f) else []
FR += [(a + 39.9, b, c + 39.9, d) for (a, b, c, d) in FR if c < 2.2]        # travée de bord recopiée au bout
ry = lambda y: ((y * 190 / 672 + 692) - 705) * 672 / 177     # px de l'ancienne texture arrière -> nouvelle
FRB = [(a / 32 + k * W / 2, zt(ry(t + 70)), b / 32 + k * W / 2, zt(ry(t))) for (a, b) in ((110, 170),) for t in (110, 215, 320, 425) for k in (0,)]
FR += FRB
for k in (0,):                                                      # colonne de balcons de la façade arrière (vue arrière)
    for y in (180, 285, 390, 495): DALLES.append(dict(chemin=[(W - 95 / 32 - k * W / 2, D), (W - 185 / 32 - k * W / 2, D)], z=zt(ry(y)), ep=0.2, saillie=1.0, plan='arriere', gc=dict(h=1.0)))
# (affinage) aile droite (côté de la vue principale) : menuiseries complètes, volets roulants clairs à mi-hauteur comme la photo
OUVERTURES['droite_av'] = dict(auto=False, ajouter=[dict(u0=a, z0=b, u1=c, z1=d, etat='roulant', volet=0.35, c_volet=BEIGE) for (a, b, c, d) in FD],
                               cadre=(0.9, 0.9, 0.88), profondeur=0.2, appui=False)
LEGERES = dict(gauche_av=FG, arriere=FR)
RELIEFS = {pl: [(a, b, c, d, -0.2) for (a, b, c, d) in L] for pl, L in LEGERES.items()}
RELIEFS.setdefault('droite_av', []).extend([(a, b, c, d, -1.0) for (a, b, c, d) in LOGG])
def EXTRA(k):
    np = k['np']; ba = k['boite_axe']
    for pl, L_ in LEGERES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for (u0, z0, u1, z1) in L_:
            ba(o + d * (u0 - 0.05) + n * 0.05, o + d * (u1 + 0.05) + n * 0.05, z0 - 0.06, z0, 0.12, 'beton')
    ox = k['PLANS']['droite_av']['o'][0]
    for (u0, z0, u1, z1) in LOGG: k['garde_corps']([(ox + u0 + 0.05, -0.04), (ox + u1 - 0.05, -0.04)], z0, 1.0, 'tubes')

# ---- palmiers devant la façade : retouches faites sur les textures REDRESSÉES (dans la grande vue en perspective, une zone
# recopiée d'un étage voisin ne tombe pas dans l'alignement). Après prep.py :  python tools/zerktouni/fiches/pluriel.py
# (x0, y0, x1, y1, dx, dy) en px de la texture redressée : la zone source est recopiée décalée de (dx, dy) ; pas d'étage = 100 px
RETOUCHES_TEX = dict(
    gauche_av=[(55, 250, 80, 672, -25, 0), (100, 60, 200, 195, -100, 0), (0, 95, 100, 195, 0, 100),
               (105, 0, 245, 195, 0, 200), (185, 395, 215, 672, -30, 0),
               (310, 50, 455, 225, 0, 200), (392, 425, 424, 672, -32, 0),
               (100, 0, 200, 530, -100, 0)],
    droite_av=[(70, 40, 285, 230, 0, 200), (178, 430, 208, 672, -30, 0),
               (325, 145, 485, 305, 0, 200), (422, 505, 452, 672, -30, 0)])
if __name__ == '__main__':
    import numpy as _np
    from PIL import Image as _Im
    for _n, _L in RETOUCHES_TEX.items():
        _f = 'C:/dev/game/assets/bourgonne/textures/pluriel/%s.jpg' % _n; _A = _np.asarray(_Im.open(_f)).copy(); _h, _w = _A.shape[:2]
        for (x0, y0, x1, y1, dx, dy) in _L:
            y1b = min(y1, _h - dy) if dy > 0 else y1
            # (affinage) collage fondu sur 8 px aux bords intérieurs de l'image (moins de raccords visibles)
            src = _A[y0:y1b, x0:x1].astype(float); dst = _A[y0 + dy:y1b + dy, x0 + dx:x1 + dx].astype(float); hh, ww = src.shape[:2]
            yy, xx = _np.mgrid[0:hh, 0:ww]; f = 8.0
            dd = _np.minimum.reduce([xx + 1 if x0 + dx > 0 else _np.full_like(xx, 99), ww - xx if x1 + dx < _w else _np.full_like(xx, 99),
                                     yy + 1 if y0 + dy > 0 else _np.full_like(yy, 99), hh - yy if y1b + dy < _h else _np.full_like(yy, 99)])
            al = _np.clip(dd / f, 0, 1)[..., None]
            _A[y0 + dy:y1b + dy, x0 + dx:x1 + dx] = (src * al + dst * (1 - al)).astype(_np.uint8)
        _Im.fromarray(_A).save(_f, quality=92); print('RETOUCHE', _n, len(_L))
