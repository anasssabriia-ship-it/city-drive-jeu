"""Rangée de 5 immeubles modernes mitoyens (photo de face de l'utilisateur, 2026-12-03, « génère ce bâtiment avec une grosse
fidélité, change les noms des magasins ») : assets/zerktouni/planches/rangee_vitree.png (1448 x 1086), enseignes renommées
par tools/rangee_vitree/enseignes.py (Flouss Plus, AMANA, Café Atlas). De gauche à droite :
  1. R+7 blanc à panneaux (partie gauche plus basse sous un garde-corps, édicule), puis colonne de verre miroir en saillie
     couronnée d'un attique vitré ;
  2. R+8 bardage gris (caisson plein en haut, loggias vitrées en creux à gauche) ;
  3. R+8 pierre beige, corniche, fenêtres à garde-corps à barres, socle de boutiques à pilastres ;
  4. R+6 gris clair + 2 niveaux en retrait (attique à garde-corps, dalle-auvent), colonne de balcons vitrés à droite,
     enseigne orange « Flouss Plus » ;
  5. angle granit violet et brun : bow-window vitré en saillie, pan coupé rayé à droite, couronnement vitré sous une
     grande dalle-auvent, enseignes bleues « AMANA » et « Café Atlas ».
Une seule échelle : 27 px/m (étages ~80 px = 3,0 m, rez-de-chaussée 4,4 m) ; sol de la photo en y = 1035 px.
Pas de vue de côté / arrière : pignons et arrières en enduit / bardage pris sur la photo (tuiles), quelques fenêtres."""
S = 27.0; G = 1035
X = lambda px: (px - 19) / S
Z = lambda py: (G - py) / S
HEROS = 'd'
D1, D2, D3, D4, D5 = 13.0, 14.0, 15.0, 14.0, 16.0
x1g, x2, x3, x4, x5, x5c, x5e = X(188), X(290), X(466), X(822), X(1030), X(1345), X(1420)
H1 = Z(404); H1b = Z(342); H1v = Z(331); H1vb = Z(420); H2 = Z(278); H3 = Z(262); H4 = Z(455); H4a = Z(300); H4t = Z(285)
H5 = Z(232); H5t = Z(178)
CH = (X(1420) - X(1345))                    # pan coupé : 2,8 m de large vu de face -> 45° (2,8 m en x et en y)

TEXTURES = dict(
    b1=dict(rect=(19, 342, 188, G), l=x1g, h=H1b, px_m=40),
    b1g=dict(rect=(165, 331, 290, G), l=(290 - 165) / S, h=H1v, px_m=40),
    b2=dict(rect=(290, 278, 466, G), l=x3 - x2, h=H2, px_m=40),
    b3=dict(rect=(466, 262, 822, G), l=x4 - x3, h=H3, px_m=40),
    b4=dict(rect=(822, 265, 1062, G), l=X(1062) - x4, h=Z(265), px_m=40),
    b5=dict(rect=(1030, 168, 1345, G), l=x5c - x5, h=Z(168), px_m=40),
    b5c=dict(rect=(1345, 168, 1420, G), l=CH * 1.4142, h=Z(168), px_m=40),
    mur1=dict(rect=(22, 600, 46, 650), l=24 / S, h=50 / S, px_m=40),
    mur2=dict(rect=(305, 420, 350, 470), l=45 / S, h=50 / S, px_m=40),
    mur3=dict(rect=(700, 560, 732, 640), l=32 / S, h=80 / S, px_m=40),
    mur4=dict(rect=(832, 480, 846, 520), l=14 / S, h=40 / S, px_m=40),
    mur5=dict(rect=(1352, 440, 1372, 480), l=20 / S, h=40 / S, px_m=40),
    cote5=dict(rect=(1345, 400, 1420, 840), l=CH * 1.4142, h=440 / S, px_m=40),
    mur=dict(rect=(783, 560, 805, 600), l=22 / S, h=40 / S, px_m=40),
    toit=dict(rect=(305, 420, 350, 470), l=4.0, h=4.0, px_m=24))
ECHELLES = dict(toit=4.0, mur=1.5)

