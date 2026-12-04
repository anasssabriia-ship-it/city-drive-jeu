"""Rangée de 4 immeubles mitoyens de couleurs différentes (planche assets/bourgonne/planches/quatre_couleurs.png, découpée
et agrandie x 1,9 : vues petites et floues) — un seul glb, corps séparés par leurs hauteurs et leurs couleurs :
B1 blanc (R+4, fenêtres à persiennes brunes, auvents de fenêtre), B2 jaune (R+4, fenêtres doubles à persiennes à gauche,
fenêtres vitrées à droite), B3 blanc plus haut (R+5 + étage en retrait), B4 rose (R+4, fenêtres en bande entre bandeaux
filants à gauche, colonne de fenêtres à droite) ; rez-de-chaussée commercial : rideaux métalliques, enseignes, stores.
Façade : élévation « Façade principale » (26,7 px/m) ; pignon gauche : vue « Côté gauche » ; arrière : vue « Arrière »
découpée par corps ; pignon droit : aucune vue -> mur aveugle (texture de mur) et petites fenêtres.
Arbres devant la façade : retouches (couronnes recopiées un étage plus haut, troncs recopiés à côté)."""
S = 26.7; X = lambda px: (px - 100) / S; Zf = lambda py: (590 - py) / S
W = X(834); D = 14.0
X1, X2, X3 = X(228), X(474), X(593)                    # limites entre les corps
XH = X(443)                                            # étage en retrait de B3 (déborde sur B2)
H1, H2, H3, H4, H3U = Zf(132), Zf(148), Zf(103), Zf(130), Zf(51)
HEROS = 'd'
RETOUCHES = []          # (affinage) arbres retirés sur la texture redressée, collages fondus : voir RETOUCHES_TEX en fin de fiche
TEXTURES = dict(avant=dict(rect=(100, 51, 834, 590), l=W, h=H3U),
                cote_g=dict(rect=(107, 690, 270, 852), l=D, h=H1, u_noeuds=[(1, 0), (0, 1)]),
                arr4=dict(rect=(712, 712, 835, 852), l=W - X3, h=H4),
                arr3=dict(rect=(835, 668, 958, 852), l=X3 - X2, h=H3),
                arr2=dict(rect=(958, 700, 1035, 852), l=X2 - X1, h=H2),
                mur=dict(rect=(400, 710, 455, 840), l=6.0, h=14.0),         # mur mitoyen (pignon de la vue « Côté droit »)
                pignon=dict(rect=(395, 700, 457, 852), l=D, h=H4))
def tuile(o, d, z0=0.0): return dict(tex='mur', o=o, d=d, l=6.0, z0=z0, z1=z0 + 14.0)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H3U),
             avant_h=dict(tex='avant', o=(0, 1.5), d=(1, 0), l=W, z0=0, z1=H3U),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H1),
             arr4=dict(o=(W, D), d=(-1, 0), l=W - X3, z0=0, z1=H4),
             arr3=dict(o=(X3, D), d=(-1, 0), l=X3 - X2, z0=0, z1=H3),
             arr2=dict(o=(X2, D), d=(-1, 0), l=X2 - X1, z0=0, z1=H2),
             m_ar1=tuile((X1, D), (-1, 0)), m_d=dict(tex='pignon', o=(W, 0), d=(0, 1), l=D, z0=0, z1=H4), m_c=tuile((0, 0), (0, 1)), m_c2=tuile((0, D), (0, -1)))
def boite(x0, x1, z0, z1, plans, y0=0.0, y1=D, toit=True):
    return dict(sol=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0=z0, z1=z1, plans=plans, toit=dict(z=z1 - 0.6) if toit else None)
# murs mitoyens qui dépassent (corps plus haut que son voisin) : tuiles de mur
MURS = [boite(0, X1, 0, H1, ['avant', 'm_c2', 'm_ar1', 'cote_g']),
        boite(X1, X2, 0, H2, ['avant', 'm_c', 'arr2', 'm_c2']),
        boite(X2, X3, 0, H3, ['avant', 'm_c', 'arr3', 'm_c2']),
        boite(X3, W, 0, H4, ['avant', 'm_d', 'arr4', 'm_c2']),
        boite(XH, X3, H2, H3U, ['avant_h', 'm_c', 'm_c2', 'm_c2'], y0=1.5, y1=D - 1.0)]
