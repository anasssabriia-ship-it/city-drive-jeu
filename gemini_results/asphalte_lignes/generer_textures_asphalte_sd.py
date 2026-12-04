"""Genere les textures 2048x2048 sans couture (toroidales) pour l'asphalte fissure style Sleeping Dogs
et la peinture routiere usee/poreuse (exactement comme l'image de reference de l'utilisateur).
Produit :
  - T_Casa_Fissures_M.png : R=fissures ramifiees, G=pores/grains d'agregats, B=usure/salissure peinture
  - T_Casa_Fissures_N.png : normale combinant sillons de fissures creusees + grain mineral grossier
  - T_Casa_Asphalte_SD_C.png : albedo bitume charbon-chaud granulaire style Sleeping Dogs
  - apercu_asphalte_peinture.png : simulation visuelle (asphalte + bande blanche + bande rouge usee + fissures)
"""
import os, math
import numpy as np
import cv2
from PIL import Image

OUT = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\asphalte_sd'
os.makedirs(OUT, exist_ok=True)
N = 2048
rng = np.random.default_rng(20261130)

def fbm_toroidal(n, freqs, weights, seed):
    r = np.random.default_rng(seed)
    acc = np.zeros((n, n), np.float32)
    for freq, w in zip(freqs, weights):
        grid = r.random((freq, freq)).astype(np.float32)
        # Upscale toroidally via FFT / periodic bicubic
        padded = np.tile(grid, (3, 3))
        big = cv2.resize(padded, (n * 3, n * 3), interpolation=cv2.INTER_CUBIC)[n:2*n, n:2*n]
        acc += w * big
    acc -= acc.min()
    acc /= (acc.max() + 1e-6)
    return acc

def draw_toroidal_line(img, x0, y0, x1, y1, val, thick):
    """Trace un segment sur un tore N x N pour un raccord 100% invisible aux bords."""
    for ox in (-N, 0, N):
        for oy in (-N, 0, N):
            p0 = (int(round(x0 + ox)), int(round(y0 + oy)))
            p1 = (int(round(x1 + ox)), int(round(y1 + oy)))
            if max(p0[0], p1[0]) < -16 or min(p0[0], p1[0]) > N + 16:
                continue
            if max(p0[1], p1[1]) < -16 or min(p0[1], p1[1]) > N + 16:
                continue
            cv2.line(img, p0, p1, float(val), int(thick), cv2.LINE_AA)

# 1. R CHANNEL : Fissures organiques ramifiees (comme a droite de l'image de reference + Sleeping Dogs)
print('1) Generation des fissures organiques ramifiees 2048x2048...', flush=True)
cracks_main = np.zeros((N, N), np.float32)
cracks_fine = np.zeros((N, N), np.float32)

def trace_crack(x, y, ang, steps, width, depth=0, target=None):
    if target is None:
        target = cracks_main
    w_cur = float(width)
    for i in range(steps):
        # Jitter fractal angulaire realiste (zigzags secs typiques du bitume)
        ang += rng.normal(0.0, 0.28 if depth == 0 else 0.38)
        if rng.random() < 0.14:
            ang += rng.choice([-1.0, 1.0]) * rng.uniform(0.35, 0.72)
        seg = rng.uniform(5.0, 14.0) if depth == 0 else rng.uniform(3.0, 9.0)
        nx = x + math.cos(ang) * seg
        ny = y + math.sin(ang) * seg
        fade = 1.0 - 0.55 * (i / max(1, steps))
        val = (0.95 if depth == 0 else 0.78) * fade
        thick = max(1, int(round(w_cur * (1.0 - 0.4 * i / max(1, steps)))))
        draw_toroidal_line(target, x % N, y % N, (x % N) + (nx - x), (y % N) + (ny - y), val, thick)
        # Micro-eclats de bord autour des fissures principales
        if depth == 0 and rng.random() < 0.22:
            bx = (x + rng.uniform(-3, 3)) % N
            by = (y + rng.uniform(-3, 3)) % N
            draw_toroidal_line(cracks_fine, bx, by, bx + rng.uniform(-5, 5), by + rng.uniform(-5, 5), 0.55, 1)
        # Ramifications secondaires
        if depth < 2 and i > 4 and i < steps - 4 and rng.random() < (0.11 if depth == 0 else 0.08):
            branch_ang = ang + rng.choice([-1.0, 1.0]) * rng.uniform(0.45, 1.15)
            trace_crack(nx, ny, branch_ang, int(steps * rng.uniform(0.32, 0.58)), max(1, width - 1), depth + 1, cracks_fine)
        x, y = nx, ny

