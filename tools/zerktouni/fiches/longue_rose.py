"""Très longue barre beige-rosé de 6 niveaux (rez-de-chaussée à piliers de granit gris et vitrines + 5 étages), bandeaux
horizontaux rainurés, corniche rose, tour d'angle plus haute à chapeau rose et 3 entailles obliques, balcons d'angle
enveloppants, petits balcons à barreaux sur la grande façade (planche assets/bourgonne/planches/longue_rose.png).
Orientation : « avant » = le petit pignon de la vue trois-quarts (pour que la vue trois-quarts avant droite des rendus
ressemble à la vue principale), la grande façade est le côté droit (x = W). Mesures : vue trois-quarts (pignon, tour,
via l'inverse du QUAD bilinéaire de prep), grande vue de face (11,45 px/m) et élévation du bout."""
import math
SL = 11.45
Ly = lambda px: (px - 86) / SL                # y le long de la grande façade (vue de face du bas)
Lz = lambda py: (1048 - py) / SL
W = 12.0; D = Ly(728); H = Lz(826); ZG = 4.0; HT = 20.8
TX0, TX1, TY0, TY1 = W - 2.1, W + 0.5, -0.6, 3.1             # tour d'angle (saillie 0,6 et 0,5 m)

TEXTURES = dict(
    avant=dict(quad=((112, 111), (551, 64), (551, 742), (112, 742)), l=W + 0.5, h=H, px_m=40),
    tour=dict(quad=((467, 27), (551, 27), (551, 603), (467, 603)), l=TX1 - TX0, h=HT - ZG, px_m=40),
    tour_c=dict(rect=(86, 806, 127, 1003), l=TY1 - TY0, h=HT - ZG),
    long=dict(rect=(86, 826, 728, 1048), l=D, h=H),
    arriere=dict(rect=(1228, 797, 1397, 1052), l=W, h=H),
    mur=dict(rect=(1250, 880, 1290, 920), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W + 0.5, z0=0, z1=H),
             tour=dict(o=(TX0, TY0), d=(1, 0), l=TX1 - TX0, z0=ZG, z1=HT),
             tour_c=dict(o=(TX1, TY0), d=(0, 1), l=TY1 - TY0, z0=ZG, z1=HT),
             long=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             long_g=dict(tex='long', o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H, plans=['avant', 'long', 'arriere', 'long_g'],
             toit=dict(z=H - 0.5)),
        dict(sol=[(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)], z0=ZG, z1=HT, plans=['tour', 'tour_c', None, None],
             toit=dict(z=HT))]


def _inv(q, px, py):
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = q; s = t = 0.5
    for _ in range(40):
        x = (1 - s) * (1 - t) * ax + s * (1 - t) * bx + s * t * cx + (1 - s) * t * dx
        y = (1 - s) * (1 - t) * ay + s * (1 - t) * by + s * t * cy + (1 - s) * t * dy
        xs = (1 - t) * (bx - ax) + t * (cx - dx); ys = (1 - t) * (by - ay) + t * (cy - dy)
        xt = (1 - s) * (dx - ax) + s * (cx - bx); yt = (1 - s) * (dy - ay) + s * (cy - by)
        det = xs * yt - xt * ys; ex, ey = px - x, py - y
        s += (ex * yt - xt * ey) / det; t += (xs * ey - ex * ys) / det
    return s, t


def P(nom, px, py):
    s, t = _inv(TEXTURES[nom]['quad'], px, py); q = PLANS[nom]
    return s * q['l'], q['z1'] - t * (q['z1'] - q['z0'])


def rq(nom, x0, y0, x1, y1, p):
    ua, za = P(nom, x0, y1); ub, zb = P(nom, x1, y0)
    return (min(ua, ub), min(za, zb), max(ua, ub), max(za, zb), p)


CORN = lambda l: (0, H - 0.75, l, H, 0.35)                    # corniche rose en saillie
RA = [CORN(W + 0.5)]
for (a, b) in ((157, 245), (262, 382), (401, 487)): RA.append(rq('avant', a, 612, b, 742, -0.3))   # vitrines
for (yt, yb) in ((160, 210), (265, 315), (370, 420), (475, 525)):
    for (a, b) in ((135, 210), (234, 318), (347, 426)): RA.append(rq('avant', a, yt, b, yb, -0.2))
RL = [CORN(D), (Ly(130), 0, D - 0.3, Lz(1008), -0.25)]
RELIEFS = dict(avant=RA, long=RL, long_g=[CORN(D)], arriere=[CORN(W)],
               tour=[(0, HT - 0.75, TX1 - TX0, HT, 0.3)], tour_c=[(0, HT - 0.75, TY1 - TY0, HT, 0.3)])

DALLES = []
for (y_dalle, y_bas) in ((244, 261), (347, 361), (450, 464), (555, 572)):            # balcons du pignon (colonne gauche)
    u0, z = P('avant', 120.5, y_dalle); u1, zb = P('avant', 215, y_bas)
    DALLES.append(dict(chemin=[(u0, 0), (u1, 0)], z=z, ep=max(0.2, z - zb), saillie=0.9, plan='avant',
                       gc=dict(h=1.0, style='barreaux')))
