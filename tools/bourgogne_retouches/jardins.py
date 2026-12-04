"""#8 et #11 (2026-11-26, l'utilisateur : « remplace le 8 par un jardin » ; « place un petit jardin ici avec des buissons qui
entourent le 11, aussi sur le 8, comme les buissons utilisés au McDo d'Aïn Diab ») : pelouse (herbe du McDo d'Aïn Diab,
assets/corniche_mcdo_grass.jpg), allées en dalles (college_idrissi_idrissi_pavers.png), massifs de terre plantés
d'Ixora (feuilles, fleurs), palmiers des Canaries (assets/plants/palmier_canaries_*.glb) et, sur tout le pourtour, la haie
taillée du McDo (assets/plants/haie_haute.glb, tools/build_hedge_ixora.py : cœur texturé + feuilles d'Ixora, ici le
lod1 éclairci à ~25 % des feuilles pour tenir < 60 000 triangles, 1,1 m de haut, ~1 m d'épaisseur, morceaux recalés
sur chaque côté), à 0,6 m du bord, ouverte de 2,6 m côté rue (entrée).
    blender -b --python tools/bourgogne_retouches/jardins.py -- 8|11  ->  assets/bourgogne_retouches/jardin_<n>.glb"""
import sys; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy
from commun import *
NUM = int(sys.argv[sys.argv.index('--') + 1])
bpy.ops.wm.read_factory_settings(use_empty=True); rnd = random.Random(NUM)
M = {'pelouse': mat('jd_pelouse', tex=R / 'assets/corniche_mcdo_grass.jpg', rough=.95),
     'dalles': mat('jd_dalles', tex=R / 'assets/college_idrissi_idrissi_pavers.png', rough=.8),
     'bordure': mat('jd_bordure_beton', tex=R / 'assets/hotel_cloture/tex/beton_cloture.jpg', rough=.9),
     'terre': mat('jd_terre_massif', tex=TEX / 'terre.jpg', rough=1.)}
g = Geo(M, {'pelouse': (3., 3.), 'dalles': (4., 4.), 'bordure': (2., 2.), 'terre': (3., 3.)})
P = poly(NUM, tol=(.8 if NUM == 8 else .05))
if aire(P) < 0: P = P[::-1]
c = P.mean(0)

# --------------------------------------------------------------- pelouse + bordure béton du pourtour
g.sol('pelouse', P, .03)
for i in range(len(P)):
    a, b = P[i], P[(i + 1) % len(P)]; n_in = interieur_normale(P, a, b)
    g.boite('bordure', W(a + n_in * .08, .04), W(b + n_in * .08, .04), UP, .16, .16)

# --------------------------------------------------------------- entrée côté rue, allées, massifs, palmiers
if NUM == 8:
    # côté sud (le long de la rue) : le côté dont le milieu a le plus grand y
    i_e = max(range(len(P)), key=lambda i: (P[i][1] + P[(i + 1) % len(P)][1]) / 2)
    e = (P[i_e] + P[(i_e + 1) % len(P)]) / 2
    ax = P[(i_e + 1) % len(P)] - P[i_e]; ax /= np.linalg.norm(ax); nrm = interieur_normale(P, P[i_e], P[(i_e + 1) % len(P)])
    prof = 8.0; centre = e + nrm * prof
    def rect_(p, q, w):
        t = (q - p) / np.linalg.norm(q - p); n = np.array([-t[1], t[0]]) * w / 2; return [p + n, q + n, q - n, p - n]
    g.sol('dalles', rect_(e - nrm * .1, centre, 2.4), .045)                                     # allée d'entrée
    g.sol('dalles', [centre + 3.2 * np.array([math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)]) for k in range(16)], .05)   # placette
    L_ = np.linalg.norm(P[(i_e + 1) % len(P)] - P[i_e]) / 2 - 4.5
    g.sol('dalles', rect_(centre - ax * L_, centre + ax * L_, 1.6), .046)                     # allée longue
    massifs = [centre + ax * s_ + nrm * o_ for s_, o_ in ((-14, -.5), (-6.5, 2.8), (6.5, 2.8), (14, -.5))]
    palmiers = [centre - ax * 10 + nrm * 3.0, centre + ax * 10 + nrm * 3.0, centre + ax * 19 - nrm * 2.2]
    taille_palm = ['petit', 'petit', 'jeune']
