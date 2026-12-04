"""Petit immeuble crème de 3 niveaux : avant-corps à gauche (oriel vitré à angle arrondi au 2e étage, loggia à balcon
et jardinières au 1er), auvent-dalle au-dessus du rez-de-chaussée, 3 boutiques (rideaux brun / gris, porte grillagée,
vitrine en saillie à store blanc), auvents bleu / bordeaux / blanc, paraboles sur l'oriel, édicule sur le toit
(planche assets/zerktouni/planches/boutiques_courbe.png). Élévation avant (en haut à droite) : 50 px/m ;
côté droit et murs aveugles pris sur la vue du bas au milieu."""
import math
S = 50.0; X = lambda px: (px - 845) / S; Zf = lambda py: (594 - py) / S
W = X(1367); D = 9.0; H = Zf(67); HV = Zf(58); ZT = 10.15
SV = 1.0; RV = 0.8; XV = X(985)                     # avant-corps : saillie, rayon de l'angle arrondi, bord droit
# coin haut gauche arrondi de l'oriel et petit vide à droite de son couronnement : on recopie l'enduit voisin
RETOUCHES = [(870, 75, 890, 100, -24, -25), (940, 57, 955, 67, 35, 0)]
TEXTURES = dict(avant=dict(rect=(845, 55, 1367, 594), l=W, h=Zf(55), px_m=50),
                cote=dict(quad=((856, 680), (1078, 726), (1078, 1002), (856, 1002)), l=D, h=H),
                mur=dict(rect=(1150, 210, 1220, 270), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=Zf(55)),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=0, z1=2.5),     # arrière et flanc gauche : absents de la
             cote_g=dict(tex='mur', o=(0, D), d=(0, -1), l=2.5, z0=0, z1=2.5),      # planche -> murs mitoyens nus + petites baies
             joue=dict(tex='mur', o=(X(985), -1.0), d=(0, 1), l=2.5, z0=0, z1=2.5))     # flanc droit de l'avant-corps (enduit nu répété)
arc = [(RV + RV * math.cos(math.radians(180 + 7.5 * i)), -SV + RV + RV * math.sin(math.radians(180 + 7.5 * i))) for i in range(13)]   # 12 segments
VOL = [(0, 0)] + arc + [(XV, -SV), (XV, 0)]
PV = ['avant'] * (len(VOL) - 2) + ['joue', None]
Z_AUV = Zf(413); Z_BAL = Zf(355); Z_LOG = Zf(247)   # dessus de l'auvent-dalle, sol du balcon, plafond de la loggia
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H, plans=['avant', 'cote', 'arriere', 'cote_g'], toit=dict(z=ZT)),
        dict(sol=VOL, z0=Z_AUV, z1=Z_BAL, plans=PV, toit=dict(z=Z_BAL, acrotere=False, mat='beton')),
        dict(sol=VOL, z0=Z_LOG, z1=HV, plans=PV, toit=dict(z=ZT))]
R = []
def creux(x0, y0, x1, y1, p): R.append((X(x0), Zf(y1), X(x1), Zf(y0), p))
creux(869, 476, 985, 594, -0.2); creux(1003, 476, 1112, 594, -0.2)       # rideaux des boutiques
creux(1140, 463, 1212, 594, -0.3)                                        # porte grillagée de l'immeuble
RELIEFS = dict(avant=R)
# vraies fenêtres : façade (mesurées), flanc droit (détectées : 3 petites baies d'escalier), arrière / flanc gauche (petites baies)
def fa(x0, y0, x1, y1, **kw): d_ = dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0)); d_.update(kw); return d_
OUVERTURES = dict(avant=dict(auto=False, ajouter=[fa(1052, 135, 1137, 197), fa(1052, 284, 1137, 355, etat='roulant', volet=0.45, c_volet=(0.45, 0.3, 0.2)),
                                                  fa(1237, 284, 1317, 355)]),
                  cote=dict(),
                  arriere=dict(auto=False, ajouter=[dict(u0=u, u1=u + 1.0, z0=z, z1=z + 1.3) for u in (2.0, 6.5) for z in (5.0, 8.0)]
                               + [dict(u0=4.6, u1=5.2, z0=z, z1=z + 0.8) for z in (2.0, 5.3, 8.3)]),
                  cote_g=dict(auto=False, ajouter=[dict(u0=5.5, u1=6.4, z0=z, z1=z + 1.2) for z in (5.1, 8.1)]))