def _tuile(nom, o, d, l, h): return dict(tex=nom, o=o, d=d, l=l, z0=0, z1=h)
T = lambda k: (TEXTURES[k]['l'], TEXTURES[k]['h'])
PLANS = dict(
    b1=dict(o=(0, 0), d=(1, 0), l=x1g, z0=0, z1=H1b),
    b1g=dict(o=(X(165), -0.9), d=(1, 0), l=(290 - 165) / S, z0=0, z1=H1v),
    b2=dict(o=(x2, 0), d=(1, 0), l=x3 - x2, z0=0, z1=H2),
    b3=dict(o=(x3, 0), d=(1, 0), l=x4 - x3, z0=0, z1=H3),
    b4=dict(o=(x4, 0), d=(1, 0), l=X(1062) - x4, z0=0, z1=Z(265)),
    b4a=dict(tex='b4', o=(x4, 1.4), d=(1, 0), l=X(1062) - x4, z0=0, z1=Z(265)),
    b5=dict(o=(x5, 0), d=(1, 0), l=x5c - x5, z0=0, z1=Z(168)),
    b5c=dict(o=(x5c, 0), d=(0.7071, 0.7071), l=CH * 1.4142, z0=0, z1=Z(168)),
    # pignons et arrières (tuiles d'enduit / bardage de la photo)
    pg1=_tuile('mur1', (0, D1), (0, -1), *T('mur1')), ar1=_tuile('mur1', (x1g, D1), (-1, 0), *T('mur1')),
    ar1g=_tuile('mur1', (x2, D1), (-1, 0), *T('mur1')),
    ar2=_tuile('mur2', (x3, D2), (-1, 0), *T('mur2')), pg2=_tuile('mur2', (x2, D2), (0, -1), *T('mur2')),
    ar3=_tuile('mur3', (x4, D3), (-1, 0), *T('mur3')), pg3=_tuile('mur3', (x3, D3), (0, -1), *T('mur3')),
    pg3d=_tuile('mur3', (x4, 0), (0, 1), *T('mur3')),
    ar4=_tuile('mur4', (x5, D4), (-1, 0), *T('mur4')),
    ar5=_tuile('mur5', (x5e, D5), (-1, 0), *T('mur5')), cd5=_tuile('cote5', (x5e, CH), (0, 1), CH * 1.4142, 440 / S),
    pg5=_tuile('mur5', (x5, D5), (0, -1), *T('mur5')))

# ---------------------------------------------------------------- volumes
import math as _m
RC = 1.7                                    # colonne de verre : angle gauche courbe (quart d'ellipse 1,7 m x 0,9 m), cf. photo
COL = [(x1g + RC - RC * _m.cos(_m.radians(a)), -0.9 * _m.sin(_m.radians(a))) for a in range(0, 91, 10)]
MURS = [
    # 1. blanc : partie basse gauche + partie droite, édicule sur le toit (au nu de la façade, comme sur la photo)
    dict(sol=[(0, 0), (x1g, 0), (x1g, D1), (0, D1)], z0=0, z1=H1, plans=['b1', None, 'ar1', 'pg1'], toit=dict(z=H1 - 0.5)),
    dict(sol=[(X(100), 0), (X(165), 0), (X(165), 4.0), (X(100), 4.0)], z0=H1 - 0.5, z1=H1b, plans=['b1', 'pg1', 'pg1', 'pg1'], toit=dict(z=H1b - 0.2)),
    # colonne de verre en saillie de 0,9 m + attique vitré
    dict(sol=COL + [(x2, -0.9), (x2, D1), (x1g, D1)], z0=0, z1=H1vb, plans=['b1g'] * (len(COL) - 1) + ['b1g', None, 'ar1g', None], toit=dict(z=H1vb - 0.3)),
    dict(sol=[(X(165), -0.9), (X(281), -0.9), (X(281), 6.0), (X(165), 6.0)], z0=H1vb - 0.3, z1=H1v, plans=['b1g', 'pg1', 'pg1', 'pg1'], toit=dict(z=H1v - 0.3)),
    # 2. bardage gris
    dict(sol=[(x2, 0), (x3, 0), (x3, D2), (x2, D2)], z0=0, z1=H2, plans=['b2', None, 'ar2', 'pg2'], toit=dict(z=H2 - 0.6)),
    # 3. pierre beige
    dict(sol=[(x3, 0), (x4, 0), (x4, D3), (x3, D3)], z0=0, z1=H3, plans=['b3', 'pg3d', 'ar3', 'pg3'], toit=dict(z=H3 - 0.7)),
    # 4. gris clair : corps R+6 puis attique en retrait de 1,4 m
    dict(sol=[(x4, 0), (x5, 0), (x5, D4), (x4, D4)], z0=0, z1=H4, plans=['b4', None, 'ar4', None], toit=dict(z=H4 - 0.15, acrotere=False)),
    dict(sol=[(X(830), 1.4), (x5, 1.4), (x5, D4), (X(830), D4)], z0=H4 - 0.15, z1=H4a, plans=['b4a', None, 'ar4', None], toit=dict(z=H4a - 0.1, acrotere=False)),
    # 5. angle granit : corps + pan coupé à 45° ; dalle-auvent épaisse en couronnement
    dict(sol=[(x5, 0), (x5c, 0), (x5c + CH, CH), (x5e, D5), (x5, D5)], z0=0, z1=H5, plans=['b5', 'b5c', 'cd5', 'ar5', 'pg5'], toit=dict(z=H5 - 0.2, acrotere=False)),
]
def _t(u0, z0, u1, z1, p): return (u0, z0, u1, z1, p)
U = lambda px, o: (px - o) / S
R1 = [_t(0, 0, U(100, 19), Z(915), -0.3), _t(U(100, 19), 0, x1g, Z(915), -0.3),        # boutiques du rez-de-chaussée
      _t(0, Z(915), x1g, Z(905), 0.12)]
