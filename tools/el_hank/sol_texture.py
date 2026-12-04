"""Texture répétable du grand terrain d'El Hank depuis la vue de dessus du scan (sol_dessus.py : 2,5 m sur 2048 px) :
recadrage, basses fréquences égalisées (pas de dégradé d'un bord à l'autre), raccords fondus par décalage d'une demi-image,
normale tirée de la hauteur (détails < 30 cm). Sorties 1024 px : T_SolElHank_C.png, T_SolElHank_N.png (2,4 m par répétition).
    python tools/el_hank/sol_texture.py"""
from pathlib import Path
import numpy as np, cv2
D = Path(r'C:\dev\game\tools\el_hank')
c = cv2.imread(str(D / 'sol_couleur.png')).astype(np.float32); h = cv2.imread(str(D / 'sol_hauteur.png'), 0).astype(np.float32)
y0, x0_, cote = 160, 120, 1800; c = c[y0:y0 + cote, x0_:x0_ + cote]; h = h[y0:y0 + cote, x0_:x0_ + cote]   # (hors du bord noir du rendu)
n = c.shape[0]
# basses fréquences égalisées (couleur et hauteur)
flou = cv2.GaussianBlur(c, (0, 0), 160); c = c / (flou + 1) * flou.reshape(-1, 3).mean(0)
h = h - cv2.GaussianBlur(h, (0, 0), 120)
def raccord(a):
    """image répétable : mélange avec sa copie décalée d'une demi-image, la copie l'emporte près des bords."""
    b = np.roll(np.roll(a, n // 2, 0), n // 2, 1)
    u = np.abs(np.linspace(-1, 1, n)); w = np.clip((np.maximum(u[None, :], u[:, None]) - 0.55) / 0.4, 0, 1)
    w = w * w * (3 - 2 * w)
    if a.ndim == 3: w = w[..., None]
    return a * (1 - w) + b * w
c = raccord(c); h = raccord(h)
c = cv2.resize(np.clip(c, 0, 255), (1024, 1024), interpolation=cv2.INTER_AREA)
h = cv2.resize(h, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
cv2.imwrite(str(D / 'T_SolElHank_C.png'), c.astype(np.uint8))
gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3); k = 0.04
N = np.dstack([np.ones_like(h), -gy * k, -gx * k]); N /= np.linalg.norm(N, axis=2, keepdims=True)   # (BGR : z, y, x)
cv2.imwrite(str(D / 'T_SolElHank_N.png'), ((N * 0.5 + 0.5) * 255).astype(np.uint8))
t = np.tile(c, (2, 2, 1)); cv2.imwrite(str(Path(r'C:\dev\game\comparaisons\el_hank_20261121') / 'sol_texture_2x2.png'), cv2.resize(t, (1024, 1024)).astype(np.uint8))
print('OK texture', c.shape, 'couleur moyenne (BGR)', c.reshape(-1, 3).mean(0).round())
