"""Immeuble beige de 6 niveaux à façade légèrement concave (flèche 2 m), corniche courbe, tour d'angle à balcons à gauche
(plus haute d'1 m), encadrements de fenêtres en saillie, rez-de-chaussée vitré à auvents, corps arrière plus bas
(planche assets/bourgonne/planches/courbe_beige.png).
Pas d'élévation de face : la façade est prise sur la grande vue (presque de face, horizon au sol) en 9 tranches verticales
redressées une à une (quad : haut = ligne de corniche mesurée, bas = pied de façade y 726) ; chaque tranche habille un
segment de l'arc. Flanc gauche : élévation de côté (12,8 px/m) ; flanc droit : vue trois-quarts."""
import math
H = 21.4; HT = H + 1.0; HB = H - 1.2                 # corniche, tour d'angle, corps arrière
D = 19.5; DT = 4.45; DM = 16.3; FL = 2.0             # profondeur, tour, corps principal, flèche de la courbe
YB = 726                                             # pied de façade sur la grande vue
XS = [392, 445, 532, 612, 706, 798, 912, 1028, 1120, 1223]       # limites des tranches (px, entre les colonnes de fenêtres)
TOP = [46, 50, 64, 75, 85, 92, 96, 95, 91, 84]                  # haut de corniche à ces x (px)
ech = [(YB - t) / H for t in TOP]                               # px/m local
LS = [(XS[i + 1] - XS[i]) / ((ech[i] + ech[i + 1]) / 2) for i in range(9)]
XT = (392 - 302) / ech[0]                                       # largeur de la tour (2,9 m)
WF = sum(LS); W = XT + WF
# arc de flèche FL entre (XT, 0) et (W, 0), points placés à la longueur cumulée des tranches
R_ = (WF * WF / 4 + FL * FL) / (2 * FL); ph0 = math.asin(WF / 2 / R_); xm = XT + WF / 2
cum = [0.0]
for l in LS: cum.append(cum[-1] + l)
P = []
for c in cum:
    ph = -ph0 + 2 * ph0 * c / WF
    P.append((xm + R_ * math.sin(ph), FL - R_ + R_ * math.cos(ph)))
P[0] = (XT, 0.0); P[-1] = (W, 0.0)

TEXTURES = {}
PLANS = {}
for i in range(9):
    TEXTURES['f%d' % i] = dict(quad=((XS[i], TOP[i]), (XS[i + 1], TOP[i + 1]), (XS[i + 1], YB), (XS[i], YB)), l=LS[i], h=H, px_m=40)
    dx, dy = P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]; L = math.hypot(dx, dy)
    PLANS['f%d' % i] = dict(o=P[i], d=(dx / L, dy / L), l=L, z0=0, z1=H)
TEXTURES['tour'] = dict(quad=((302, 22), (392, 30), (392, YB), (302, YB)), l=XT, h=HT, px_m=40)
TEXTURES['cote_g'] = dict(rect=(1092, 782, 1342, 1070), l=D, h=HT)           # élévation de côté (flanc gauche)
TEXTURES['cote'] = dict(quad=((791, 797), (932, 842), (932, 1063), (791, 1070)), l=DM, h=H)
TEXTURES['cote_ar'] = dict(quad=((934, 877), (966, 880), (966, 1058), (934, 1062)), l=D - DM, h=HB)
TEXTURES['mur'] = dict(rect=(1240, 870, 1280, 960), l=3.0, h=4.0)
PLANS.update(tour=dict(o=(0, 0), d=(1, 0), l=XT, z0=0, z1=HT),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=HT),
             cote=dict(o=(W, 0), d=(0, 1), l=DM, z0=0, z1=H),
             cote_ar=dict(o=(W, DM), d=(0, 1), l=D - DM, z0=0, z1=HB),
             arriere=dict(tex='cote', o=(W, D), d=(-1, 0), l=DM, z0=0, z1=HB))
COULEURS = dict(enduit=(0.79, 0.73, 0.68), beton=(0.70, 0.64, 0.59))

SOL_M = [(XT, 0.0)] + P[1:] + [(W, DM), (0, DM), (0, DT), (XT, DT)]
MURS = [dict(sol=SOL_M, z0=0, z1=H, plans=['f%d' % i for i in range(9)] + ['cote', None, 'cote_g', None, None],
             toit=dict(z=H - 0.8)),
        dict(sol=[(0, DM), (W, DM), (W, D), (0, D)], z0=0, z1=HB, plans=[None, 'cote_ar', 'arriere', 'cote_g'], toit=dict(z=HB - 0.8)),
        dict(sol=[(0, 0), (XT, 0), (XT, DT), (0, DT)], z0=0, z1=HT, plans=['tour', 'tour', None, 'cote_g'], toit=dict(z=HT - 0.7))]


