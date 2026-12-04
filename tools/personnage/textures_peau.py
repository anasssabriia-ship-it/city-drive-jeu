# (2026-12-01, étape personnage P2) textures du matériau de peau du joueur à partir de l'atlas de morocco :
#  T_Morocco_Couleur  : couleur d'origine, peau désaturée (teinte marocaine mate) + cavités assombries (sRGB)
#  T_Morocco_Masques  : R peau, G cheveux, B yeux, A zones brillantes (front, nez, pommettes, menton) (linéaire)
#  T_Morocco_CheveuxN : normal map de mèches (bruit filé le long des mèches, convention OpenGL comme l'original)
#  T_Pores_N          : normal map de pores, en tuile (OpenGL)
# entrée : masques.npz (masques.py), raster.npz, tex/texture_diffuse.jpg ; sortie : tex/*.png + apercu_couleur.png
import numpy as np, os
from PIL import Image
from scipy import ndimage as nd
from glb_lire import lire
ICI = os.path.dirname(os.path.abspath(__file__)); T = lambda n: os.path.join(ICI, 'tex', n)
SAT, VAL = 0.66, 0.84            # peau : saturation x0,66, valeur x0,84, teinte un peu plus olive (beige olive de Sleeping Dogs)
CAV = 0.38                       # assombrissement des cavités (peau)
M = np.load(os.path.join(ICI, 'masques.npz')); Z = np.load(os.path.join(ICI, 'raster.npz'))
pos, nor, tri = Z['pos'], Z['nor'], Z['tri']
im = Image.open(T('texture_diffuse.jpg')).convert('RGB'); D = np.asarray(im).astype(np.float32) / 255; H, W = D.shape[:2]
occ = tri >= 0
def doux(m, s=1.2): return np.clip(nd.gaussian_filter(m.astype(np.float32), s), 0, 1)
peau = doux(M['peau']); cheveux = doux(M['cheveux'], 1.0); yeux = doux(M['yeux'], 0.8); brille = M['brille'].astype(np.float32)
cav = M['cavite'].astype(np.float32)
# --- couleur
hsv = np.asarray(im.convert('HSV')).astype(np.float32) / 255
h2 = hsv.copy(); h2[..., 1] *= SAT; h2[..., 2] *= VAL
h2[..., 0] = h2[..., 0] + 0.004
h2[..., 0] %= 1.0
rgb2 = np.asarray(Image.fromarray((np.clip(h2, 0, 1) * 255).astype(np.uint8), 'HSV').convert('RGB')).astype(np.float32) / 255
rgb2 *= (1 - CAV * cav)[..., None]
C = D * (1 - peau[..., None]) + rgb2 * peau[..., None]
Image.fromarray((np.clip(C, 0, 1) * 255 + 0.5).astype(np.uint8)).save(T('T_Morocco_Couleur.png'))
print('peau moyenne avant', (D[M['peau']].mean(0) * 255).round(), 'après', (C[M['peau']].mean(0) * 255).round())
# --- masques
Mq = np.stack([peau, cheveux, yeux, brille], -1)
Image.fromarray((np.clip(Mq, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(T('T_Morocco_Masques.png'))
# --- mèches : direction 3D (depuis le sommet du crâne, vers le bas / l'avant) ramenée dans l'UV par triangle
m = lire('C:/dev/game/assets/characters/morocco/morocco_tissu.glb')['model']
P, UV, I = m['P'].astype(np.float64), m['UV'].astype(np.float64) * [W, H], m['I'].reshape(-1, 3)
e1 = P[I[:, 1]] - P[I[:, 0]]; e2 = P[I[:, 2]] - P[I[:, 0]]
d1 = UV[I[:, 1]] - UV[I[:, 0]]; d2 = UV[I[:, 2]] - UV[I[:, 0]]
# J (3x2) : dP/d(uv) ; P_e = J d_e  -> J = [e1 e2] [d1 d2]^-1
Dm = np.stack([d1, d2], -1)              # (n,2,2) colonnes = d1, d2
Em = np.stack([e1, e2], -1)              # (n,3,2)
det = Dm[:, 0, 0] * Dm[:, 1, 1] - Dm[:, 0, 1] * Dm[:, 1, 0]
ok = np.abs(det) > 1e-9
Dinv = np.zeros_like(Dm); Dinv[ok] = np.linalg.inv(Dm[ok])
J = Em @ Dinv                             # (n,3,2)
crane = np.array([-0.035, 1.82, -0.03])
hm = M['cheveux'] & occ
ys, xs = np.nonzero(hm); t = tri[ys, xs]
p = pos[ys, xs].astype(np.float64); n = nor[ys, xs].astype(np.float64); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
v = p - crane; v = v - n * (v * n).sum(1, keepdims=True); v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
Jt = J[t]                                  # (k,3,2)
duv = np.linalg.lstsq if False else None
A = np.einsum('kij,kil->kjl', Jt, Jt) + np.eye(2) * 1e-12   # J^T J
b = np.einsum('kij,ki->kj', Jt, v)
sol = np.linalg.solve(A, b[..., None])[..., 0]
sol /= np.linalg.norm(sol, axis=1, keepdims=True) + 1e-9
dirx = np.zeros((H, W), np.float32); diry = np.zeros((H, W), np.float32)
dirx[ys, xs] = sol[:, 0]; diry[ys, xs] = sol[:, 1]
# LIC : bruit blanc moyenné le long des mèches
rng = np.random.default_rng(3); bruit = rng.random((H, W)).astype(np.float32)
bruit = nd.gaussian_filter(bruit, 0.6)
acc = np.zeros((H, W), np.float32); poids = 0
for sens in (1, -1):
    px, py = xs.astype(np.float32), ys.astype(np.float32)
    for k in range(10):
        px = px + sens * dirx[np.clip(py.astype(int), 0, H - 1), np.clip(px.astype(int), 0, W - 1)] * 0.9
        py = py + sens * diry[np.clip(py.astype(int), 0, H - 1), np.clip(px.astype(int), 0, W - 1)] * 0.9
        acc[ys, xs] += nd.map_coordinates(bruit, [py, px], order=1, mode='nearest'); poids += 1
haut = np.zeros((H, W), np.float32); haut[ys, xs] = acc[ys, xs] / (poids / 1)
haut[ys, xs] = (haut[ys, xs] - haut[ys, xs].mean()) / (haut[ys, xs].std() + 1e-6)
haut = haut * doux(hm, 0.8)
gy, gx = np.gradient(nd.gaussian_filter(haut, 0.5))
K = 0.55
nx, ny, nz = -gx * K, gy * K, np.ones_like(gx)       # OpenGL : vert vers le haut de l'image
L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
NM = np.stack([nx / L, ny / L, nz / L], -1) * 0.5 + 0.5
Image.fromarray((NM * 255 + 0.5).astype(np.uint8)).save(T('T_Morocco_CheveuxN.png'))
# --- pores en tuile (bruit filtré par FFT : périodique)
S = 512; r2 = np.random.default_rng(7)
f = np.fft.fftfreq(S); FX, FY = np.meshgrid(f, f); fr = np.sqrt(FX ** 2 + FY ** 2)
def bande(c, l): return np.exp(-((fr - c) ** 2) / (2 * l * l))
hp = np.zeros((S, S))
for c, l, a in ((0.11, 0.035, 1.0), (0.035, 0.012, 0.45), (0.22, 0.05, 0.35)):
    hp += a * np.real(np.fft.ifft2(np.fft.fft2(r2.standard_normal((S, S))) * bande(c, l)))
hp = (hp - hp.mean()) / hp.std()
# pores = petits creux : on accentue les valeurs basses
hp = np.where(hp < -0.9, hp * 1.8, hp * 0.5)
gx = (np.roll(hp, -1, 1) - np.roll(hp, 1, 1)) / 2; gy = (np.roll(hp, -1, 0) - np.roll(hp, 1, 0)) / 2
K = 0.22
nx, ny = -gx * K, gy * K; nz = np.ones_like(nx); L = np.sqrt(nx ** 2 + ny ** 2 + 1)
Image.fromarray(((np.stack([nx / L, ny / L, nz / L], -1) * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(T('T_Pores_N.png'))
# aperçu
ap = Image.new('RGB', (2048, 1024)); ap.paste(im, (0, 0)); ap.paste(Image.open(T('T_Morocco_Couleur.png')), (1024, 0))
ap.save(os.path.join(ICI, 'apercu_couleur.png'))
print('ok')
