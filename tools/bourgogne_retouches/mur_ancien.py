"""#18 (2026-11-26, l'utilisateur : « place un mur ancien comme sur la photo avec une porte, place la maison à arcades à
l'intérieur ») : d'après sa photo (C:/Users/anass/Pictures/Image ChatGPT 26 nov. 2026, 18_37_34.png) : mur à la chaux
blanc cassé sale de 2,8 m (enduit découpé dans la photo, tex/mur_photo.jpg), épaisseur 0,3 m, chaperon plat ; une porte
en bois écaillé gris-blanc (tex/porte_photo.jpg, 1,4 x 2,5 m) dans un encadrement en saillie un peu plus haut que le mur
(piliers + linteau + dalle, 3,3 m). Le mur fait le tour du polygone #18 (fermé, face extérieure sur la limite) ; la
porte est au milieu du côté le plus long qui donne sur la RUE (côté nord sur la carte : au sud de #18 il n'y a que des
immeubles ; PORTE=sud pour l'autre grand côté). Sol intérieur en terre battue avec herbes (tex/terre.jpg + touffes
assets/plants/grass_patch_0.glb), hors de l'emprise de la maison à arcades (27,4 x 8,9 m au centre, + 1,5 m).
    blender -b --python tools/bourgogne_retouches/mur_ancien.py  ->  assets/bourgogne_retouches/mur_ancien_18.glb"""
import sys, os; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy
from commun import *
bpy.ops.wm.read_factory_settings(use_empty=True); rnd = random.Random(18)
M = {'mur': mat('ma_enduit_chaux_sale', tex=TEX / 'mur_photo.jpg', rough=.95),
     'chaperon': mat('ma_chaperon', (228, 224, 214), .9, tex=R / 'assets/hotel_cloture/tex/beton_cloture.jpg'),
     'porte': mat('ma_porte_bois_ecaille', tex=TEX / 'porte_photo.jpg', rough=.85),
     'terre': mat('ma_terre_battue', tex=TEX / 'terre.jpg', rough=1.)}
g = Geo(M, {'mur': (4.4, 2.8), 'chaperon': (2., 2.), 'terre': (9., 9.)})
P = poly(18, tol=1.0)
if aire(P) < 0: P = P[::-1]
print('coins', P.round(1).tolist())
H, EP = 2.8, .3; Q = decale(P, EP / 2); n = len(Q)
cotes = [(i, Q[i], Q[(i + 1) % n]) for i in range(n)]
moy_y = lambda c: (c[1][1] + c[2][1]) / 2
longs = sorted(cotes, key=lambda c: -np.linalg.norm(c[2] - c[1]))[:2]
ip, pa, pb = (min if os.environ.get('PORTE', 'nord') == 'nord' else max)(longs, key=moy_y)
Lp = np.linalg.norm(pb - pa); sd = Lp / 2; LP = 1.4                     # porte au milieu du côté
print('porte sur le côté', ip, pa.round(1), pb.round(1))
for i, a, b in cotes:
    L = np.linalg.norm(b - a); t = (b - a) / L; a2, b2 = a - t * EP / 2, b + t * EP / 2   # (coins fermés)
    morceaux = [(a2, b2)] if i != ip else [(a2, a + t * (sd - LP / 2 - .55)), (a + t * (sd + LP / 2 + .55), b2)]
    for p, q in morceaux:
        g.mur('mur', p, q, -.1, H, EP)
        g.mur('chaperon', p - t * .04, q + t * .04, H, H + .07, EP + .08, dessous=True)
# encadrement de la porte (en saillie de 0,1 m de chaque côté, plus haut que le mur)
a, b = pa, pb; t = (b - a) / Lp; c0 = a + t * sd
for s0, s1 in ((-LP / 2 - .6, -LP / 2), (LP / 2, LP / 2 + .6)):          # piliers
    g.mur('mur', c0 + t * s0, c0 + t * s1, -.1, 3.15, EP + .2)
g.mur('mur', c0 - t * LP / 2, c0 + t * LP / 2, 2.55, 3.15, EP + .2, bouts=False, dessous=True)   # linteau
g.mur('chaperon', c0 - t * (LP / 2 + .68), c0 + t * (LP / 2 + .68), 3.15, 3.27, EP + .36, dessous=True)   # dalle
g.mur('chaperon', c0 - t * (LP / 2 + .62), c0 + t * (LP / 2 + .62), 3.27, 3.33, EP + .26)
nrm = np.array([-t[1], t[0]])
for sg in (1, -1):                                                         # la porte (deux faces) en retrait de 5 cm
    o = nrm * sg * .05; p0, p1 = c0 - t * LP / 2 + o, c0 + t * LP / 2 + o
    f = [W(p0, 0), W(p1, 0), W(p1, 2.55), W(p0, 2.55)]; uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    nz = np.cross(f[1] - f[0], f[3] - f[0]); want = np.array([nrm[0], -nrm[1], 0]) * sg
    if nz.dot(want) < 0: f, uv = [f[1], f[0], f[3], f[2]], [(1, 0), (0, 0), (0, 1), (1, 1)]
    g.face('porte', f, uv)
g.sol('terre', decale(P, EP), .03)                                         # terre battue
g.objets('mur_ancien_')
# touffes d'herbe, le long des murs, hors de la maison
gr = gabarit(R / 'assets/plants/grass_patch_0.glb', lambda nm: nm.startswith('lod0_'), 'herbe')
ctr = P.mean(0); ax = t; ny = np.array([-ax[1], ax[0]])
def libre(q):
    d = q - ctr; return abs(d.dot(ax)) > 13.7 + 1.0 or abs(d.dot(ny)) > 4.45 + 1.0
I = decale(P, 1.6); m_ = 0; essais = 0
while m_ < 8 and essais < 200:
    essais += 1; k = rnd.randrange(len(I)); q = I[k] + (I[(k + 1) % len(I)] - I[k]) * rnd.random()
    if not libre(q) or np.linalg.norm(q - c0) < 3: continue
    s_ = rnd.uniform(.45, .7); pose(gr, q, 0, rnd.uniform(0, 6.28), (s_, s_, s_ * rnd.uniform(.7, 1.1))); m_ += 1
exporter(OUT / 'mur_ancien_18.glb', cacher=[gr])
