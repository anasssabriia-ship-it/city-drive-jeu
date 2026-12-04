"""Immeuble crème d'angle de 7 niveaux : rez-de-chaussée en pierre beige à vitrines (en retrait sous le premier étage),
5 étages de balcons à balustres sur les deux façades de rue, acrotère à panneaux de balustres, linge aux fenêtres (peint
sur la façade, voulu) (planche assets/bourgonne/planches/balustres.png).
Façades de rue : vue trois-quarts redressée (quads) -> avant (face gauche de la vue) et côté droit ; mesures prises en
mètres sur les textures redressées. Côté gauche et arrière : élévation latérale (aveugle à petites fenêtres)."""
W = 14.0; D = 17.0; H = 22.2
TEXTURES = dict(
    avant=dict(quad=((92, 130), (500, 28), (490, 1050), (108, 1050)), l=W, h=H, px_m=40),
    droite=dict(quad=((500, 28), (888, 140), (902, 1050), (490, 1050)), l=D, h=H, px_m=40),
    cote=dict(rect=(1078, 752, 1337, 1060), l=D, h=H),
    balust=dict(rect=(542, 828, 622, 872), l=2.0, h=0.95, px_m=80),          # panneau de balustres
    mur=dict(rect=(1212, 880, 1240, 908), l=2.5, h=2.5))
RETOUCHES = [(1313, 1003, 1325, 1060, 12, 0), (1083, 1003, 1087, 1060, -5, 0)]   # coins blancs du rez-de-chaussée latéral
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             droite=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(tex='cote', o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H, plans=['avant', 'droite', 'arriere', 'cote'],
             toit=dict(z=H - 1.0))]

ZB = [4.2, 7.5, 10.8, 14.1, 17.4]                          # sols des balcons (dessus de dalle)
BAIES = dict(avant=[(0.3, 5.45), (5.65, 12.25)],
             droite=[(0.7, 5.5), (5.6, 9.75), (9.85, 13.9), (14.0, 16.9)])
PANNEAUX = dict(avant=[(0.6, 5.9), (6.8, 12.4)], droite=[(1.0, 4.9), (6.0, 9.2), (10.3, 13.4), (14.3, 16.9)])


def _rel(nom, l, vitrines):
    R = [(0, 0, l, 3.35, -0.4), (0, 3.35, l, 3.7, 0.08)]   # rez-de-chaussée en retrait sous le débord du 1er étage
    R += [(a, 0.15, b, 2.75, -0.7) for (a, b) in vitrines]
    R += [(a, 21.3, b, 22.0, -0.12) for (a, b) in PANNEAUX[nom]]   # panneaux de balustres de l'acrotère
    R.append((0, 22.0, l, H, 0.08))                         # couvertine
    return R


RELIEFS = dict(avant=_rel('avant', W, [(2.2, 5.6), (7.8, 11.7)]) + [(5.5, 18.0, 6.0, 20.0, 0.1)],   # claustra
               droite=_rel('droite', D, [(0.6, 4.6), (6.1, 9.5), (11.1, 14.2)]),
               cote=[(0, 0, D, 4.1, -0.25)], arriere=[(0, 0, W, 4.1, -0.25)])
COULEURS = dict(toit=(0.5, 0.48, 0.44), beton=(0.85, 0.8, 0.69), cadre=(0.9, 0.89, 0.86))


