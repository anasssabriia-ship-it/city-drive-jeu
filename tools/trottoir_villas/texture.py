"""Texture répétable du trottoir des villas depuis la vue de dessus du scan (vue_dessus.py -> dessus.png, 8 m sur 4096 px).
Bloc de 4 x 4 carreaux calé sur les joints, feuilles jaunes effacées, raccords fondus -> 1024 px.
Sorties : T_PavesScan_C.png (couleur), T_PavesScan_N.png (normale tirée des sillons).
    python tools/trottoir_villas/texture.py"""
from pathlib import Path
import numpy as np, cv2
D = Path(r'C:\dev\game\tools\trottoir_villas')
im = cv2.imread(str(D / 'dessus.png'))[:, :, :3]
g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)

def periode(profil):                                     # période et phase des joints (minimums de luminance)
    p = profil - profil.mean(); ac = np.correlate(p, p, 'full')[len(p) - 1:]
    T = np.argmax(ac[300:700]) + 300
    # affine T sur 6 périodes
    best = None
    for t in np.arange(T - 3, T + 3, .05):
        for ph in range(0, int(t)):
            idx = (ph + t * np.arange(int((len(p) - ph) / t))).astype(int)
            v = profil[idx].mean()
            if best is None or v < best[0]: best = (v, t, ph)
    return best[1], best[2]
Tx, px = periode(g.mean(0)); Ty, py = periode(g.mean(1))
print('période', Tx, Ty, 'phase', px, py)
# bloc le plus uniforme (bas-gauche du scan), 4 x 4 carreaux
best = None
for i in range(8):
    for j in range(8):
        x0 = px + Tx * j; y0 = py + Ty * i
        if x0 + 4 * Tx > im.shape[1] or y0 + 4 * Ty > im.shape[0]: continue
        b = g[int(y0):int(y0 + 4 * Ty), int(x0):int(x0 + 4 * Tx)]
        q = [b[:len(b) // 2, :b.shape[1] // 2].mean(), b[:len(b) // 2, b.shape[1] // 2:].mean(), b[len(b) // 2:, :b.shape[1] // 2].mean(), b[len(b) // 2:, b.shape[1] // 2:].mean()]
        s = np.std(q)
        if best is None or s < best[0]: best = (s, x0, y0)
_, x0, y0 = best
src = np.float32([[x0, y0], [x0 + 4 * Tx, y0], [x0, y0 + 4 * Ty]]); dst = np.float32([[0, 0], [2048, 0], [0, 2048]])
bloc = cv2.warpAffine(im, cv2.getAffineTransform(src, dst), (2048, 2048), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
# feuilles jaunes / vertes et pétales : masque de saturation, effacées par inpainting
hsv = cv2.cvtColor(bloc, cv2.COLOR_BGR2HSV)
masque = ((hsv[:, :, 1] > 90) & (hsv[:, :, 0] > 15) & (hsv[:, :, 0] < 90)) | ((hsv[:, :, 2] > 200) & (hsv[:, :, 1] < 40))
masque = cv2.dilate(masque.astype(np.uint8) * 255, np.ones((9, 9), np.uint8))
bloc = cv2.inpaint(bloc, masque, 7, cv2.INPAINT_TELEA)
# égalise les basses fréquences (ombres/zones mouillées du scan) pour que la répétition ne se voie pas
f = bloc.astype(np.float32); bas = cv2.GaussianBlur(f, (0, 0), 180)
f = f / (bas + 1) * bas.reshape(-1, 3).mean(0)
# raccords : fondu périodique (la moitié décalée mélangée au bord)
dec = np.roll(np.roll(f, 1024, 0), 1024, 1)
w = np.minimum(np.minimum(np.arange(2048), np.arange(2048)[::-1]) / 40, 1)
W = np.minimum(w[None, :], w[:, None])[..., None]
f = f * W + dec * (1 - W)
c = cv2.resize(np.clip(f, 0, 255).astype(np.uint8), (1024, 1024), interpolation=cv2.INTER_AREA)
cv2.imwrite(str(D / 'T_PavesScan_C.png'), c)
# normale depuis la hauteur (sillons sombres = creux)
h = cv2.GaussianBlur(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 1.2)
h = h - cv2.GaussianBlur(h, (0, 0), 20)
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
k = 12.0; n = np.dstack([-gx * k, -gy * k, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
cv2.imwrite(str(D / 'T_PavesScan_N.png'), ((n[:, :, ::-1] * .5 + .5) * 255).astype(np.uint8))
apercu = np.tile(c, (2, 2, 1)); cv2.imwrite(str(D / 'apercu_repete.jpg'), cv2.resize(apercu, (1024, 1024)))
print('OK', (D / 'T_PavesScan_C.png').stat().st_size // 1024, 'Ko')
