"""Bordure abîmée comme celle du modèle de l'utilisateur (2026-11-27 midi, capture de road__avenue__street.glb entourée :
peinture écaillée en relief, éclats ; « le trottoir est toujours lisse »). Dans le modèle le relief vient de sa carte de
normales (éclats allongés le long de la bordure, surtout sur l'arête) et la couleur a des coulures sombres en pied.
Textures (u = 2 périodes = 2,58 m le long de la bordure, v = profil : 0 = pied de la face côté route, 1 = arrière du dessus ;
profil de bordures_jaunes.py : face 0..0,50, chanfrein 0,50..0,57, dessus 0,57..1) :
  - T_Bordure_JN_C (jaune uni, l'utilisateur : « tout en jaune ») et T_Bordure_RB_C (rouge / blanc, 0,645 m chacun) :
    éclats (peinture partie : béton gris, bord de peinture un peu plus clair), usure de l'arête, coulures / saleté en pied ;
  - T_Bordure_N : normales tirées de la hauteur (éclats en creux, grain du béton).
    python tools/trottoir_jaune/bordure_relief.py  -> assets/trottoir_jaune/"""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
O = 'C:/dev/game/assets/trottoir_jaune/'
W, H = 1024, 256
lin = lambda c: (np.asarray(c, float) / 255.0) ** 2.2
srgb = lambda l: (np.clip(l, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
rng = np.random.default_rng(31)
vv = (np.arange(H) + 0.5)[:, None] / H; uu = np.arange(W)[None, :]


def bruit(echelle, graine, amp=1.0):
    r = np.random.default_rng(graine).random((H // echelle + 3, W // echelle + 3))
    return zoom(r, echelle, order=3)[:H, :W] * amp


# --- éclats : taches allongées le long de la bordure (comme les normales du modèle), surtout sur l'arête (v 0,45..0,62)
ecl = np.zeros((H, W))
for k in range(46):
    if k < 26: vc = rng.uniform(0.44, 0.64)            # arête
    elif k < 38: vc = rng.uniform(0.05, 0.44)          # face
    else: vc = rng.uniform(0.64, 0.97)                 # dessus
    uc = rng.uniform(0, W); rx = rng.uniform(10, 55); ry = rng.uniform(4, 14)
    for du in (-W, 0, W):                              # répétable en u
        d = ((uu - uc - du) / rx) ** 2 + ((vv * H - vc * H) / ry) ** 2
        ecl = np.maximum(ecl, np.exp(-d * 1.6))
rug = bruit(4, 2) * 0.55 + bruit(2, 3) * 0.45
eclat = (ecl * (0.55 + 0.9 * rug)) > 0.55                                    # bord déchiqueté
bord = (gaussian_filter(eclat.astype(float), 1.2) > 0.08) & ~eclat           # lèvre de peinture autour
# --- usure fine de la peinture (petits points) et saleté en pied (coulures verticales, comme le modèle)
points = bruit(2, 7) > 0.86
coul = np.clip((0.30 - vv) / 0.30, 0, 1) * (0.5 + 0.8 * zoom(np.random.default_rng(8).random((H // 64 + 3, W // 3 + 3)), (64, 3), order=1)[:H, :W])
coul = np.clip(coul, 0, 1)
beton = lin((118, 116, 110)) * (0.75 + 0.5 * bruit(3, 9))[..., None]


def peindre(couleurs, nom):
    n = len(couleurs); A = np.zeros((H, W, 3))
    for i, c in enumerate(couleurs):
        A[:, i * W // n:(i + 1) * W // n] = lin(c)
    A *= (0.90 + 0.10 * bruit(8, 5))[..., None]
    A[points] = A[points] * 0.75 + beton[points] * 0.25
    A[bord] *= 1.12
    A[eclat] = beton[eclat] * 0.8
    A *= (1 - 0.65 * coul)[..., None]; A += (lin((40, 32, 22)) * 0.5 * coul[..., None])
    Image.fromarray(srgb(A)).save(O + nom + '.png')


peindre([(214, 147, 0)], 'T_Bordure_JN_C')
peindre([(196, 32, 30), (232, 232, 226)] * 2, 'T_Bordure_RB_C')             # 2 périodes = 4 bandes de 0,645 m
# --- hauteur -> normales (éclats en creux de ~3 mm, lèvre, grain)
h = -1.0 * eclat + 0.25 * bord + 0.10 * bruit(2, 11) + 0.05 * bruit(1, 12)
h = gaussian_filter(h, 0.8)
gy, gx = np.gradient(h); s = 2.2
N = np.dstack([-gx * s, gy * s, np.ones_like(h)])                            # vert en convention DirectX (Unreal)
N /= np.linalg.norm(N, axis=2, keepdims=True)
Image.fromarray(((N * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(O + 'T_Bordure_N.png')
print('éclats', int(eclat.sum()), 'px ;', 'textures écrites')
