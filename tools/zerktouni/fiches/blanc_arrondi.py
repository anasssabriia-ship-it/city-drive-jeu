"""Immeuble moderne blanc d'angle (planche assets/bourgonne/planches/blanc_arrondi.png) : rez-de-chaussée + 5 étages,
peau blanche percée de grandes loggias aux angles arrondis (bandeaux blancs filants), garde-corps en verre, panneaux beiges,
angle arrondi à gauche (les bandeaux tournent l'angle et continuent sur la rue de gauche) ; aile longue à l'arrière le long
de la rue de gauche (lames rouges) ; rez-de-chaussée noir vitré à gauche, rideaux métalliques à droite.
Façade avant : élévation de face (en bas à gauche, 13,6 px/m) ; retour sur la rue de gauche = partie gauche de l'élévation
en miroir ; flanc droit : vue de face en bas à droite ; aile : redressée (quad) sur la grande vue en perspective."""
import math
S = 13.6; X = lambda px: (px - 41.7) / S; Zf = lambda py: (1072 - py) / S
W = X(448); H = Zf(798); R = 2.5; D = 14.0; ZT = H - 0.6
WA, LA, HA = 12.0, 30.0, H - 0.5                     # aile arrière : largeur, longueur, hauteur
XM = 70 + (D - R) * S                                # bout droit (px) de la partie de l'élévation recopiée en miroir
us = lambda px: (XM - px) / S                        # abscisse dans le plan 'cote_g'
TEXTURES = dict(avant=dict(rect=(42, 784, 448, 1072), l=W, h=Zf(784)),
                cote_g=dict(rect=(70, 784, round(XM), 1072), l=D - R, h=Zf(784), u_noeuds=[(1, 0), (0, 1)]),
                cote=dict(rect=(1200, 828, 1370, 1071), l=D, h=H),
                aile=dict(quad=((194, 470), (383, 213), (383, 702), (194, 686)), l=LA, h=HA),
                mur=dict(rect=(1275, 870, 1322, 917), l=2.5, h=2.5))
def tuile(o, d): return dict(tex='mur', o=o, d=d, l=4.0, z0=0, z1=4.0)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=Zf(784)),
             cote_g=dict(o=(0, D), d=(0, -1), l=D - R, z0=0, z1=Zf(784)),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             aile=dict(o=(0, D + LA), d=(0, -1), l=LA, z0=0, z1=HA),
             m2=tuile((W, D), (-1, 0)), m3=tuile((WA, D), (0, 1)), m4=tuile((WA, D + LA), (-1, 0)))
ARC = [(R - R * math.cos(math.radians(a)), R - R * math.sin(math.radians(a))) for a in range(0, 91, 10)]   # (0,R) -> (R,0)
MURS = [dict(sol=[(R, 0), (W, 0), (W, D), (0, D)] + ARC[:-1], z0=0, z1=H,
             plans=['avant', 'cote', 'm2', 'cote_g'] + ['avant'] * (len(ARC) - 1), toit=dict(z=ZT)),
        dict(sol=[(0, D), (WA, D), (WA, D + LA), (0, D + LA)], z0=0, z1=HA, plans=[None, 'm3', 'm4', 'aile'], toit=dict(z=HA - 0.6))]
# loggias (ouvertures de la peau blanche) en creux, rez-de-chaussée vitré et rideaux ; même chose en miroir sur la rue de gauche
RANGS = [((815, 847), [(50, 363), (370, 443)]), ((857, 887), [(50, 267), (280, 443)]), ((898, 927), [(50, 290), (305, 443)]),
         ((938, 967), [(50, 215), (232, 443)]), ((978, 1007), [(50, 335), (347, 443)])]
RA = [(R, 0, X(237), Zf(1018), -0.45)]; RG = [(0, 0, D - R, Zf(1018), -0.45)]
for (a, b) in ((247, 272), (285, 312), (323, 375), (390, 435)): RA.append((X(a), 0, X(b), Zf(1022), -0.25))
OUV, OUVG = [], []
for (yt, yb), segs in RANGS:
    for (a, b) in segs:
        u0 = max(R + 0.15, X(a)); RA.append((u0, Zf(yb), X(b), Zf(yt), -1.2)); OUV.append((u0, X(b), Zf(yb)))
        a2, b2 = max(a, 70), min(b, XM)
        if b2 - a2 > 8:
            g0, g1 = max(0.15, us(b2)), min(D - R - 0.15, us(a2)); RG.append((g0, Zf(yb), g1, Zf(yt), -1.2)); OUVG.append((g0, g1, Zf(yb)))
