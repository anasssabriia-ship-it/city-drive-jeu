"""Kit de façades reconstruites (2026-12-03, d'après gemini_results/hi3d_immeuble_facade/ALGORITHME.md, phase 2) :
textures PBR légères et raccordables, générées une fois et partagées par tous les modèles du kit.
  - enduit taloché : champ de hauteur périodique multi-octaves (FFT) -> albedo blanc chaud neutre (teinté ensuite par
    immeuble), normales (dérivées périodiques), ORM (R occlusion douce, G rugosité 0,76-0,92, B métal 0) ;
  - panneaux de pierre / bardage (joints + grain), avec option de rangées de points (Twin Center) ;
  - béton de toit raccordable ; intérieur de fenêtre (dégradé sombre).
    python tools/facade_kit/textures.py  -> assets/facade_kit/textures/*.jpg"""
import os, numpy as np
from PIL import Image
OUT = 'C:/dev/game/assets/facade_kit/textures/'; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def champ(n, octaves):
    """Champ de hauteur périodique : bruit blanc filtré en fréquence (somme d'octaves pondérées), donc raccordable."""
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2; f = np.sqrt(f); f[0, 0] = 1
    h = np.zeros((n, n))
    for (fc, larg, poids) in octaves:                     # fréquence centrale (cycles / pixel), largeur, poids
        filtre = np.exp(-((f - fc) / larg) ** 2)
        b = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * filtre).real
        h += poids * b / (b.std() + 1e-9)
    return (h - h.mean()) / (h.std() + 1e-9)

def normales(h, force):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    n = np.dstack([-dx * force, dy * force, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))

def sauver(im, nom, q=86, sub=None):
    kw = dict(quality=q)
    if sub is not None: kw['subsampling'] = sub
    else: kw['optimize'] = True
    im.save(OUT + nom, **kw); print('TEXTURE', nom, im.size, os.path.getsize(OUT + nom) // 1024, 'Kio')

def enduit():
    n = 1024
    h = champ(n, [(0.004, 0.003, 1.0), (0.02, 0.012, 0.55), (0.12, 0.08, 0.35), (0.35, 0.2, 0.25)])   # taloche, truelle, sable
    a = np.clip(0.93 + 0.03 * h, 0, 1)
    alb = np.dstack([a * 1.0, a * 0.985, a * 0.96]); sauver(Image.fromarray((alb * 255).astype(np.uint8)), 'enduit_albedo.jpg')
    sauver(normales(h, 2.2).resize((512, 512), Image.LANCZOS), 'enduit_normal.jpg', 80, 0)
    cav = np.clip(-h, 0, None); ao = np.clip(1 - 0.12 * cav, 0, 1); rough = np.clip(0.84 + 0.04 * h, 0.76, 0.92)
    orm = np.dstack([ao, rough, np.zeros_like(ao)]); sauver(Image.fromarray((orm * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), 'enduit_orm.jpg', 82)

def panneaux(nom, px_m=200, l=1.5, h=1.5, joint=0.012, points=None, teinte=(0.93, 0.93, 0.92)):
    """Panneaux de pierre / bardage : une tuile = un panneau (l x h m), joint sombre fin en bas et à gauche, grain fin.
    points : (nombre, z relatif, rayon m) -> rangée de petits trous (agrafes du Twin Center)."""
    W, H = int(l * px_m), int(h * px_m); g = champ(max(W, H), [(0.15, 0.1, 1.0), (0.4, 0.2, 0.6)])[:H, :W]
    a = np.clip(1 + 0.025 * g, 0, 1)[..., None] * np.array(teinte)[None, None]
    j = max(1, int(joint * px_m)); a[:j, :] *= 0.62; a[:, :j] *= 0.62
    hh = g.copy(); hh[:j, :] -= 3; hh[:, :j] -= 3
    if points:
        k, zr, r = points; rp = max(1, int(r * px_m)); y = int(H * (1 - zr))
        for i in range(k):
            x = int(W * (i + 0.5) / k); yy, xx = np.ogrid[:H, :W]; m = (yy - y) ** 2 + (xx - x) ** 2 <= rp * rp
            a[m] *= 0.25; hh[m] -= 4
    sauver(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), nom + '_albedo.jpg', 88)
    sauver(normales(hh, 1.5), nom + '_normal.jpg', 82, 0)

def toit():
    n = 512; h = champ(n, [(0.01, 0.008, 1.0), (0.08, 0.05, 0.5), (0.3, 0.2, 0.3)])
    a = np.clip(0.6 + 0.05 * h, 0, 1); im = np.dstack([a, a * 0.98, a * 0.95])
    for k in range(0, n, n // 4): im[k:k + 2, :] *= 0.8; im[:, k:k + 2] *= 0.8          # joints de dilatation
    sauver(Image.fromarray((im * 255).astype(np.uint8)), 'toit_albedo.jpg', 84)

def interieur():
    y = np.linspace(0, 1, 256)[:, None] * np.ones((1, 256)); v = 0.08 + 0.1 * (1 - y)
    sauver(Image.fromarray((np.dstack([v * 0.9, v, v * 1.1]) * 255).astype(np.uint8)), 'interieur.jpg', 80)

if __name__ == '__main__':
    enduit(); toit(); interieur()
    panneaux('pierre', l=1.5, h=1.0, teinte=(0.9, 0.86, 0.8))
    panneaux('bardage', l=1.2, h=0.9, teinte=(0.78, 0.8, 0.84))
    panneaux('twin', l=2.25, h=3.4, joint=0.01, points=(6, 0.5, 0.045), teinte=(0.92, 0.92, 0.91))