R1g = [_t(U(188, 165), 0, U(290, 165), Z(915), -0.6)]                                  # hall vitré sous la colonne de verre
R2 = [_t(U(300, 290), Z(900), U(386, 290), Z(540), -1.1),                             # loggias vitrées en creux (gauche)
      _t(U(415, 290), Z(900), U(462, 290), Z(715), -0.6),                             # baies d'angle en creux (droite)
      _t(U(300, 290), Z(545), U(462, 290), Z(300), 0.25),                             # caisson plein du haut, en saillie
      _t(0, 0, x3 - x2, Z(915), -0.3)]
R3 = [_t(0, Z(282), x4 - x3, H3, 0.35),                                               # corniche
      _t(0, Z(900), x4 - x3, Z(878), 0.3),                                            # bandeau au-dessus des boutiques
      _t(U(485, 466), 0, U(800, 466), Z(900), -0.25)]                                 # devantures entre les pilastres
for a in (520, 557, 612, 648, 700, 745):                                              # pilastres du socle (au nu)
    R3.append(_t(U(a, 466), 0, U(a + 12, 466), Z(900), 0.0))
R4 = [_t(0, 0, U(1030, 822), Z(845), -0.4),                                           # rez-de-chaussée vitré
      _t(U(832, 822), Z(948), U(990, 822), Z(913), 0.25)]                             # enseigne orange « Flouss Plus »
R5 = [_t(U(1265, 1030), Z(835), U(1345, 1030), Z(395), 0.85),                         # bow-window vitré
      _t(U(1075, 1030), Z(395), U(1345, 1030), Z(232), -0.5),                         # couronnement vitré en retrait
      _t(U(1075, 1030), 0, U(1345, 1030), Z(845), -0.4),                              # boutiques
      _t(U(1080, 1030), Z(950), U(1163, 1030), Z(915), 0.3),                          # enseigne « AMANA » (sur le retrait)
      _t(U(1179, 1030), Z(950), U(1345, 1030), Z(915), 0.3)]                          # enseigne « Café Atlas »
RELIEFS = dict(b1=R1, b1g=R1g, b2=R2, b3=R3, b4=R4, b5=R5)

DALLES = []
for py in (528, 615, 700, 785):                                                       # balcons vitrés de l'immeuble 4
    DALLES.append(dict(chemin=[(X(990), 0), (X(1060), 0)], z=Z(py + 22), ep=0.22, saillie=1.1, plan='b4', gc=dict(h=0.95, style='plein')))
DALLES.append(dict(chemin=[(X(832), 0), (X(1060), 0)], z=H4 - 0.15, ep=0.3, saillie=0.4, plan='b4'))     # nez de la terrasse de l'attique
DALLES.append(dict(chemin=[(X(832), 1.4), (x5, 1.4)], z=H4t - 0.55, ep=0.55, saillie=1.6, plan='b4a'))      # dalle-auvent de l'attique
DALLES.append(dict(chemin=[(X(1075), 0), (X(1345), 0)], z=Z(395), ep=0.28, saillie=0.9, plan='b5', gc=dict(h=0.75, style='tubes')))
DALLES.append(dict(chemin=[(X(1265), -0.85), (X(1345), -0.85)], z=Z(470), ep=0.2, saillie=0.6, plan='b5', gc=dict(h=0.8, style='tubes')))
GARDE_CORPS = [dict(chemin=[(X(25), 0.15), (X(100), 0.15)], z=H1 - 0.5, h=0.75, style='tubes'),            # toit de l'immeuble 1
               dict(chemin=[(X(832), 1.0), (x5, 1.0)], z=H4 - 0.15, h=0.95, style='plein'),                # terrasse de l'attique 4
               dict(chemin=[(X(840), 0.4), (x5, 0.4)], z=H4t, h=0.55, style='tubes'),                       # toit de l'attique 4
               dict(chemin=[(X(1035), -0.2), (X(1425), -0.2)], z=H5t, h=0.5, style='tubes')]