RELIEFS = dict(avant=RA, cote_g=RG)
AUVENTS = [dict(plan='avant', u0=X(148), u1=X(238), zh=Zf(1040), zb=Zf(1044), saillie=1.0, joue=Zf(1044) - Zf(1052))]
GARDE_CORPS = [dict(chemin=[(0.12, D - 0.1), (0.12, R)] + [(R - (R - 0.12) * math.cos(math.radians(a)), R - (R - 0.12) * math.sin(math.radians(a)))
                                                          for a in range(0, 91, 15)] + [(W - 0.1, 0.12), (W - 0.1, D - 0.1)], z=H, h=0.45)]
OBJETS = [('boite', X(87), 1.2, X(127) - X(87), 2.4, ZT, 1.2), ('boite', X(282), 1.2, X(320) - X(282), 2.4, ZT, 1.2),
          ('boite', 16.0, 8.0, 3.0, 3.0, ZT, 2.4), ('boite', 4.0, D + 4.0, 3.0, 3.0, HA - 0.6, 2.4)]
COULEURS = dict(toit=(0.45, 0.45, 0.44), verre=(0.2, 0.3, 0.32))

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']
    for (u0, u1, z0) in OUV:            # garde-corps en verre au nu de la peau (photo du verre devant, verre derrière)
        pts = [(u0, -0.03, z0), (u1, -0.03, z0), (u1, -0.03, z0 + 1.0), (u0, -0.03, z0 + 1.0)]
        face_plan(pts, 'avant', np.array([0, -1, 0.0])); face([(x, y + 0.02, z) for (x, y, z) in pts], 'verre', None, np.array([0, 1, 0.0]))
    for (g0, g1, z0) in OUVG:           # idem sur la rue de gauche (plan 'cote_g' : y = D - u)
        pts = [(-0.03, D - g0, z0), (-0.03, D - g1, z0), (-0.03, D - g1, z0 + 1.0), (-0.03, D - g0, z0 + 1.0)]
        face_plan(pts, 'cote_g', np.array([-1, 0, 0.0])); face([(x + 0.02, y, z) for (x, y, z) in pts], 'verre', None, np.array([1, 0, 0.0]))

# ---- vraies fenêtres (2e passe) : chaque baie relevée sur l'élévation (px de la planche, rangées de loggias)
import json as _js, os as _os
HEROS = 'g'
CLAIR = (0.84, 0.84, 0.82)                   # volets roulants blancs fermés (panneaux gris clair entre les panneaux beiges)
BAIES = {(815, 847): [('v', 56, 100), ('s', 120, 140), ('v', 160, 189), ('v', 199, 214), ('v', 226, 250), ('s', 265, 290),
                      ('v', 305, 324), ('v', 370, 403), ('s', 404, 426), ('v', 428, 443)],
         (857, 887): [('v', 56, 100), ('s', 120, 140), ('s', 160, 188), ('s', 190, 222), ('v', 228, 264), ('v', 305, 324),
                      ('v', 345, 362), ('v', 370, 403), ('s', 404, 418), ('v', 419, 442)],
         (898, 927): [('v', 56, 100), ('s', 120, 140), ('s', 160, 188), ('s', 190, 222), ('v', 226, 264), ('s', 266, 288),
                      ('v', 308, 324), ('v', 345, 362), ('v', 370, 403), ('s', 404, 427), ('v', 428, 442)],
         (938, 967): [('v', 56, 100), ('s', 120, 140), ('s', 160, 188), ('s', 190, 212), ('v', 234, 250), ('s', 252, 268),
                      ('v', 271, 290), ('v', 305, 324), ('v', 345, 362), ('v', 370, 403), ('s', 404, 427), ('v', 428, 442)],
         (978, 1007): [('v', 56, 100), ('s', 120, 140), ('s', 160, 188), ('s', 190, 222), ('v', 226, 248), ('v', 271, 290),
                       ('v', 305, 324), ('s', 348, 369), ('v', 370, 403), ('s', 404, 427), ('v', 428, 443)]}
def _baie(et, u0, u1, yt, yb):
    o = dict(u0=u0, u1=u1, z0=Zf(yb) + 0.03, z1=Zf(yt + 1))
    if et == 's': o.update(etat='roulant', volet=1.0, c_volet=CLAIR)
    return o
FAV, FGV = [], []
for (yt, yb), L in BAIES.items():
    for (et, a, b) in L:
        FAV.append(_baie(et, max(R + 0.2, X(a)), X(b), yt, yb))
        a2, b2 = max(a, 70), min(b, XM - 1)
        if b2 - a2 > 8: FGV.append(_baie(et, us(b2), us(a2), yt, yb))          # rue de gauche = élévation en miroir
_T = 'C:/dev/game/assets/bourgonne/textures/blanc_arrondi/'
def _js_l(nom, L, Hh, wmin=0.03):
    f = _T + nom + '.ouv.json'
    if not _os.path.exists(f): return []
    return [dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * Hh, z1=o['v1'] * Hh) for o in _js.load(open(f)) if o['u1'] - o['u0'] >= wmin]