# fenêtre à grille (en haut à droite) : plan à part pour les barreaux
OUVERTURES['avant']['ajouter'].append(fa(1237, 135, 1317, 197))
HEROS = 'g'
DALLES = [dict(chemin=[(0, 0), (W, 0)], z=Zf(413), ep=Zf(413) - Zf(426), saillie=1.35, plan='avant')]   # auvent-dalle
for (a, b) in ((1043, 1146), (1230, 1327)):
    for (yh, ys) in ((127, 197), (278, 355)):
        DALLES.append(dict(chemin=[(X(a), 0), (X(b), 0)], z=Zf(yh), ep=0.16, saillie=0.22, plan='avant'))   # casquettes
        DALLES.append(dict(chemin=[(X(a + 2), 0), (X(b - 2), 0)], z=Zf(ys), ep=0.12, saillie=0.12, plan='avant'))   # appuis
AUVENTS = [dict(plan='avant', u0=X(864), u1=X(990), zh=Zf(444), zb=Zf(452), saillie=0.5, joue=Zf(452) - Zf(460)),
           dict(plan='avant', u0=X(996), u1=X(1135), zh=Zf(443), zb=Zf(458), saillie=0.9, joue=Zf(458) - Zf(473)),
           dict(plan='avant', u0=X(1230), u1=X(1369), zh=Zf(447), zb=Zf(468), saillie=0.85, joue=Zf(468) - Zf(481)),
           dict(plan='avant', u0=X(1138), u1=X(1222), zh=Zf(449), zb=Zf(456), saillie=0.35, joue=Zf(456) - Zf(463))]
COULEURS = dict(enduit=(0.82, 0.66, 0.5), beton=(0.76, 0.62, 0.47), toit=(0.62, 0.58, 0.52), fer=(0.12, 0.11, 0.1), bois=(0.3, 0.19, 0.12), terre=(0.55, 0.3, 0.2),
                plante=(0.2, 0.33, 0.14), gris=(0.22, 0.22, 0.22))
OBJETS = [('boite', W - 2.6, 4.0, 2.62, 2.0, ZT, 1.0),                               # édicule d'escalier
          ('boite', W - 2.66, 3.94, 2.74, 2.12, ZT + 1.0, 0.08, 'beton'),
          ('boite', X(956), -0.62, 0.55, 0.42, Z_BAL, 0.6, 'gris')]                   # climatiseur sur le balcon
