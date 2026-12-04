"""Textures des routes et trottoirs d'après le modèle assets/rochers_plage/route_avenue_lite.glb (2026-11-23, l'utilisateur :
« change les routes et les trottoirs par ce modèle ; au lieu de jaune et noir, que du jaune ») :
vue de dessus du modèle (dessus_hd.py : 280 px/m) -> zones propres recadrées, rendues répétables (fondu avec la copie
décalée d'une demi-image), basses fréquences égalisées ; normales tirées de la luminance.
  T_Avenue_Asphalte (3 m), T_Avenue_Trottoir (0,85 m) + _N.
    python tools/route_avenue/textures.py"""
from pathlib import Path
import numpy as np, cv2
ICI = Path(__file__).parent; OUT = ICI / 'textures'; OUT.mkdir(exist_ok=True)
A = cv2.imread(str(ICI / 'dessus_hd.png')).astype(np.float32)
def raccord(a):
    n = a.shape[0]; b = np.roll(np.roll(a, n // 2, 0), n // 2, 1)
    u = np.abs(np.linspace(-1, 1, n)); w = np.clip((np.maximum(u[None, :], u[:, None]) - 0.5) / 0.45, 0, 1); w = w * w * (3 - 2 * w)
    return a * (1 - w[..., None]) + b * w[..., None]
def egaliser(c, s):
    f = cv2.GaussianBlur(c, (0, 0), s); return c / (f + 1) * f.reshape(-1, 3).mean(0)
def ecrire(nom, c, taille, k=1.0):
    c = cv2.resize(np.clip(c, 0, 255), (taille, taille), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / (nom + '.png')), c.astype(np.uint8))
    g = cv2.cvtColor(c.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; g = g - cv2.GaussianBlur(g, (0, 0), 6)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    N = np.dstack([np.ones_like(g), -gy * k, -gx * k]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    cv2.imwrite(str(OUT / (nom + '_N.png')), ((N * 0.5 + 0.5) * 255).astype(np.uint8))
# asphalte : entre la ligne de rive (x ~ 350 px) et l'axe (x ~ 1400 px), 3 m x 3 m (840 px), rangées 1500..2340
asp = A[1500:2340, 460:1300]; asp = raccord(egaliser(asp, 120)); ecrire('T_Avenue_Asphalte', asp, 1024, 2.0)
# trottoir : bande de béton (x 15..250 px, 0,84 m), sans les regards (rangées 1800..2035)
tro = A[1800:2010, 15:225]; tro = raccord(egaliser(tro, 60)); ecrire('T_Avenue_Trottoir', tro, 512, 1.5)
cv2.imwrite(str(Path(r'C:\dev\game\comparaisons\trottoirs_20261123') / 'avenue_textures.jpg'),
            np.hstack([cv2.resize(cv2.imread(str(OUT / 'T_Avenue_Asphalte.png')), (400, 400)), cv2.resize(np.tile(cv2.imread(str(OUT / 'T_Avenue_Trottoir.png')), (3, 3, 1)), (400, 400))]))
print('OK')
