# (2026-12-01, étape personnage P2) masques de la texture de morocco (atlas unique 1024) reconnus à la couleur ET à la
# position 3D de chaque texel (maillage rasterisé dans l'UV) : peau, cheveux, barbe, yeux, zones brillantes du visage
# (front, arête du nez, pommettes), cavités. Sorties dans tex/ ; aperçu masques_apercu.png
import numpy as np, os
from PIL import Image
from scipy import ndimage as nd
from glb_lire import lire, rasteriser
ICI = os.path.dirname(os.path.abspath(__file__))
GLB = 'C:/dev/game/assets/characters/morocco/morocco_tissu.glb'
m = lire(GLB)['model']
im = Image.open(os.path.join(ICI, 'tex/texture_diffuse.jpg')).convert('RGB')
D = np.asarray(im).astype(np.float32) / 255; H, W = D.shape[:2]
hsv = np.asarray(im.convert('HSV')).astype(np.float32) / 255
cache = os.path.join(ICI, 'raster.npz')
if os.path.exists(cache): z = np.load(cache); pos, nor, tri = z['pos'], z['nor'], z['tri']
else:
    pos, nor, tri = rasteriser(m['P'], m['N'], m['UV'], m['I'], W, H); np.savez_compressed(cache, pos=pos, nor=nor, tri=tri)
occ = tri >= 0
x, y, zz = pos[..., 0], pos[..., 1], pos[..., 2]
# repère du visage (la tête est tournée d'environ 20° vers -x) : a = latéral, dd = vers l'avant, depuis le centre de la tête
C0 = np.array([-0.02, 1.70, 0.02]); F = np.array([-0.3519, 0., 0.9360]); R = np.array([0.9360, 0., 0.3519])
a = (pos - C0) @ R; dd = (pos - C0) @ F
h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
tete = occ & (y > 1.555)
# peau : teinte orangée, assez claire ; le rouge du maillot (sat > 0,8, teinte < 0,04) et le vert exclus
peau = occ & (h > 0.025) & (h < 0.13) & (s > 0.15) & (s < 0.80) & (v > 0.20)
peau |= occ & tete & (h > 0.0) & (h < 0.13) & (s > 0.15) & (v > 0.30) & (s < 0.85)
peau = nd.binary_closing(peau, iterations=2) & occ
peau = nd.binary_opening(peau, iterations=1)
# sombre sur la tête : cheveux en haut / derrière, barbe en bas devant
sombre = tete & (v < 0.16)
face_avant = dd > 0.04
barbe = sombre & (y < 1.648) & face_avant
cheveux = sombre & ~barbe & ((y > 1.722) | (dd < 0.03))
cheveux = nd.binary_closing(cheveux, iterations=2) & tete & ~(peau & (v > 0.3))
barbe = nd.binary_closing(barbe, iterations=1) & tete & ~cheveux
# yeux : devant, à hauteur des yeux, texels clairs peu saturés (blanc) ou très sombres (iris) au milieu de la peau
yeux_zone = tete & (dd > 0.07) & (np.abs(y - 1.686) < 0.009) & (np.minimum(np.abs(a + 0.035), np.abs(a - 0.031)) < 0.016)
yeux = yeux_zone & (((s < 0.25) & (v > 0.45)) | (v < 0.25))
yeux = nd.binary_dilation(yeux, iterations=1) & yeux_zone
# zones brillantes : front, arête du nez, pommettes, menton (gaussiennes en 3D)
def g(ca, cy, r): return np.exp(-(((a - ca) ** 2 + (y - cy) ** 2) / (2 * r * r)))
avant = np.clip((dd - 0.05) / 0.04, 0, 1)
brille = np.maximum.reduce([g(0, 1.715, 0.022), g(0, 1.675, 0.009), g(0, 1.655, 0.011),
                            g(-0.047, 1.664, 0.013), g(0.043, 1.664, 0.013), g(0, 1.588, 0.012)]) * avant
brille = np.clip(brille * 1.15, 0, 1) * peau
# cavités : concavité locale du maillage (sommet vs moyenne des voisins), interpolée dans l'UV
P, I = m['P'].astype(np.float64), m['I'].reshape(-1, 3)
cle = np.round(P, 5); u, inv = np.unique(cle, axis=0, return_inverse=True); inv = inv.ravel()
som = np.zeros((len(u), 3)); cnt = np.zeros(len(u))
for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
    np.add.at(som, inv[I[:, a]], u[inv[I[:, b]]]); np.add.at(cnt, inv[I[:, a]], 1)
Nn = np.zeros((len(u), 3)); np.add.at(Nn, inv, m['N']); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
conc = ((som / cnt[:, None] - u) * Nn).sum(1)   # > 0 : creux
conc_v = conc[inv]
T = I; cav = np.zeros((H, W), np.float32)
# interpolation simple : valeur moyenne du triangle du texel
cav_t = conc_v[T].mean(1)
cav[occ] = cav_t[tri[occ]]
cav = nd.gaussian_filter(cav, 2.0)
cavite = np.clip(cav / 0.004, 0, 1)   # 4 mm de creux = cavité pleine
np.savez_compressed(os.path.join(ICI, 'masques.npz'), peau=peau, cheveux=cheveux, barbe=barbe, yeux=yeux, brille=brille, cavite=cavite)
ap = np.zeros((H, W, 3), np.float32)
ap[peau] = [0.9, 0.6, 0.4]; ap[cheveux] = [0.2, 0.3, 1]; ap[barbe] = [0.6, 0.1, 0.8]; ap[yeux] = [0, 1, 0]
ap = ap * 0.7 + D * 0.3; ap[..., 1] = np.maximum(ap[..., 1], brille); ap[..., 0] = np.maximum(ap[..., 0], cavite * peau)
Image.fromarray((np.clip(ap, 0, 1) * 255).astype(np.uint8)).save(os.path.join(ICI, 'masques_apercu.png'))
print('peau %.3f cheveux %.3f barbe %.3f yeux %d' % (peau.mean(), cheveux.mean(), barbe.mean(), yeux.sum()))