zt = lambda py: HT - (py - 27) / (603 - 27) * (HT - ZG)
for (y_dalle, y_bas) in ((216.7, 239), (328, 350), (439, 461), (555.5, 578)):        # balcons enveloppants de la tour
    DALLES.append(dict(chemin=[(TX0, TY0), (TX1, TY0), (TX1, TY1)], z=zt(y_dalle), ep=zt(y_dalle) - zt(y_bas),
                       saillie=1.0, plan='tour', gc=dict(h=1.0, style='barreaux')))
for (a, b) in ((220, 242.5), (292.5, 315), (410, 432.5), (477.5, 500), (510, 530), (597.5, 620), (660, 682.5), (697.5, 720)):
    for yb in (875, 907.5, 940, 972.5, 1005):                                        # petits balcons à barreaux
        DALLES.append(dict(chemin=[(W, Ly(a)), (W, Ly(b))], z=Lz(yb), ep=0.15, saillie=0.6, plan='long',
                           gc=dict(h=1.05, style='tubes')))
COULEURS = dict(rose=(0.5, 0.26, 0.2), toit=(0.48, 0.45, 0.42))


def EXTRA(k):
    """Les 3 entailles obliques du haut de la tour : lames roses en léger relief sur la face avant de la tour."""
    np = k['np']; face = k['face']
    def tz(py): return HT - (py - 27) / (603 - 27) * (HT - ZG)
    def tu(px): return (px - 467) / (551 - 467) * (TX1 - TX0)
    for ((xa, ya), (xb, yb)) in (((481.5, 84), (494, 111.5)), ((504.6, 81.5), (517, 109.6)), ((527.7, 79), (540.8, 107))):
        e = 0.07; y0 = TY0 - 0.01; y1 = TY0 - 0.12
        A = (TX0 + tu(xa), tz(ya)); B = (TX0 + tu(xb), tz(yb))
        Q = [(A[0] - e, A[1]), (A[0] + e, A[1]), (B[0] + e, B[1]), (B[0] - e, B[1])]
        face([(q[0], y1, q[1]) for q in Q], 'rose', None, np.array([0, -1.0, 0]))
        for i in range(4):
            p, q = Q[i], Q[(i + 1) % 4]; m = np.array([(p[0] + q[0]) / 2 - (A[0] + B[0]) / 2, 0, (p[1] + q[1]) / 2 - (A[1] + B[1]) / 2])
            face([(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])], 'rose', None, m)

# ---------------------------------------------------------------- passe d'affinage : vraies fenêtres
HEROS = 'd'
# relevés à la main (la détection automatique confond volets, garde-corps et bandeaux rainurés)
def _w(l, h, Wpx, Hpx, x0, x1, y0, y1, volet=0.5, c=(0.78, 0.74, 0.68)):
    return dict(u0=x0 / Wpx * l, u1=x1 / Wpx * l, z0=h * (1 - y1 / Hpx), z1=h * (1 - y0 / Hpx), etat='roulant', volet=volet, c_volet=c)
_LG = []
_PORTES = (362, 545, 838, 1002, 1082, 1302, 1456, 1550)
for k, xc in enumerate((158, 230, 290, 362, 452, 545, 630, 700, 763, 838, 915, 1002, 1082, 1157, 1220, 1302, 1375, 1456, 1550)):
    hw = 24 if xc in _PORTES else 27
    _LG.append(_w(D, H, 1600, 553, xc - hw, xc + hw, 66, 100, 0.3))             # attique
    for j, yt in enumerate((140, 220, 300, 380)):
        if xc in _PORTES: _LG.append(_w(D, H, 1600, 553, xc - hw, xc + hw, yt + 8, yt + 64, 0.35))
        else: _LG.append(_w(D, H, 1600, 553, xc - hw, xc + hw, yt, yt + 48, (0.55, 0.3, 0.8, 0.45)[(k + j) % 4]))
_AV = []
for (x0, x1, door) in ((20, 85, True), (108, 180, False), (205, 275, False)):
    for (yt, yb) in ((72, 105), (160, 200), (262, 300), (355, 400)):
        _AV.append(_w(W + 0.5, H, 387, 600, x0, x1, yt - (0 if not door else 2), yb + (10 if door else 0), 0.4 if door else 0.55))


# ---------------------------------------------------------------- (2e passe) fenêtres simples aux vraies positions
# Menuiseries complètes (OUVERTURES) sur la façade principale ; ailleurs, pour rester < 25 000 triangles : baie creusée
# (la photo de la vraie fenêtre au fond) + dormant (4 barres) + appui, aux MÊMES positions relevées sur la photo.
import json as _js, os as _os, glob as _gl