FC = [o for o in _js_l('cote', D, H) if o['u0'] > 2.5]                 # (la colonne de gauche = loggias arrondies, pas des fenêtres)
FAI = _js_l('aile', LA, HA)
ZR = [Zf(yb) + 0.9 for (yt, yb) in [r[0] for r in RANGS]]           # allèges des étages
GRILLE = lambda L, pas: [dict(u0=u, u1=u + 1.3, z0=z, z1=z + 1.4) for u in [1.5 + pas * i for i in range(int((L - 3) / pas) + 1)] for z in ZR]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FAV, profondeur=0.15, cadre=(0.2, 0.21, 0.22), appui=False),
                  cote_g=dict(auto=False, ajouter=FGV, profondeur=0.15, cadre=(0.2, 0.21, 0.22), appui=False),
                  cote=dict(auto=False, ajouter=FC), aile=dict(auto=False, ajouter=FAI))
# volets roulants FERMÉS (panneaux clairs) : modèle allégé pour tenir sous 25 000 triangles, à leur vraie place :
# baie en creux de 12 cm (la photo du volet au fond), coffre et deux glissières
FERMES = {pl: [o for o in OUVERTURES[pl]['ajouter'] if o.get('volet') == 1.0] for pl in ('avant', 'cote_g')}
for pl in FERMES:
    OUVERTURES[pl]['ajouter'] = [o for o in OUVERTURES[pl]['ajouter'] if o.get('volet') != 1.0]
    RELIEFS[pl].extend([(o['u0'], o['z0'], o['u1'], o['z1'], -1.32) for o in FERMES[pl]])
def _fermes(k):
    np = k['np']; ba = k['boite_axe']
    for pl, L_ in FERMES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            P = lambda u, t: o + d * u - n * t
            ba(P(w['u0'], 1.22), P(w['u1'], 1.22), w['z1'] - 0.18, w['z1'], 0.12, 'blanc')
            for u in (w['u0'] + 0.03, w['u1'] - 0.03): ba(P(u - 0.025, 1.25), P(u + 0.025, 1.25), w['z0'], w['z1'] - 0.18, 0.06, 'blanc')
# bouts ARRONDIS des loggias (rayon 0,6 m, 12 segments) : la peau blanche tourne dans le creux
RC = 0.6
BOUTS = []
for (yt, yb), segs in RANGS:
    for (a, b) in segs:
        for (px, su) in ((a, 1), (b, -1)):
            if 60 < px < 440: BOUTS.append(('avant', X(px), Zf(yb), Zf(yt), su))
            if 70 < px < XM - 2: BOUTS.append(('cote_g', us(px), Zf(yb), Zf(yt), -su))
def _arrondis(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']
    for (pl, uc, zb, zh, su) in BOUTS:
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, z, t: (*(o + d * u - n * t), z)
        for (zc, sz) in ((zb, 1), (zh, -1)):
            cu, cz = uc + su * RC, zc + sz * RC
            A = [(cu - su * RC * math.cos(math.radians(90 * j / 12)), cz - sz * RC * math.sin(math.radians(90 * j / 12))) for j in range(13)]
            for j in range(12):
                (u1, z1), (u2, z2) = A[j], A[j + 1]
                face_plan([P(uc, zc, 0), P(u1, z1, 0), P(u2, z2, 0)], pl, np.array([-n[0], -n[1], 0]) * -1)
                m = np.array([cu - (u1 + u2) / 2, cz - (z1 + z2) / 2]); nv = d * m[0]
                face([P(u1, z1, 0), P(u2, z2, 0), P(u2, z2, 1.2), P(u1, z1, 1.2)], 'mur', None, np.array([nv[0], nv[1], m[1]]))
# faces arrière (invisibles sur la planche) : fenêtres simples et légères (baie en creux + vitre sombre + appui), pour rester
# sous 25 000 faces
SIMPLES = dict(m3=GRILLE(LA, 3.6), m4=GRILLE(WA, 3.4), m2=[o for o in GRILLE(W, 3.6) if o['u1'] < W - WA - 0.5])
for pl, L_ in SIMPLES.items(): RELIEFS.setdefault(pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.22) for o in L_])
_EXTRA0 = EXTRA
def EXTRA(k):
    _EXTRA0(k); _arrondis(k); _fermes(k); np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in SIMPLES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            A = o + d * w['u0'] - n * 0.2; B = o + d * w['u1'] - n * 0.2
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
            m = (A + B) / 2 + n * 0.2; ba(o + d * (w['u0'] - 0.05) + n * 0.05, o + d * (w['u1'] + 0.05) + n * 0.05, w['z0'] - 0.06, w['z0'], 0.14, 'beton')
            cm = (o + d * ((w['u0'] + w['u1']) / 2) - n * 0.16)
            ba(cm - d * 0.02, cm + d * 0.02, w['z0'], w['z1'], 0.05, 'blanc')
