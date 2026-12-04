"""Bourgogne 3 (2026-11-27) : textures générées (1024 px, raccords sans couture par bruit périodique) ->
assets/bourgogne3/tex/ :
  - enduit_rouge_use.jpg : enduit peint rouge brique vif « un peu usé » (photo de l'utilisateur peinture_speciale_-_coloflex.jpg :
    grand pignon aveugle rouge) : marbrures, zones délavées, coulures sombres depuis le haut, salissure en pied ; 4 m par tuile ;
  - enduit_blanc.jpg : enduit blanc de l'école et de son mur (léger grain, traces grises) ; 4 m par tuile ;
  - bois_brun.jpg : bandeau brun / beige de l'école (photo 2 : lames horizontales) ; 2 m par tuile ;
  - palissade.jpg : copie de la tôle à graffitis de la rangée chantier de Codex (ilot_residentiel_chantier_v2_3_3d_v2_palissade.jpg).
    python tools/bourgogne3/textures.py"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image
J = Path('C:/dev/game'); T = J / 'assets/bourgogne3/tex'; T.mkdir(parents=True, exist_ok=True)
N = 1024; rng = np.random.default_rng(27)
def bruit(echelle, octaves=4):
    """bruit périodique (somme de sinus aléatoires entiers sur la tuile), 0..1"""
    y, x = np.mgrid[0:N, 0:N] / N; z = np.zeros((N, N))
    for o in range(octaves):
        for _ in range(6):
            kx, ky = rng.integers(-echelle * 2 ** o, echelle * 2 ** o + 1, 2); ph = rng.uniform(0, 2 * np.pi)
            z += np.sin(2 * np.pi * (kx * x + ky * y) + ph) / 2 ** o
    return (z - z.min()) / (z.max() - z.min())
def coulures(n=60, long=(0.1, 0.5)):
    z = np.zeros((N, N))
    for _ in range(n):
        x = rng.integers(0, N); w = rng.integers(2, 9); L = int(N * rng.uniform(*long)); a = rng.uniform(0.2, 1.0)
        prof = np.linspace(a, 0, L) ** 1.5
        for dx in range(-w, w + 1): z[:L, (x + dx) % N] = np.maximum(z[:L, (x + dx) % N], prof * (1 - abs(dx) / (w + 1)))
    return z
def ecrire(nom, rgb):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(T / nom, quality=90); print('TEXTURE', T / nom)
# --- rouge usé
base = np.array([188.0, 50.0, 38.0])
m1 = bruit(3); m2 = bruit(12); m3 = bruit(40, 2); c = coulures(70); pied = np.clip((np.mgrid[0:N, 0:N][0] / N - 0.85) / 0.15, 0, 1)
f = 1 + 0.10 * (m1 - 0.5) + 0.06 * (m2 - 0.5) + 0.05 * (m3 - 0.5)
delave = np.clip((m1 - 0.72) * 3.0, 0, 1) * 0.35                                   # zones délavées (rose orangé)
rgb = base[None, None] * f[..., None]
rgb = rgb * (1 - delave[..., None]) + np.array([214, 120, 100])[None, None] * delave[..., None]
rgb = rgb * (1 - 0.28 * c[..., None]) * (1 - 0.25 * pied[..., None] * m2[..., None])
ecrire('enduit_rouge_use.jpg', rgb)
# --- enduit blanc
m1 = bruit(4); m2 = bruit(20); c = coulures(30, (0.05, 0.3))
rgb = np.array([236.0, 234.0, 228.0])[None, None] * (1 + 0.04 * (m1 - 0.5)[..., None] + 0.03 * (m2 - 0.5)[..., None]) * (1 - 0.10 * c[..., None])
ecrire('enduit_blanc.jpg', rgb)
# --- bandeau brun (lames horizontales)
y = np.mgrid[0:N, 0:N][0]; lame = ((y // 64) % 2) * 0.06 + (np.abs((y % 64) - 32) > 29) * 0.25
rgb = np.array([138.0, 98.0, 66.0])[None, None] * (1 - lame[..., None]) * (1 + 0.08 * (bruit(6) - 0.5)[..., None])
ecrire('bois_brun.jpg', rgb)
shutil.copy2(J / 'assets/all_new_models/ilot_residentiel_chantier_v2_3/ilot_residentiel_chantier_v2_3_3d_v2_palissade.jpg', T / 'palissade.jpg'); print('TEXTURE', T / 'palissade.jpg')
