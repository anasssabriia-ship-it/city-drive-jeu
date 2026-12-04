"""Immeuble ocre R+4 « Café TORBELLINOS » (planche assets/bourgonne/planches/torbellinos.png) : 18,6 x 11,8 x 17 m.
Rez-de-chaussée en revêtement noir avec enseigne (gardée) et vitrines, fenêtres alu coulissantes (certaines à volet roulant),
acrotère ajouré au-dessus de la façade, balcons à garde-corps plein sur le flanc gauche, édicule et parabole sur le toit.
Façade : élévation de face (19,8 px/m en largeur, 28,2 px/m en hauteur : l'image de l'IA est étirée, on la cale sur les
cotes de la planche). Flanc droit : vue d'angle (côté boulevard) ; arrière : vue arrière ; flanc gauche : absent de la planche
(sauf le profil des balcons) -> enduit de la planche avec les fenêtres alignées sur les étages."""
import math
W = 18.6; D = 11.8; H = 17.0
X = lambda px: (px - 1010) / (368 / W); Zf = lambda py: (545 - py) / 28.2
HM = Zf(95); ZT = HM - 0.8
TEXTURES = dict(avant=dict(rect=(1010, 66, 1378, 545), l=W, h=Zf(66), px_m=36),
                cote=dict(quad=((745, 697), (830, 747), (830, 1016), (745, 1016)), l=D, h=HM, px_m=32),
                arriere=dict(quad=((1043, 717), (1365, 735), (1365, 1026), (1043, 1021)), l=W, h=HM, px_m=32),
                mur=dict(rect=(1035, 180, 1075, 220), l=2.0, h=2.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=Zf(66)),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HM),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HM),
             cote_g=dict(tex='mur', o=(0, D), d=(0, -1), l=2.0, z0=0, z1=2.0))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=HM, plans=['avant', 'cote', 'arriere', 'cote_g'], toit=dict(z=ZT)),
        # acrotère ajouré au-dessus de la façade (photo de l'élévation)
        dict(sol=[(X(1085), 0), (X(1365), 0), (X(1365), 0.25), (X(1085), 0.25)], z0=HM, z1=Zf(66), plans=['avant', None, None, None],
             toit=dict(z=Zf(66), acrotere=False, mat='beton'))]
HEROS = 'd'
COULEURS = dict(toit=(0.62, 0.55, 0.42), noir=(0.12, 0.12, 0.12), alu=(0.7, 0.71, 0.72))
# acrotère ajouré : les 13 petits jours en creux
JOURS = [(1098, 1118), (1132, 1150), (1180, 1196), (1205, 1219), (1225, 1239), (1245, 1259), (1265, 1279), (1285, 1299),
         (1305, 1319), (1325, 1339), (1345, 1360)]
R = [(X(a), Zf(91), X(b), Zf(72), -0.15) for (a, b) in JOURS]
# rez-de-chaussée : enseigne en saillie, vitrines en creux
R += [(0, Zf(472), W, Zf(440), 0.18), (X(1030), 0.1, X(1195), Zf(474), -0.3), (X(1205), 0.1, X(1360), Zf(474), -0.3)]
RELIEFS = dict(avant=R)
ALU = (0.75, 0.76, 0.77); VB = (0.85, 0.85, 0.83)
def fa(x0, y0, x1, y1, v=0.0):
    o = dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0))
    if v: o.update(etat='roulant', volet=v, c_volet=VB)
    return o
FA = [fa(1102, 135, 1150, 170, 0.45), fa(1194, 135, 1240, 170), fa(1280, 135, 1348, 170),
      fa(1103, 215, 1150, 252), fa(1196, 215, 1242, 252), fa(1282, 215, 1337, 252),
      fa(1103, 302, 1150, 340), fa(1194, 302, 1258, 340), fa(1280, 302, 1337, 340),
      fa(1100, 390, 1150, 428), fa(1194, 390, 1250, 428), fa(1280, 390, 1332, 428, 1.0)]