def tranche(x):
    """px de la grande vue -> (indice de tranche, u en m dans le plan de la tranche)."""
    for i in range(9):
        if XS[i] <= x <= XS[i + 1] + 1e-6: return i, (x - XS[i]) / (XS[i + 1] - XS[i]) * LS[i]
    return 8, LS[8]
zr = lambda y: H * (YB - y) / (YB - 92)              # rangées mesurées sur la colonne du milieu (corniche à y 92)
RANGS = [(160, 214), (248, 298), (339, 392), (429, 479), (517, 567)]
COLS = [(454, 523), (540, 602), (623, 699), (713, 789), (808, 900), (925, 1016), (1040, 1109), (1130, 1199)]
RELIEFS = {}
for (a, b) in COLS:
    i, u0 = tranche(a); _, u1 = tranche(b); Rl = RELIEFS.setdefault('f%d' % i, [])
    for (h, bb) in RANGS:
        z0, z1 = zr(bb), zr(h)
        Rl.append((u0, z0, u1, z1, 0.14))                                   # encadrement en saillie
        Rl.append((u0 + 0.14, z0 + 0.14, u1 - 0.14, z1 - 0.12, -0.06))     # fenêtre en retrait
RELIEFS['tour'] = [(0.25, 0, XT - 0.25, zr(607), -0.25)]                   # vitrine du rez-de-chaussée de la tour


def point(i, u, sortie=0.0):
    q = PLANS['f%d' % i]; return (q['o'][0] + q['d'][0] * u + q['d'][1] * sortie, q['o'][1] + q['d'][1] * u - q['d'][0] * sortie)


# corniche courbe (une dalle par tranche), corniche des flancs, corniche de la tour
DALLES = [dict(chemin=[P[i], P[i + 1]], z=H, ep=0.6, saillie=0.45, plan='f%d' % i) for i in range(9)]
DALLES += [dict(chemin=[(W, -0.45), (W, DM)], z=H, ep=0.6, saillie=0.45, plan='cote'),
           dict(chemin=[(0, DM), (0, DT)], z=H, ep=0.6, saillie=0.45, plan='cote_g'),
           dict(chemin=[(0, 0), (XT, 0), (XT, DT), (0, DT)], z=HT, ep=0.55, saillie=0.35, plan='tour', ferme=True)]
# balcons de la tour (dalle + garde-corps à barreaux), mesurés sur la grande vue : (dessus de dalle, dessous, haut du garde-corps)
zt = lambda y: HT * (YB - y) / (YB - 22)
for (h, b, g) in [(191, 219, 166), (285, 316, 257), (385, 410, 357), (479, 504, 454), (569, 597, 544)]:
    DALLES.append(dict(chemin=[((311 - 302) / ech[0], 0), ((389 - 302) / ech[0], 0)], z=zt(h), ep=zt(h) - zt(b), saillie=1.3,
                       plan='tour', gc=dict(h=zt(g) - zt(h), style='barreaux')))
# balconnets (colonnes 4 et 7) : garde-corps en fer forgé devant les portes-fenêtres
GARDE_CORPS = []
for (a, b) in (COLS[3], COLS[6]):
    i, u0 = tranche(a + 6); _, u1 = tranche(b - 6)
    for (h, bb) in RANGS:
        GARDE_CORPS.append(dict(chemin=[point(i, u0, 0.2), point(i, u1, 0.2)], z=zr(bb) + 0.05 - 1.0, h=0.95, style='tubes'))
# auvents du rez-de-chaussée (découpés par tranche)
AUVENTS = []
for (a, b) in [(437, 578), (578, 706), (716, 840), (840, 933), (1058, 1137), (392, 430)]:
    for i in range(9):
        lo, hi = max(a, XS[i]), min(b, XS[i + 1])
        if hi - lo > 4:
            AUVENTS.append(dict(plan='f%d' % i, u0=tranche(lo)[1] if lo > XS[i] else 0.0, u1=tranche(hi)[1] if hi < XS[i + 1] else LS[i],
                                zh=zr(658), zb=zr(679), saillie=1.2))