def EXTRA(k):
    """Balcons à balustres comme la planche : dalle épaisse moulurée (larmier en saillie, gorge, sous-face), piles pleines aux
    bouts et entre les panneaux, panneaux de balustres (photo d'UN panneau, jamais coupé), main courante épaisse."""
    np = k['np']; face = k['face']; ba = k['boite_axe']; up = np.array([0, 0, 1.0]); P, hp, ep = 1.0, 0.95, 0.42
    for nom, baies in BAIES.items():
        q = k['PLANS'][nom]; o = np.array(q['o'], float); d = np.array(q['d'], float); n = np.array([d[1], -d[0]])
        for (u0, u1) in baies:
            a, b = o + d * u0, o + d * u1
            for zf in ZB:
                ba(a + n * P / 2, b + n * P / 2, zf - 0.2, zf, P, 'beton')                                   # dalle
                ba(a - d * 0.04 + n * (P + 0.05) / 2, b + d * 0.04 + n * (P + 0.05) / 2, zf - 0.27, zf - 0.2, P + 0.05, 'beton')  # larmier
                ba(a + d * 0.06 + n * (P - 0.12) / 2, b - d * 0.06 + n * (P - 0.12) / 2, zf - ep, zf - 0.27, P - 0.12, 'beton')    # gorge
                # garde-corps : face avant (a2 -> b2) et deux retours, découpés en panneaux de ~1,7 m entre des piles
                a2, b2 = a + n * (P - 0.1), b + n * (P - 0.1)
                cotes = [(a + n * 0.0, a2), (a2, b2), (b2, b + n * 0.0)]
                for (p0, p1) in cotes:
                    L = float(np.linalg.norm(p1 - p0)); t = (p1 - p0) / L; m = max(1, int(round(L / 2.7))); nn = np.array([t[1], -t[0], 0.0])
                    for j in range(m + 1):                                                                     # piles
                        c = p0 + t * (L * j / m)
                        if j in (0, m) and (p0 is cotes[0][0] or p1 is cotes[2][1]) and ((j == 0 and p0 is cotes[0][0]) or (j == m and p1 is cotes[2][1])):
                            continue
                        ba(c - t * 0.14, c + t * 0.14, zf, zf + hp + 0.05, 0.26, 'beton')
                    for j in range(m):                                                                         # panneaux
                        c0 = p0 + t * (L * j / m + 0.14); c1 = p0 + t * (L * (j + 1) / m - 0.14)
                        for (sgn, mt) in ((1, 'balust'), (-1, 'balust')):
                            off = nn[:2] * 0.06 * sgn
                            face([(*(c0 + off), zf), (*(c1 + off), zf), (*(c1 + off), zf + hp), (*(c0 + off), zf + hp)], mt,
                                 [(0, 0), (1, 0), (1, 1), (0, 1)], nn * sgn)
                    ba(p0, p1, zf + hp - 0.04, zf + hp + 0.06, 0.24, 'beton')                                 # main courante

# ---------------------------------------------------------------- passe d'affinage : vraies fenêtres
HEROS = 'd'
def _o(l, x0px, wpx, x0, x1, y0, y1, v):
    return dict(u0=(x0 - x0px) / wpx * l, u1=(x1 - x0px) / wpx * l, z0=H * (1 - y1 / 700), z1=H * (1 - y0 / 700), etat='roulant',
                volet=v, c_volet=(0.62, 0.6, 0.57))
# fenêtres derrière le linge étendu : laissées en photo (le linge est voulu)
_A = [(80, 160, 82, 112, 1.0), (250, 340, 82, 115, 0.15), (200, 375, 183, 225, 0.15),
      (195, 380, 283, 335, 0.1), (250, 340, 410, 445, 0.2),
      (75, 155, 505, 538, 0.25), (250, 340, 505, 538, 0.25)]
_D = [(495, 590, 77, 117, 0.15), (640, 722, 77, 117, 0.15), (777, 862, 75, 112, 0.1), (918, 985, 73, 110, 1.0),
      (497, 588, 190, 226, 1.0), (642, 722, 190, 226, 1.0), (777, 890, 180, 222, 0.15), (918, 985, 185, 222, 0.4),
      (480, 622, 280, 335, 0.1), (640, 722, 298, 335, 0.2), (785, 900, 295, 330, 0.2), (915, 985, 295, 330, 0.3),
      (500, 590, 405, 445, 1.0), (640, 722, 405, 445, 1.0), (915, 985, 405, 445, 1.0),
      (500, 590, 510, 540, 0.2), (640, 722, 510, 540, 1.0), (780, 850, 510, 540, 0.2), (915, 985, 510, 540, 1.0)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=[_o(W, 0, 441, *a) for a in _A]),
                  droite=dict(auto=False, ajouter=[_o(D, 452, 528, *a) for a in _D]),
                  )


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
# côté gauche (élévation latérale) : fenêtres détectées, vérifiées sur la photo ; arrière (sur aucune vue) : même rythme
_det = _js.load(open('C:/dev/game/assets/bourgonne/textures/balustres/cote.ouv.json'))
_CO = [dict(u0=o['u0'] * D, u1=o['u1'] * D, z0=o['v0'] * H, z1=o['v1'] * H, etat=o['etat'], volet=o['volet']) for o in _det if o['v0'] * H > 4.2]
simples('cote', _CO); simples('arriere', [dict(o, u0=o['u0'] * W / D, u1=o['u1'] * W / D) for o in _CO])
_EXTRA0 = EXTRA


def EXTRA(k):
    _EXTRA0(k); poser_simples(k)
