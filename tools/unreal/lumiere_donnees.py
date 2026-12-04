# Lumière du jeu pour Unreal (2026-11-12) : données calculées hors d'Unreal (numpy).
#  - ciel_env.hdr : lumière ambiante et reflets du ciel du jeu (graphics.js : ciel overcastSky.js x skyBrightness x envLight,
#    + la lumière d'hémisphère HemisphereLight hemiSky / hemiGround x 0,5 réécrite en ciel équivalent), en long-lat,
#    moyennée autour de l'horizon (ne dépend que de la hauteur : pas de question d'orientation dans Unreal).
#  - lut_mosquee.png : la table de couleurs de la touche L (assets/look/lut_mosquee.bin, 33^3) dépliée en 2D
#    (largeur 33 x 33 : x = r + 33 b, hauteur 33 : g).
# Écrit dans export_unreal/lumiere/. Ensuite : lumiere.py dans Unreal.
import os, math
import numpy as np
import cv2
from PIL import Image

JEU = r'C:\dev\game'
SORTIE = os.path.join(JEU, 'export_unreal', 'lumiere')
os.makedirs(SORTIE, exist_ok=True)

def lin(h):   # couleur hexadécimale (sRGB) -> linéaire, comme THREE.Color.set
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

# graphics.js LOOK et setTime(15)
LOOK = dict(zenith='#1d5fbf', horizon='#9ec4e8', bright=1.1, cover=0.3, contrast=0.45, env=0.55,
            hemiSky='#c8d6e4', hemiGround='#8c7b62', ambient=1.0)
HEURE = 15.0
jour = (HEURE - 6) / 12
elev = 56 * math.sin(math.pi * jour); azim = 90 + 180 * jour
phi, theta = math.radians(90 - elev), math.pi - math.radians(azim)
SOLEIL = np.array([math.sin(phi) * math.sin(theta), math.cos(phi), math.sin(phi) * math.cos(theta)])   # x est, y haut, z sud
print('soleil (jeu) :', SOLEIL.round(4), 'hauteur %.1f°' % elev)

def fract(x): return x - np.floor(x)
def hash2(p): return fract(np.sin(p[..., 0] * 127.1 + p[..., 1] * 311.7) * 43758.5453)
def noise(p):
    i = np.floor(p); f = p - i; u = f * f * (3 - 2 * f)
    a = hash2(i); b = hash2(i + [1, 0]); c = hash2(i + [0, 1]); d = hash2(i + [1, 1])
    return (a + (b - a) * u[..., 0]) + ((c + (d - c) * u[..., 0]) - (a + (b - a) * u[..., 0])) * u[..., 1]
def fbm(p):
    s, a = 0.0, 0.5
    for _ in range(6): s = s + a * noise(p); p = p * 2.03 + [1.7, 9.2]; a *= 0.5
    return s