AUVENTS.append(dict(plan='tour', u0=(351 - 302) / ech[0], u1=XT, zh=zt(658), zb=zt(679), saillie=1.2))
_i, _u = tranche(1003)
_c = point(_i, _u, -6.0)
OBJETS = [('cylindre', _c[0], _c[1], 0.12, H - 0.8, 3.4, 'metal'), ('boite', 3.0, 8.0, 3.5, 3.0, H - 0.8, 1.4),
          ('boite', W - 6.0, 10.0, 2.5, 2.0, H - 0.8, 1.1)]
# ------------------------------------------------------------------ passe d'affinage 2026-11-26
# arrière (jamais montré sur la planche) : mur aveugle propre (mur nu de la planche) + petites fenêtres modélisées
TEXTURES['aveugle'] = dict(rect=(1246, 880, 1274, 950), l=9.0, h=9.0)
PLANS['arriere'] = dict(tex='aveugle', o=(W, D), d=(-1, 0), l=9.0, z0=0, z1=9.0)
# vraies fenêtres : façade courbe (colonnes x rangs mesurés), flancs et tour par détection
OUVERTURES = {}
import json, os
def _det(i):
    f = 'C:/dev/game/assets/bourgonne/textures/courbe_beige/f%d.ouv.json' % i
    return json.load(open(f)) if os.path.exists(f) else []
for (a, b) in COLS:
    i, u0 = tranche(a); _, u1 = tranche(b)
    for (h, bb) in RANGS:                       # fenêtre mesurée ; état (vitre / volet roulant) repris de la détection
        o = dict(u0=u0 + 0.14, z0=zr(bb) + 0.14, u1=u1 - 0.14, z1=zr(h) - 0.12, etat='roulant', volet=0.5, c_volet=(0.62, 0.55, 0.45))
        for d_ in _det(i):
            uc, zc = (d_['u0'] + d_['u1']) / 2 * LS[i], (d_['v0'] + d_['v1']) / 2 * H
            if o['u0'] - 0.3 <= uc <= o['u1'] + 0.3 and o['z0'] - 0.4 <= zc <= o['z1'] + 0.4:
                o.update(etat=d_['etat'], volet=d_['volet'])          # couleur : beige des volets de la planche
        if (a, b) in (COLS[3], COLS[6]): o['z0'] -= 1.05                    # portes-fenêtres des balconnets (jusqu'au sol)
        if h == RANGS[3][0] and (a, b) in (COLS[0], COLS[2], COLS[4]): o.update(etat='roulant', volet=1.0)   # volets fermés
        OUVERTURES.setdefault('f%d' % i, dict(auto=False, ajouter=[]))['ajouter'].append(o)
# 2e passe : tour d'angle = fenêtres vitrées à droite des balcons + portes-fenêtres derrière les garde-corps (mesurées)
_tu = lambda px: (px - 302) / ech[0]
OUVERTURES['tour'] = dict(auto=False, ajouter=[dict(u0=_tu(361), z0=zt(b), u1=_tu(390), z1=zt(h), etat='vitre')
                                               for (h, b) in [(148, 190), (236, 279), (329, 373), (423, 462), (516, 552)]] +
                                              [dict(u0=_tu(333), z0=zt(b), u1=_tu(358), z1=zt(h), etat='vitre')
                                               for (h, b) in [(150, 191), (238, 285), (331, 385), (425, 479), (518, 569)]])
# arrière (jamais montré) : quelques fenêtres vitrées simples
OUVERTURES['arriere'] = dict(auto=False, ajouter=[dict(u0=u, z0=z, u1=u + 1.1, z1=z + 1.3, etat='vitre')
                                                  for u in (8.0, 21.0) for z in (8.3, 11.6, 14.9)])
# flancs (moins vus) : fenêtres simplifiées AUX VRAIES POSITIONS détectées = baies creusées (tableaux peints, photo au fond)
def _simples(pl, zmin=4.0):
    q = PLANS[pl]; tx = q.get('tex', pl); f = 'C:/dev/game/assets/bourgonne/textures/courbe_beige/%s.ouv.json' % tx
    for d_ in (json.load(open(f)) if os.path.exists(f) else []):
        z0, z1 = q['z0'] + d_['v0'] * (q['z1'] - q['z0']), q['z0'] + d_['v1'] * (q['z1'] - q['z0'])
        if (z0 + z1) / 2 >= zmin: RELIEFS.setdefault(pl, []).append((d_['u0'] * q['l'], z0, d_['u1'] * q['l'], z1, -0.22, 'f'))
for _p in ('cote', 'cote_g', 'cote_ar'): _simples(_p)
HEROS = 'g'