AUVENTS = []

COULEURS = dict(metal=(0.35, 0.36, 0.37), verre=(0.16, 0.22, 0.28), toit=(0.62, 0.6, 0.58), enduit=(0.84, 0.84, 0.84),
                beton=(0.75, 0.74, 0.72), blanc=(0.9, 0.9, 0.9))
OBJETS = [('boite', X(40), D1 - 4.5, 3.0, 3.0, H1 - 0.5, 1.2, 'beton'),                          # groupes de clim sur les toits
          ('boite', X(560), D3 - 6.0, 4.0, 3.5, H3 - 0.7, 2.6, 'blanc'), ('boite', X(560) - 0.05, D3 - 6.05, 4.1, 3.6, H3 + 1.9, 0.1, 'beton'),
          ('boite', X(350), D2 - 5.0, 3.2, 3.0, H2 - 0.6, 2.4, 'blanc'),
          ('cylindre', X(700), D3 - 2.5, 0.6, H3 - 0.7, 1.2, 'blanc'), ('cylindre', X(740), D3 - 2.5, 0.6, H3 - 0.7, 1.2, 'blanc'),
          ('boite', X(1180), D5 - 6.0, 4.0, 3.0, H5t, 1.5, 'blanc'), ('antenne', X(1300), D5 - 4.0, H5t, 3.0)]

def EXTRA(k):
    """Dalle-auvent épaisse du couronnement de l'immeuble 5 (bandeau blanc 168-232 px), débordant de 0,6 m devant et sur
    le pan coupé, texturée avec la photo (projection plane de la façade)."""
    z0, z1 = H5, H5t
    pts = [(X(1015), -0.6), (x5c + 0.25, -0.6), (x5e + 0.6, CH - 0.1), (x5e + 0.6, D5 - 0.3), (X(1015), D5 - 0.3)]
    for (a, b) in zip(pts, pts[1:] + pts[:1]):                                       # joues verticales
        k['face_plan']([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], 'b5', (b[1] - a[1], a[0] - b[0], 0))
    k['face']([(p[0], p[1], z1) for p in pts], 'toit', None, (0, 0, 1))
    k['face']([(p[0], p[1], z0) for p in reversed(pts)], 'blanc', None, (0, 0, -1))

VERRES = []   # garde-corps vitrés : (a, b, z, h) -> panneau de verre clair + main courante (le kit ne dessine rien en 'plein')
for py in (528, 615, 700, 785):
    z = Z(py + 22) + 0.22
    VERRES += [((X(990), -1.08), (X(1060), -1.08), z, 0.95), ((X(990), -1.08), (X(990), 0), z, 0.95), ((X(1060), -1.08), (X(1060), 0), z, 0.95)]
VERRES.append(((X(832), 1.0), (x5, 1.0), H4 - 0.15, 0.95))
COULEURS['verre_gc'] = (0.47, 0.56, 0.6)
_EXTRA0 = EXTRA
def EXTRA(k):
    _EXTRA0(k)
    for (a, b, z, h) in VERRES:
        k['boite_axe'](a, b, z, z + h - 0.05, 0.02, 'verre_gc')
        k['boite_axe'](a, b, z + h - 0.05, z + h, 0.05, 'metal')

# vraies fenêtres (menuiseries modélisées) placées à la main d'après la photo (la détection automatique prenait les
# garde-corps à barres pour des volets roulants et ratait la moitié des baies de la pierre beige)
def _fen(o, cols, rows):
    return [dict(u0=(a - o) / S, z0=Z(yb), u1=(b - o) / S, z1=Z(yt), etat='vitre') for (yt, yb) in rows for (a, b) in cols]
OUVERTURES = dict(
    b1=dict(auto=False, ajouter=_fen(19, [(46, 91), (127, 168)], [(446, 481), (527, 558), (604, 636), (678, 711), (762, 792), (840, 873)])))