COULEURS = dict(toit=(0.55, 0.36, 0.3), toile=(0.75, 0.33, 0.22))
# bandeaux et petits auvents de fenêtre (B1, B3), bandeaux filants de B4
DALLES = [dict(chemin=[(X(115), 0), (X(212), 0)], z=Zf(y), ep=0.1, saillie=0.35, plan='avant') for y in (150, 229, 308, 393)]
DALLES += [dict(chemin=[(X(498), 0), (X(540), 0)], z=Zf(y), ep=0.08, saillie=0.3, plan='avant') for y in (147, 226, 311, 396)]
DALLES += [dict(chemin=[(X3 + 0.05, 0), (X(747), 0)], z=Zf(y), ep=0.15, saillie=0.25, plan='avant') for y in (163, 203, 240, 282, 320, 362, 400, 441)]
AUVENTS = [dict(plan='avant', u0=X(100), u1=X(207), zh=Zf(493), zb=Zf(517), saillie=1.0, joue=0.2),
           dict(plan='avant', u0=X(324), u1=X(406), zh=Zf(508), zb=Zf(524), saillie=0.8, joue=0.15),
           dict(plan='avant', u0=X(604), u1=X(676), zh=Zf(493), zb=Zf(515), saillie=1.0, joue=0.2),
           dict(plan='avant', u0=X(745), u1=X(819), zh=Zf(490), zb=Zf(508), saillie=0.9, joue=0.15)]
OBJETS = [('parabole', X(330), 3.0, H2 - 0.6, 180), ('parabole', X(380), 3.0, H2 - 0.6, 175), ('parabole', X(250), 4.0, H2 - 0.6, 190),
          ('parabole', X(620), 2.5, H4 - 0.6, 180), ('parabole', X(690), 2.5, H4 - 0.6, 185), ('parabole', X(745), 2.5, H4 - 0.6, 170),
          ('parabole', X(500), 3.0, H3U - 0.6, 180), ('boite', X(150), 4.0, 2.5, 2.5, H1 - 0.6, 1.2),
          ('boite', X(560), 5.0, 2.0, 2.0, H3U - 0.6, 1.0, 'blanc'), ('boite', X(700), 6.0, 2.4, 2.4, H4 - 0.6, 2.2)]

# ---- fenêtres (px de la planche, élévation de face)
BRUN = (0.42, 0.2, 0.13); GRIS = (0.25, 0.27, 0.3)
def fa(x0, y0, x1, y1, et='vitre', v=0.0, c=BRUN): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0), etat=et, volet=v, c_volet=c)
FA = [fa(127, a, 196, b, 'volets') for (a, b) in ((153, 190), (232, 267), (311, 349), (398, 434))]                      # B1
FA += [fa(x0, a, x1, b, 'volets') for (x0, x1) in ((239, 296), (306, 368)) for (a, b) in ((194, 231), (275, 319), (362, 408))]   # B2
FA += [fa(389, a, 418, b) for (a, b) in ((197, 236), (283, 330))] + [fa(435, a, 464, b) for (a, b) in ((197, 236), (283, 330))]
FA += [fa(389, a, 418, b) for (a, b) in ((375, 415), (465, 498))] + [fa(435, a, 464, b) for (a, b) in ((375, 415), (465, 498))]
FA += [fa(265, 461, 297, 482), fa(332, 461, 364, 482)]
FA += [fa(503, a, 535, b) for (a, b) in ((150, 198), (230, 282), (314, 356), (398, 443))]                              # B3
FA += [fa(547, a, 583, b) for (a, b) in ((152, 186), (235, 271), (316, 354), (400, 437))]
FA += [fa(618, a, 740, b, 'roulant', 0.3, (0.55, 0.42, 0.33)) for (a, b) in ((169, 198), (245, 277), (328, 358), (408, 437))]   # B4
FA += [fa(774, a, 818, b, 'volets') for (a, b) in ((179, 209), (253, 286), (329, 364), (408, 443))]
FA += [fa(x0, 523, x1, 588, 'roulant', 1.0, GRIS) for (x0, x1) in ((110, 200), (240, 318), (337, 420), (490, 570), (602, 670), (750, 818))]   # rideaux
FH = [fa(474, 82, 503, 102), fa(521, 82, 580, 102)]                                                                     # étage en retrait
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.2, cadre=(0.9, 0.9, 0.88)),
                  avant_h=dict(auto=False, ajouter=FH, profondeur=0.2, cadre=(0.9, 0.9, 0.88)))