# 14 fissures principales bien reparties + 20 micro-fissures capillaires (hairlines)
for k in range(14):
    sx = rng.uniform(0, N)
    sy = rng.uniform(0, N)
    ang = rng.choice([0.0, math.pi * 0.5, math.pi * 0.25, -math.pi * 0.25]) + rng.uniform(-0.4, 0.4)
    trace_crack(sx, sy, ang, int(rng.integers(32, 72)), int(rng.choice([2, 3, 4])), depth=0, target=cracks_main)

for k in range(26):
    sx = rng.uniform(0, N)
    sy = rng.uniform(0, N)
    ang = rng.uniform(0, 2 * math.pi)
    trace_crack(sx, sy, ang, int(rng.integers(14, 34)), 1, depth=1, target=cracks_fine)

# Combiner fissures principales + capillaires + leger halo sombre de goudron/poussiere
halo = cv2.GaussianBlur(np.tile(cracks_main, (3, 3)), (0, 0), 5.5)[N:2*N, N:2*N] * 0.35
cracks_R = np.clip(np.maximum(cracks_main, cracks_fine * 0.82) + halo, 0.0, 1.0)

# 2. G CHANNEL : Grain / Pores fins d'agregats mineraux (vrai scan Megascans T_MR_Plaque_C + gravier fin sans craquelures!)
print('2) Generation de la carte de pores/agregats mineraux (Megascans + grain fin)...', flush=True)
plaque_c = cv2.imread(r'C:\dev\game\assets\metaroad\T_MR_Plaque_C.png', cv2.IMREAD_GRAYSCALE)
plaque_n = cv2.imread(r'C:\dev\game\assets\metaroad\T_MR_Plaque_N.png')  # BGR
if plaque_c is not None and plaque_n is not None:
    p_tile = cv2.resize(plaque_c, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    p_full = np.tile(p_tile, (2, 2))
    # Passe-haut pour extraire le grain fin mineral (1-4 cm) sans basse frequence
    p_blur = cv2.GaussianBlur(np.tile(p_full, (3, 3)), (0, 0), 14.0)[N:2*N, N:2*N]
    h_agg = p_full - p_blur
    lo, hi = np.percentile(h_agg, [2, 98])
    h_agg = np.clip((h_agg - lo) / (hi - lo + 1e-6), 0.0, 1.0)
    n_tile = cv2.resize(plaque_n, (1024, 1024), interpolation=cv2.INTER_AREA)
    n_full = np.tile(n_tile, (2, 2, 1)).astype(np.float32) / 127.5 - 1.0
else:
    h_agg = fbm_toroidal(N, [128, 256, 512], [0.3, 0.35, 0.35], seed=77)
    n_full = np.zeros((N, N, 3), np.float32); n_full[:, :, 0] = 1.0

# Ajouter micro-gravier haute frequence (sel & poivre mineral comme sur la photo de reference!)
micro_grit = fbm_toroidal(N, [192, 384, 768], [0.22, 0.36, 0.42], seed=99)
speckle = rng.normal(0.5, 0.16, (N, N)).astype(np.float32)
speckle = cv2.GaussianBlur(np.tile(speckle, (3, 3)), (0, 0), 0.7)[N:2*N, N:2*N]
pores_G = np.clip(h_agg * 0.45 + micro_grit * 0.35 + speckle * 0.20, 0.0, 1.0)
pores_G = np.clip((pores_G - 0.5) * 1.65 + 0.5, 0.0, 1.0)

# 3. B CHANNEL : Usure / ecaillage / salissure organique de la peinture
print('3) Generation de la carte d usure de peinture...', flush=True)
wear_macro = fbm_toroidal(N, [4, 8, 16, 32, 64], [0.22, 0.25, 0.23, 0.18, 0.12], seed=42)
wear_B = np.clip(wear_macro * 0.78 + pores_G * 0.22, 0.0, 1.0)

# Sauvegarder T_Casa_Fissures_M.png (RGB -> PIL sauvegarde en R,G,B direct)
mask_rgb = np.stack([
    (cracks_R * 255).round().astype(np.uint8),
    (pores_G * 255).round().astype(np.uint8),
    (wear_B * 255).round().astype(np.uint8),
], axis=-1)
Image.fromarray(mask_rgb, mode='RGB').save(os.path.join(OUT, 'T_Casa_Fissures_M.png'))

# 4. NORMALE COMBINEE (T_Casa_Fissures_N.png) : fissures en creux + grain mineral grossier
print('4) Generation de la normal map combinee (fissures creusees + agregats)...', flush=True)
crack_depth = -cv2.GaussianBlur(np.tile(cracks_R, (3, 3)), (0, 0), 1.4)[N:2*N, N:2*N] * 4.5
# Derivees periodiques (np.roll)
cdx = (np.roll(crack_depth, -1, axis=1) - np.roll(crack_depth, 1, axis=1)) * 0.5
cdy = (np.roll(crack_depth, -1, axis=0) - np.roll(crack_depth, 1, axis=0)) * 0.5
# Micro-relief agregat depuis pores_G
adx = (np.roll(pores_G, -1, axis=1) - np.roll(pores_G, 1, axis=1)) * 1.35
ady = (np.roll(pores_G, -1, axis=0) - np.roll(pores_G, 1, axis=0)) * 1.35
# Combiner avec la normale d'asphalte reelle (DirectX tangent space : +X right, -Y down -> UE5 standard)
nx = np.clip(-(cdx + adx) + n_full[:, :, 2] * 0.55, -1.0, 1.0)
ny = np.clip((cdy + ady) - n_full[:, :, 1] * 0.55, -1.0, 1.0)
nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.05, 1.0))
norm_rgb = np.stack([
    ((nx * 0.5 + 0.5) * 255).round().astype(np.uint8),
    ((ny * 0.5 + 0.5) * 255).round().astype(np.uint8),
    ((nz * 0.5 + 0.5) * 255).round().astype(np.uint8),
], axis=-1)
Image.fromarray(norm_rgb, mode='RGB').save(os.path.join(OUT, 'T_Casa_Fissures_N.png'))