for k in range(4):                                                                   # jardinières
    x0 = X(878) + k * 0.62
    OBJETS += [('boite', x0, -SV + 0.12, 0.5, 0.22, Z_BAL, 0.2, 'terre'), ('boite', x0 + 0.03, -SV + 0.14, 0.44, 0.18, Z_BAL + 0.2, 0.18, 'plante')]

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; ba = k['boite_axe']; up = np.array([0, 0, 1.0])
    # plafond de la loggia (dessous de l'oriel)
    face([(x, y, Z_LOG) for (x, y) in VOL], 'beton', None, -up)
    # joue droite de la loggia
    x0, x1 = XV - 0.12, XV
    face_plan([(x1, 0, Z_BAL), (x1, -SV, Z_BAL), (x1, -SV, Z_LOG), (x1, 0, Z_LOG)], 'joue', np.array([1, 0, 0.0]))
    face([(x0, 0, Z_BAL), (x0, -SV, Z_BAL), (x0, -SV, Z_LOG), (x0, 0, Z_LOG)], 'mur', None, np.array([-1, 0, 0.0]))
    face_plan([(x0, -SV, Z_BAL), (x1, -SV, Z_BAL), (x1, -SV, Z_LOG), (x0, -SV, Z_LOG)], 'avant', np.array([0, -1, 0.0]))
    # garde-corps à 4 lisses le long du balcon arrondi (ouvert à gauche, refermé sur la joue droite)
    ch = [(XV - 0.12, -SV + 0.05)] + [(RV + (RV - 0.05) * math.cos(math.radians(a)), -SV + RV + (RV - 0.05) * math.sin(math.radians(a)))
                                       for a in range(270, 179, -10)] + [(0.05, -0.1)]
    for f in (0.25, 0.5, 0.75, 1.0):
        z = Z_BAL + 0.62 * f
        for i in range(len(ch) - 1): ba(ch[i], ch[i + 1], z - 0.02, z + 0.02, 0.035, 'fer')
    for p in (ch[0], ch[len(ch) // 2], ch[-1]): ba((p[0] - 0.02, p[1]), (p[0] + 0.02, p[1]), Z_BAL, Z_BAL + 0.64, 0.04, 'fer')
    # panneau à claire-voie suspendu à gauche de la loggia + sa potence
    xa, xb, y = X(859), X(890), -SV + 0.2
    face_plan([(xa, y, Zf(331)), (xb, y, Zf(331)), (xb, y, Zf(262)), (xa, y, Zf(262))], 'avant', np.array([0, -1, 0.0]))
    face([(xa, y + 0.04, Zf(331)), (xb, y + 0.04, Zf(331)), (xb, y + 0.04, Zf(262)), (xa, y + 0.04, Zf(262))], 'bois', None, np.array([0, 1, 0.0]))
    ba((xa, y + 0.02), (xa + 1.6, y + 0.02), Zf(255), Zf(250), 0.05, 'bois')
    ba((xa + 1.6, y + 0.0), (xa + 1.6, y + 0.04), Zf(250), Zf(250) - 0.5, 0.05, 'bois')
    # vitrine en saillie de la 4e boutique (pans biais vitrés)
    A, B, Ao, Bo = (X(1227), 0), (X(1367) - 0.02, 0), (X(1242), -0.55), (X(1352), -0.55)
    zb, zh = 0.05, Zf(481)
    for (p, q) in ((A, Ao), (Ao, Bo), (Bo, B)):
        e = np.array(q, float) - np.array(p, float); n = np.array([e[1], -e[0], 0.0])
        face_plan([(*p, zb), (*q, zb), (*q, zh), (*p, zh)], 'avant', n)
    face([(*A, zh), (*B, zh), (*Bo, zh), (*Ao, zh)], 'beton', None, up)
    # deux paraboles sur le couronnement de l'oriel (diamètre 0,6 m, comme sur l'élévation)
    for (x, az) in ((X(898), 12), (X(940), -14)):
        y = -0.5; zb = ZT; zc = Zf(33); a = math.radians(az); dd = np.array([math.sin(a), -math.cos(a)])
        ba((x - 0.02, y), (x + 0.02, y), zb, zc - 0.05, 0.04, 'metal')
        ba((x, y), (x + dd[0] * 0.35, y + dd[1] * 0.35), zc - 0.02, zc + 0.02, 0.03, 'metal')
        dn = np.array([dd[0], dd[1], 0.25]); dn /= np.linalg.norm(dn); u = np.cross(dn, up); u /= np.linalg.norm(u); v = np.cross(u, dn)
        C = np.array([x + dd[0] * 0.12, y + dd[1] * 0.12, zc]); r = 0.3
        pts = [C + (u * math.cos(2 * math.pi * i / 12) + v * math.sin(2 * math.pi * i / 12)) * r for i in range(12)]
        face(pts, 'parabole', None, dn); face(pts, 'metal', None, -dn)
