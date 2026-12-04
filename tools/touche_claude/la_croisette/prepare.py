"""Touche Claude — La Croisette : prépare le dossier de build (copie des relevés Codex V2.3)
et génère des textures plus fidèles (parement crème à joints horizontaux, granit moucheté,
membrane de toiture à lés). Usage : python3 prepare.py <build_root>
Les textures sont mappées par le box-UV du module commun : 1 tuile = 3 m x 3 m."""
import sys, shutil, json
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/all_new_models_v23/la_croisette'
OUT = Path(sys.argv[1]) / 'la_croisette'; T = OUT / 'textures'; T.mkdir(parents=True, exist_ok=True)
for f in ('facade_annotations.json', 'lettering.json'):
    shutil.copy2(SRC / f, OUT / f)
for f in (SRC / 'textures').glob('*.jpg'):
    shutil.copy2(f, T / f.name)
rng = np.random.default_rng(7)
N = 1024; PX = N / 3.0  # pixels par mètre


def blur_noise(sigma, amp):
    n = rng.normal(0, 1, (N, N)).astype(np.float32)
    p = int(sigma * 4) + 2
    n = cv2.GaussianBlur(np.pad(n, p, mode='wrap'), (0, 0), sigma)[p:-p, p:-p]  # tuilable
    return n / (n.std() + 1e-6) * amp


def save(name, rgb_img):
    cv2.imwrite(str(T / name), np.clip(rgb_img[..., ::-1], 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])


# Parement pierre crème : assises de 0.30 m (10 par tuile), plaques de 1.0/1.5 m décalées.
base = np.array((206, 191, 174), np.float32)
img = np.tile(base, (N, N, 1))
course = 0.30; rows = int(round(3 / course)); h = N / rows
for r in range(rows):
    y0, y1 = int(r * h), int((r + 1) * h)
    off = (r % 2) * 0.75
    xs = [int(((off + k * 1.5) % 3) * PX) for k in range(2)]
    edges = sorted(xs) + [sorted(xs)[0] + N]
    for a, b in zip(edges, edges[1:]):
        tone = rng.normal(0, 2.5)
        warm = rng.normal(0, .8)
        cols = np.arange(a, b) % N
        img[y0:y1, cols] += np.array((tone + warm, tone, tone - warm))
    img[y0:y0 + 3, :] = (150, 139, 127)  # joint horizontal creusé
    img[y0 + 3:y0 + 4, :] += 9              # arête éclairée
    for x in xs:
        img[y0:y1, x:x + 2] = (165, 154, 140)
n1 = blur_noise(1.2, 2.2); n2 = blur_noise(18, 2.5)
streak = cv2.GaussianBlur(rng.normal(0, 1, (N // 16, N)).astype(np.float32), (0, 0), 3)
streak = cv2.resize(streak, (N, N), interpolation=cv2.INTER_LINEAR) * 2.0
img += (n1 + n2 - np.abs(streak))[..., None]
save('pierre.jpg', img)

# Granit gris foncé moucheté (soubassement, pilastres, corniches).
g = np.tile(np.array((99, 95, 91), np.float32), (N, N, 1))
speck = rng.random((N, N))
g[speck > .93] += 34; g[speck < .05] -= 26
g += (blur_noise(.7, 6) + blur_noise(10, 4))[..., None]
for r in range(0, N, int(PX * 0.6)):  # joints de dalles tous les 60 cm
    g[r:r + 2, :] -= 22
save('granit.jpg', cv2.GaussianBlur(g, (0, 0), .6))

# Membrane de toiture gris clair, lés de 1 m avec recouvrements, salissures douces.
t = np.tile(np.array((176, 170, 160), np.float32), (N, N, 1))
for c in range(0, N, int(PX)):
    t[:, c:c + 3] -= 18; t[:, c + 3:c + 5] += 8
t += (blur_noise(40, 3) + blur_noise(1, 2.0))[..., None]
save('toit.jpg', t)
print('prepared', OUT)