# arrière et pignon gauche (vues floues) : fenêtres « légères » aux vraies positions (baie creusée, photo au fond, appui)
import json as _js, os as _os
def _auto(tx, L, Hh, garder=lambda o: True):
    f = 'C:/dev/game/assets/bourgonne/textures/quatre_couleurs/%s.ouv.json' % tx
    return [(o['u0'] * L, o['v0'] * Hh, o['u1'] * L, o['v1'] * Hh) for o in _js.load(open(f)) if garder(o)] if _os.path.exists(f) else []
pt = lambda x, L, w: x / w * L
LEGERES = dict(arr3=_auto('arr3', X3 - X2, H3, lambda o: o['u1'] < 0.72),
               arr2=[(pt(5, X2 - X1, 294), H2 * (1 - b / 529), pt(27, X2 - X1, 294), H2 * (1 - a / 529)) for (a, b) in ((120, 180), (255, 310), (395, 455))],
               cote_g=[(pt(448 - 245, D, 448), H1 * (1 - 125 / 548), pt(448 - 210, D, 448), H1 * (1 - 70 / 548))],
               m_d=[(u, z, u + 0.8, z + 1.1) for u in (3.0, 9.5) for z in (5.0, 8.0, 11.0, 14.0)])
RELIEFS = {pl: [(a, b, c, d, -0.2) for (a, b, c, d) in L] for pl, L in LEGERES.items()}
def EXTRA(k):
    np = k['np']; ba = k['boite_axe']; face = k['face']
    for pl, L_ in LEGERES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for (u0, z0, u1, z1) in L_:
            ba(o + d * (u0 - 0.05) + n * 0.05, o + d * (u1 + 0.05) + n * 0.05, z0 - 0.06, z0, 0.12, 'beton')
            if pl.startswith('m_'):
                A = o + d * u0 - n * 0.19; B = o + d * u1 - n * 0.19
                face([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], 'verre', None, np.array([n[0], n[1], 0]))

# ---- passe d'affinage (2026-11-27) : arbres devant la façade retirés sur la texture REDRESSÉE avec des collages fondus
# (8 px) ; devant B2 on recopie la fenêtre voisine du MÊME étage (pas l'étage du dessus) pour éviter la répétition.
# Après prep.py :  python tools/zerktouni/fiches/quatre_couleurs.py   (coordonnées en px de la planche, converties)
RETOUCHES_TEX = [(368, 295, 485, 375, 0, 85), (368, 380, 485, 420, 0, 80),               # arbre devant B2 droite / B3
                 (295, 400, 375, 505, -67, 0),                                             # arbre devant B2 gauche : fenêtre voisine
                 (190, 328, 228, 408, 0, 80), (190, 408, 228, 425, 0, 80),                 # bord de B1
                 (655, 297, 775, 375, 0, 78), (655, 375, 775, 427, 0, 78),                 # arbre devant B4
                 (258, 495, 268, 595, -12, 0), (437, 500, 448, 595, -12, 0), (721, 505, 735, 595, -15, 0)]   # troncs
if __name__ == '__main__':
    import numpy as _np
    from PIL import Image as _Im
    _f = 'C:/dev/game/assets/bourgonne/textures/quatre_couleurs/avant.jpg'; _A = _np.asarray(_Im.open(_f)).copy(); _h, _w = _A.shape[:2]
    kx, ky = _w / 734.0, _h / 539.0
    for (x0, y0, x1, y1, dx, dy) in RETOUCHES_TEX:
        X0, X1, Y0, Y1 = int(round((x0 - 100) * kx)), int(round((x1 - 100) * kx)), int(round((y0 - 51) * ky)), int(round((y1 - 51) * ky))
        DX, DY = int(round(dx * kx)), int(round(dy * ky))
        X0, Y0, X1, Y1 = max(0, X0 - 8, -DX), max(0, Y0 - 8, -DY), min(_w, X1 + 8, _w - DX), Y1 + 8   # marge = largeur du fondu
        Y1 = min(Y1, _h - DY, _h)
        src = _A[Y0:Y1, X0:X1].astype(float); dst = _A[Y0 + DY:Y1 + DY, X0 + DX:X1 + DX].astype(float); hh, ww = src.shape[:2]
        yy, xx = _np.mgrid[0:hh, 0:ww]
        dd = _np.minimum.reduce([xx + 1, ww - xx, yy + 1, hh - yy if Y1 + DY < _h else _np.full_like(yy, 99)])
        al = _np.clip(dd / 8.0, 0, 1)[..., None]
        _A[Y0 + DY:Y1 + DY, X0 + DX:X1 + DX] = (src * al + dst * (1 - al)).astype(_np.uint8)
    _Im.fromarray(_A).save(_f, quality=92); print('RETOUCHE avant', len(RETOUCHES_TEX))