# cadres saillants autour des fenêtres (bandeaux fins) : un cadre par groupe, comme sur la photo
for (y0, y1) in ((128, 176), (208, 258), (296, 346), (383, 434)):
    for (a, b) in ((1097, 1153), (1180, 1352)):
        R += [(X(a), Zf(y1), X(b), Zf(y1 - 4), 0.06), (X(a), Zf(y0 + 4), X(b), Zf(y0), 0.06)]
# flanc gauche (absent) : fenêtres alignées sur les étages de la façade, 2 par étage
FG = [dict(u0=u, u1=u + 1.3, z0=z, z1=z + 1.3) for u in (3.0, 8.0) for z in (4.15, 7.27, 10.39, 13.37)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, cadre=ALU, profondeur=0.22), cote=dict(auto=False, ajouter=[], cadre=ALU), arriere=dict(auto=False, ajouter=[], cadre=ALU),
                  cote_g=dict(auto=False, ajouter=FG, cadre=ALU))
# édicule et parabole relevés sur la vue arrière (18 px/m ; u = 0 au coin x = W)
OBJETS = [('boite', 8.1, D - 3.5, 5.2, 3.2, ZT, 2.6), ('boite', 8.04, D - 3.56, 5.32, 3.32, ZT + 2.6, 0.1, 'beton'),
          ('parabole', 5.6, D - 1.0, ZT + 0.2, 160)]

def EXTRA(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']
    # balcons à garde-corps plein sur le flanc gauche, près de la façade (comme sur l'élévation et la vue arrière)
    for zf in (3.25, 6.35, 9.45, 12.5):
        y0, y1, s = 0.8, 3.8, 1.1
        ba((-s / 2, y0), (-s / 2, y1), zf - 0.18, zf, s, 'beton')
        ba((-s + 0.06, y0), (-s + 0.06, y1), zf, zf + 1.05, 0.12, 'mur')
        for y in (y0 + 0.06, y1 - 0.06): ba((-s, y), (0, y), zf, zf + 1.05, 0.12, 'mur')

# flanc droit / arrière : positions détectées (ouvertures.py) ; toutes vitrées sur la photo (rideaux), boîtiers retirés ;
# fenêtres manquées par la détection ajoutées (flanc droit : 2 en haut à droite)
import json as _js, os as _os
_T = 'C:/dev/game/assets/bourgonne/textures/torbellinos/'
def _det(nom, L, Hh):
    f = _T + nom + '.ouv.json'
    return [dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * Hh, z1=o['v1'] * Hh) for o in (_js.load(open(f)) if _os.path.exists(f) else [])
            if (o['v1'] - o['v0']) * Hh > 0.7 and (o['u1'] - o['u0']) * L > 0.6]
OUVERTURES['cote']['ajouter'] = _det('cote', D, HM) + [dict(u0=5.75, u1=8.6, z0=12.7, z1=14.15), dict(u0=9.4, u1=10.55, z0=12.8, z1=14.15)]
OUVERTURES['arriere']['ajouter'] = _det('arriere', W, HM)
RELIEFS['arriere'] = [(W - 2.05, 0, W - 1.25, 2.3, -0.2)]          # porte de service grillagée
# volets coulissants à lames (alu clair) à moitié ouverts devant les fenêtres de la façade, relevés sur la photo (px)
COULISSANTS = [(1325, 135, 1349, 170), (1238, 302, 1259, 340), (1133, 390, 1151, 428), (1229, 390, 1251, 428)]
_EX0 = EXTRA
def EXTRA(k):
    _EX0(k); ba = k['boite_axe']; k['COUL'].setdefault('lames', (0.8, 0.8, 0.78))
    for (x0, y0, x1, y1) in COULISSANTS:
        a, b, zb, zh = X(x0), X(x1), Zf(y1), Zf(y0); y = -0.07
        ba((a, y), (b, y), zb, zh, 0.025, 'lames')
        n = 8
        for i in range(n):
            z = zb + (zh - zb) * (i + 0.5) / n; ba((a + 0.02, y - 0.02), (b - 0.02, y - 0.02), z - 0.018, z + 0.018, 0.025, 'alu')
        ba((a - 0.02, -0.05), (b + 0.25, -0.05), zh, zh + 0.04, 0.04, 'alu')          # rail haut