def etats_photo(cle, tex, l, z0, z1, lst):
    """Reprend l'état (vitré / volet roulant et sa hauteur) de la détection ouvertures.py la plus recouvrante."""
    f = _gl.glob('C:/dev/game/assets/*/textures/%s/%s.ouv.json' % (cle, tex))
    if not f: return lst
    det = [dict(o, u0=o['u0'] * l, u1=o['u1'] * l, z0=z0 + o['v0'] * (z1 - z0), z1=z0 + o['v1'] * (z1 - z0)) for o in _js.load(open(f[0]))]
    for w in lst:
        best, bo = 0.0, None
        for o in det:
            iu = min(w['u1'], o['u1']) - max(w['u0'], o['u0']); iz = min(w['z1'], o['z1']) - max(w['z0'], o['z0'])
            if iu > 0 and iz > 0 and iu * iz > best: best, bo = iu * iz, o
        if bo is not None and best > 0.3 * (w['u1'] - w['u0']) * (w['z1'] - w['z0']):
            w.update(etat=bo['etat'], volet=bo['volet'], c_volet=tuple(bo['c_volet']))
    return lst


SIMPLES = []      # (plan, dict(u0, z0, u1, z1), cadre (bool))


def simples(plan, lst, cadre=True, prof=0.18):
    base = 0.0
    for o in lst:
        uc, zc = (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2; base = 0.0
        for r in RELIEFS.get(plan, []):
            if r[0] <= uc <= r[2] and r[1] <= zc <= r[3]: base = r[4]
        RELIEFS.setdefault(plan, []).append((o['u0'], o['z0'], o['u1'], o['z1'], base - prof))
        SIMPLES.append((plan, o, base, cadre))


def poser_simples(k, mat='cadre'):
    np = k['np']; face = k['face']; up = np.array([0, 0, 1.0])
    for (pl, o, base, cadre) in SIMPLES:
        q = PLANS[pl]; O = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, p, z: (*(O + d * u + n * p), z)
        u0, u1, z0, z1 = o['u0'], o['u1'], o['z0'], o['z1']; n3 = np.array([n[0], n[1], 0.0])
        a0, a1, pa = u0 - 0.07, u1 + 0.07, base + 0.1                                                  # appui (3 faces)
        face([P(a0, base, z0), P(a1, base, z0), P(a1, pa, z0), P(a0, pa, z0)], 'beton', None, up)
        face([P(a0, pa, z0 - 0.07), P(a1, pa, z0 - 0.07), P(a1, pa, z0), P(a0, pa, z0)], 'beton', None, n3)
        face([P(a0, base, z0 - 0.07), P(a1, base, z0 - 0.07), P(a1, pa, z0 - 0.07), P(a0, pa, z0 - 0.07)], 'beton', None, -up)
        if not cadre: continue
        p = base - 0.08; e = 0.065                                                                     # dormant (anneau de 4 faces)
        for (b0, c0, b1, c1) in ((u0, z0, u0 + e, z1), (u1 - e, z0, u1, z1), (u0 + e, z1 - e, u1 - e, z1), (u0 + e, z0, u1 - e, z0 + e)):
            face([P(b0, p, c0), P(b1, p, c0), P(b1, p, c1), P(b0, p, c1)], mat, None, n3)
        if u1 - u0 > 0.9:
            uc = (u0 + u1) / 2; face([P(uc - 0.03, p, z0 + e), P(uc + 0.03, p, z0 + e), P(uc + 0.03, p, z1 - e), P(uc - 0.03, p, z1 - e)], mat, None, n3)

def _wz(l, z0, z1, f0, f1, t0, t1, v=0.3):          # fractions de la texture (x, y depuis le haut) -> fenêtre
    return dict(u0=f0 * l, u1=f1 * l, z0=z1 - t1 * (z1 - z0), z1=z1 - t0 * (z1 - z0), etat='roulant', volet=v, c_volet=(0.78, 0.74, 0.68))
_TO = [_wz(TX1 - TX0, ZG, HT, 0.22, 0.54, a / 600, b / 600) for (a, b) in ((130, 188), (240, 302), (355, 415), (470, 528))]
_TC = [_wz(TY1 - TY0, ZG, HT, f0, f1, a / 600, b / 600) for (a, b) in ((140, 205), (250, 318), (365, 432), (478, 545))
       for (f0, f1) in ((0.15, 0.38), (0.58, 0.85))]
_AR = [_wz(W, 0, H, 0.64, 0.73, a / 600, b / 600, 0.5) for (a, b) in ((75, 112), (160, 208), (250, 300), (342, 392), (433, 486))]
_LG = etats_photo('longue_rose', 'long', D, 0, H, _LG)
_AV = etats_photo('longue_rose', 'avant', W + 0.5, 0, H, _AV)
_AR = etats_photo('longue_rose', 'arriere', W, 0, H, _AR)
# menuiseries complètes : pignon (vue principale) et tour ; grande façade et bout : fenêtres simples aux mêmes positions
OUVERTURES = dict(avant=dict(auto=False, ajouter=_AV), tour=dict(auto=False, ajouter=_TO), tour_c=dict(auto=False, ajouter=_TC))
simples('long', _LG); simples('arriere', _AR); simples('long_g', [dict(o) for o in _LG], cadre=False)
COULEURS['cadre'] = (0.86, 0.85, 0.82)
_EXTRA0 = EXTRA


def EXTRA(k):
    _EXTRA0(k); poser_simples(k)