else:
    # croissant : entrée au milieu de l'arc (la rue), le côté droit (corde) est fermé
    corde_a, corde_b = P[np.argmax([np.linalg.norm(P[i] - P[(i + 1) % len(P)]) for i in range(len(P))])], None
    i_c = int(np.argmax([np.linalg.norm(P[i] - P[(i + 1) % len(P)]) for i in range(len(P))])); A_, B_ = P[i_c], P[(i_c + 1) % len(P)]
    t = (B_ - A_) / np.linalg.norm(B_ - A_); n = np.array([-t[1], t[0]])
    dist = [(q - A_).dot(n) for q in P]; sg = 1 if max(dist) > -min(dist) else -1
    e = P[int(np.argmax([sg * d for d in dist]))]; nrm = -sg * n                                  # vers l'intérieur (vers la corde)
    centre = e + nrm * 4.6; ax = t
    def rect_(p, q, w):
        tt = (q - p) / np.linalg.norm(q - p); nn = np.array([-tt[1], tt[0]]) * w / 2; return [p + nn, q + nn, q - nn, p - nn]
    g.sol('dalles', rect_(e - nrm * .1, centre, 2.2), .045)
    g.sol('dalles', [centre + 2.0 * np.array([math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)]) for k in range(16)], .05)
    massifs = [centre - ax * 6.5 + nrm * .3, centre + ax * 6.5 + nrm * .3]
    palmiers = [centre - ax * 10.5 + nrm * .8 * 0 + nrm * .2]
    taille_palm = ['jeune']
for m_ in massifs:                                                                            # massifs ovales en terre
    rx, ry = (2.2, 1.3) if NUM == 8 else (1.6, 1.0)
    pts = [m_ + ax * rx * math.cos(k * math.pi / 9) + nrm * ry * math.sin(k * math.pi / 9) for k in range(18)]
    g.sol('terre', pts, .06)
obs = g.objets('jardin%d_' % NUM)

# --------------------------------------------------------------- la haie taillée (gabarit éclairci)
haie = gabarit(R / 'assets/plants/haie_haute.glb', lambda nm: nm.startswith('lod1_'), 'haie_gabarit')
bm = bmesh.new(); bm.from_mesh(haie.data); bm.faces.ensure_lookup_table()
coeur_mat = [i for i, m_ in enumerate(haie.data.materials) if m_ and 'coeur' in m_.name]
vus, sup = set(), []
GARDE = .22 if NUM == 8 else .32
for f in bm.faces:                                                                            # îlots (cartes de feuilles)
    if f in vus or f.material_index in coeur_mat: continue
    il, pile = [], [f]
    while pile:
        x = pile.pop()
        if x in vus: continue
        vus.add(x); il.append(x)
        for e_ in x.edges:
            for y in e_.link_faces:
                if y not in vus: pile.append(y)
    if rnd.random() > GARDE: sup += il
bmesh.ops.delete(bm, geom=sup, context='FACES'); bm.to_mesh(haie.data); bm.free()
print('haie : morceau de 2 m à', sum(len(p.vertices) - 2 for p in haie.data.polygons), 'triangles')
Q = decale(P, .6); nq = len(Q); cum = [0.]
for i in range(nq): cum.append(cum[-1] + np.linalg.norm(Q[(i + 1) % nq] - Q[i]))
# abscisse de l'entrée sur le tracé de la haie
def proj(q):
    best = (1e9, 0)
    for i in range(nq):
        a, b = Q[i], Q[(i + 1) % nq]; L = np.linalg.norm(b - a); t = np.clip((q - a).dot(b - a) / L ** 2, 0, 1)
        d = np.linalg.norm(a + (b - a) * t - q); best = min(best, (d, cum[i] + t * L))
    return best[1]
se = proj(e); GAP = 1.3; npieces = 0
for i in range(nq):
    a, b = Q[i], Q[(i + 1) % nq]; L = np.linalg.norm(b - a); t = (b - a) / L
    ints = [(cum[i], cum[i + 1])]
    if cum[i] < se + GAP and se - GAP < cum[i + 1]: ints = [(cum[i], se - GAP), (se + GAP, cum[i + 1])]
    for s0, s1 in ints:
        if s1 - s0 < .4: continue
        k = max(1, math.ceil((s1 - s0) / 2.0)); l = (s1 - s0) / k
        for j in range(k):
            s = s0 + (j + .5) * l; p = a + t * (s - cum[i])
            pose(haie, p, 0, math.atan2(-t[1], t[0]), (l / 2 * 1.04, .72, rnd.uniform(.97, 1.03))); npieces += 1
print(npieces, 'morceaux de haie')

# --------------------------------------------------------------- Ixora dans les massifs, palmiers
ixo = gabarit(R / 'assets/plants/ixora.glb', lambda nm: nm.startswith('lod2_'), 'ixora_gabarit')
for m_ in massifs:
    for k in range(5 if NUM == 8 else 3):
        a_ = k * 2 * math.pi / 5 + rnd.uniform(0, .5); r_ = rnd.uniform(.2, .9)
        q = m_ + ax * math.cos(a_) * r_ * 1.4 + nrm * math.sin(a_) * r_ * .7
        s_ = rnd.uniform(1.5, 2.0); pose(ixo, q, .05, rnd.uniform(0, 6.28), (s_, s_, s_ * .9))
gabs = {}
for p, tl in zip(palmiers, taille_palm):
    if tl not in gabs: gabs[tl] = gabarit(R / ('assets/plants/palmier_canaries_%s.glb' % tl), lambda nm: nm.startswith('lod0_'), 'palmier_' + tl)
    pose(gabs[tl], p, .03, rnd.uniform(0, 6.28))
exporter(OUT / ('jardin_%d.glb' % NUM), cacher=[haie, ixo] + list(gabs.values()))