def smooth(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def nuages(p, seuil):
    q = np.stack([fbm(p * 0.6), fbm(p * 0.6 + [5.2, 1.3])], -1)
    return smooth(seuil, seuil + 0.25, fbm(p + 1.4 * q))

def ciel(d, zen, hor, sunC, sun, cover, contrast):
    """overcastSky.js, d : (..., 3) directions normalisées (repère du jeu). Sans le facteur brightness."""
    h = np.maximum(d[..., 1], 0)[..., None]; mu = (d @ sun)[..., None]
    sunUp = smooth(-0.05, 0.1, sun[1]); low = 1 - smooth(0.02, 0.4, sun[1])
    col = hor + (zen - hor) * h ** 0.5
    col = col + (hor * 1.12 - col) * (np.exp(-h * 14) * 0.55)
    warm = np.array([1.0, 0.56, 0.32])
    col = col + (hor * warm * 1.5 - col) * (low * sunUp * np.exp(-h * 5) * (0.5 + 0.5 * np.maximum(mu, 0)) ** 4)
    clear = 1 - 0.7 * cover
    col = col + sunC * ((np.maximum(mu, 0) ** 10) * 0.3 + (np.maximum(mu, 0) ** 200) * 1.2) * clear * sunUp
    col = col + sunC * smooth(0.99955, 0.99975, mu) * 8 * clear * sunUp
    haut = d[..., 1] > 0
    dy = np.maximum(d[..., 1], 1e-4)
    p = d[..., [0, 2]] / (dy + 0.1)[..., None] * 0.8
    seuil = 0.6 - 0.42 * cover
    dn = nuages(p, seuil)
    vers = sun[[0, 2]] / (np.linalg.norm(sun[[0, 2]]) + 1e-4) * 0.06
    lit = np.clip(0.55 + (dn - nuages(p + vers, seuil)) * 2.5, 0, 1)[..., None]
    sunLit = (np.ones(3) + (warm * 1.15 - 1) * low) * sunC * (0.9 + 0.5 * sunUp) * (1 - 0.45 * cover)
    shade = (hor + (zen - hor) * 0.25) * (0.82 + (0.6 - 0.82) * cover)
    cc = shade + (sunLit - shade) * lit
    dn3 = dn[..., None]
    cc = cc * (1 - contrast * 0.5 * smooth(0.7, 1.0, dn3) * cover)
    cc = cc + sunC * (np.maximum(mu, 0) ** 6) * (1 - dn3) * dn3 * 3 * sunUp * clear
    far = smooth(0.0, 0.3, d[..., 1])[..., None]
    cc = hor * 1.05 + (cc - hor * 1.05) * far
    a = (dn * smooth(0.0, 0.06, d[..., 1]) * 0.97)[..., None] * haut[..., None]
    col = col + (cc - col) * a
    col = hor * 0.92 + (col - hor * 0.92) * smooth(-0.05, 0.02, d[..., 1])[..., None]
    return col

# --- carte d'environnement : moyenne sur 720 directions autour de l'horizon pour chaque hauteur
H, W, NA = 256, 512, 720
zen, hor, sunC = lin(LOOK['zenith']), lin(LOOK['horizon']), lin('#fff2dc')
rangs = np.zeros((H, 3))
for j in range(H):
    v = (j + 0.5) / H                     # 0 en haut
    y = math.cos(v * math.pi); r = math.sin(v * math.pi)
    a = np.linspace(0, 2 * math.pi, NA, endpoint=False)
    d = np.stack([r * np.cos(a), np.full(NA, y), r * np.sin(a)], -1)
    rangs[j] = ciel(d, zen, hor, sunC, SOLEIL, LOOK['cover'], LOOK['contrast']).mean(0)
rangs *= LOOK['bright'] * LOOK['env']
# hémisphère : irradiance du jeu E(n) = mix(sol, ciel, 0,5 + 0,5 n.y) x I (diffus = albedo E / pi) ; un ciel
# L(d) = c0 + c1 d.y donne albedo (c0 + 2/3 c1 n.y) : c0 = (s + g) I / 2pi, c1 = 3 (s - g) I / 4pi
I = 0.5 * LOOK['ambient']; s, g = lin(LOOK['hemiSky']), lin(LOOK['hemiGround'])
c0, c1 = (s + g) * I / (2 * math.pi), 3 * (s - g) * I / (4 * math.pi)
for j in range(H):
    y = math.cos((j + 0.5) / H * math.pi)
    rangs[j] += np.maximum(c0 + c1 * y, 0)
img = np.repeat(rangs[:, None, :], W, 1).astype(np.float32)
cv2.imwrite(os.path.join(SORTIE, 'ciel_env.hdr'), img[..., ::-1])
print('ciel_env.hdr : zénith', rangs[0].round(3), 'horizon', rangs[H // 2 - 1].round(3), 'sol', rangs[-1].round(3))

# --- valeurs de contrôle du ciel affiché (pour vérifier le matériau Unreal)
for nom, d in (('zenith', [0, 1, 0]), ('horizon_nord', [0, 0.05, -1]), ('vers_soleil_20', list(SOLEIL * 0.9 + [0, 0.1, 0]))):
    d = np.array(d, float); d /= np.linalg.norm(d)
    print('ciel', nom, (ciel(d[None], zen, hor, sunC, SOLEIL, LOOK['cover'], LOOK['contrast'])[0] * LOOK['bright']).round(4))

# --- table de couleurs L
b = np.fromfile(os.path.join(JEU, 'assets', 'look', 'lut_mosquee.bin'), np.uint8)
n = round((b.size / 4) ** (1 / 3))
t = b.reshape(n, n, n, 4)            # [b][g][r]
plan = np.zeros((n, n * n, 4), np.uint8)
for bb in range(n): plan[:, bb * n:(bb + 1) * n] = t[bb]   # lignes = g, colonnes = r
Image.fromarray(plan, 'RGBA').save(os.path.join(SORTIE, 'lut_mosquee.png'))
print('lut_mosquee.png', plan.shape)