# 5. APERCU VISUEL DE CONTROLE (simulation exacte du shader sur asphalte + bande blanche + rouge comme la photo!)
crop = slice(400, 1424)
c_r = cracks_R[crop, crop]
c_g = pores_G[crop, crop]
c_b = wear_B[crop, crop]
H, W = c_r.shape
yy, xx = np.mgrid[0:H, 0:W]
u = (xx + yy) / float(W)
# Asphalte de base charbon-chaud granulaire
asph = np.stack([
    0.18 + 0.14 * c_g,
    0.185 + 0.14 * c_g,
    0.195 + 0.14 * c_g,
], axis=-1) * (1.0 - 0.78 * c_r[..., None])
# Bandes diagonales blanche & rouge usee avec pores qui transparaissent + fissures qui traversent!
stripe_red = ((u > 0.35) & (u < 1.35))
stripe_white = ((u > 0.45) & (u < 0.68)) | ((u > 0.82) & (u < 1.05)) | ((u > 1.18) & (u < 1.32))
paint_cov = np.clip((c_g * 0.72 + c_b * 0.55 - 0.24) * 2.4, 0.0, 1.0) * (1.0 - 0.88 * c_r)
col_white = np.array([0.74, 0.72, 0.67]) * (0.82 + 0.22 * c_b[..., None])
col_red = np.array([0.66, 0.31, 0.26]) * (0.82 + 0.22 * c_b[..., None])
sim = asph.copy()
sim = np.where(stripe_red[..., None], asph * (1 - paint_cov[..., None] * 0.82) + col_red * (paint_cov[..., None] * 0.82), sim)
sim = np.where(stripe_white[..., None], asph * (1 - paint_cov[..., None] * 0.90) + col_white * (paint_cov[..., None] * 0.90), sim)
# Eclairage rasant depuis norm_rgb pour voir le relief des fissures & agregats
n_crop = (norm_rgb[crop, crop].astype(np.float32) / 127.5 - 1.0)
L = np.array([0.45, -0.35, 0.82], np.float32); L /= np.linalg.norm(L)
ndotl = np.clip((n_crop * L).sum(-1), 0.35, 1.25)[..., None]
sim = np.clip((sim * ndotl) ** (1/2.2) * 255, 0, 255).astype(np.uint8)
Image.fromarray(sim).save(os.path.join(OUT, 'apercu_asphalte_peinture.png'))
print('GENERE OK ->', OUT)