# (2026-12-03, l'utilisateur : « la réflexion doit être naturelle ») : vraies fenêtres à vrai verre PBR partout
# (tools/menuiseries : rugosité 0,04), garde-corps à barres horizontales devant le bas de chaque baie, comme sur la photo.
for _pl, _o, _cols, _rows in (('b3', 466, [(500, 582), (608, 690), (737, 792)], [(305, 361), (389, 447), (472, 528), (554, 623), (653, 704), (732, 788), (816, 872)]),
                              ('b4', 822, [(859, 902), (928, 971)], [(492, 556), (579, 641), (665, 729), (752, 812)]),
                              ('b5', 1030, [(1106, 1159), (1185, 1238)], [(423, 486), (513, 573), (602, 664), (688, 753), (777, 839)])):
    OUVERTURES[_pl] = dict(auto=False, ajouter=_fen(_o, _cols, _rows), cadre=(0.32, 0.34, 0.36))
    for (_yt, _yb) in _rows:
        for (_a, _b) in _cols:
            GARDE_CORPS.append(dict(chemin=[(X(_a) + 0.05, -0.06), (X(_b) - 0.05, -0.06)], z=Z(_yb), h=0.55, style='tubes'))

# ---------------------------------------------------------------- murs-rideaux en vrai verre (2026-12-03)
# l'utilisateur : « t'as mis la réflexion sur les vitres, il faut que la réflexion soit naturelle » : les grandes surfaces
# vitrées de la photo (colonne de verre courbe, attique vitré, sommet vitré et bow-window de l'angle, loggias) reçoivent un
# vrai vitrage PBR (reflets du ciel / de la ville par le moteur) posé 2 cm devant la photo, avec meneaux et traverses alu.
COULEURS['verre_rideau'] = (0.03, 0.055, 0.065)
COULEURS['meneau'] = (0.55, 0.57, 0.6)
RIDEAUX = [  # (chemin au sol, z0, z1, pas des meneaux m, pas des traverses m)
    ([(p[0], p[1] - 0.03) for p in COL] + [(x2, -0.93)], Z(915), H1vb - 0.3, 1.25, 80 / S),        # colonne de verre courbe
    ([(X(165), -0.93), (X(281), -0.93)], H1vb - 0.3, H1v - 0.15, 1.1, 1.6),                         # attique vitré
    ([(X(300), -1.05), (X(386), -1.05)], Z(900), Z(540), 1.6, 3.0),                                 # loggias de l'immeuble 2
    ([(X(1075), -0.47), (X(1345), -0.47)], Z(395), Z(232) - 0.1, 1.45, 2.0),                        # sommet vitré de l'angle
    ([(X(1265), 0.0), (X(1265), -0.87), (X(1345), -0.87), (X(1345), 0.0)], Z(835), Z(395), 1.0, 88 / S)]   # bow-window
_EXTRA1 = EXTRA
def EXTRA(k):
    _EXTRA1(k)
    np = k['np']
    for (ch, z0, z1, pas, pz) in RIDEAUX:
        P = [np.array(c, float) for c in ch]; seg = [np.linalg.norm(b - a) for a, b in zip(P, P[1:])]; Lt = sum(seg)
        for a, b, L in zip(P, P[1:], seg):
            if L < 1e-3: continue
            e = (b - a) / L; n = np.array([e[1], -e[0]])
            k['face']([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], 'verre_rideau', None, np.array([n[0], n[1], 0.0]))
            z = z0
            while z <= z1 + 1e-3:                                                         # traverses (une par niveau)
                k['boite_axe'](a - n * 0.05, b - n * 0.05, z - 0.05, z + 0.05, 0.1, 'meneau'); z += pz
            k['boite_axe'](a - n * 0.05, b - n * 0.05, z1 - 0.05, z1 + 0.05, 0.1, 'meneau')
        m = max(1, int(round(Lt / pas)))                                                  # meneaux réguliers le long du chemin
        for t in range(m + 1):
            s_ = Lt * t / m
            for a, b, L in zip(P, P[1:], seg):
                if s_ <= L + 1e-6 or (a is P[-2]):
                    e = (b - a) / max(L, 1e-6); n = np.array([e[1], -e[0]]); q = a + e * min(s_, L) - n * 0.05
                    k['boite_axe'](q - e * 0.035, q + e * 0.035, z0, z1, 0.1, 'meneau'); break
                s_ -= L
    import bpy
    for mt in bpy.data.materials:                                                         # vitrage : reflets nets
        if mt.name.startswith('verre_rideau') and mt.use_nodes:
            b = mt.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Roughness'].default_value = 0.04; b.inputs['Specular IOR Level'].default_value = 0.6
