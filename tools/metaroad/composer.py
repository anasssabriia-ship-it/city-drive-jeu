"""Textures routes / trottoirs d'après le pack Fab « MetaRoad : CitySample » (2026-11-24, « perfectionne les trottoirs,
l'asphalte ») : les matériaux maîtres du pack dépendent des UV de voies du plugin MetaRoad, on garde donc nos matériaux
(M_Casa_Asphalte, M_Casa_Maitre) et on leur donne des textures composées à partir de celles du pack, sans texture virtuelle.
Sources : PNG exportés du pack par exporter_apercus.py / exporter_2.py (dossier CASA_TEX_OUT).
  - T_MR_Asphalte_C/_N (4096x2048) : même disposition que l'ancienne bande de route (U le long de la route, V en travers,
    ~10 m) : grain d'asphalte du pack répété 6 x 3, fissures légères (T_CrackTileLarge), bords plus sales, deux traces
    de roues, luminosité moyenne ramenée à celle du jeu actuel (texture x teinte) ;
  - T_MR_Plaque_C/_N (2048) : asphalte uni pour les bouche-trous des îlots (UV monde / 4 m) ;
  - T_MR_Trottoir_C/_N (2048) : grandes dalles grises (Sidewalks/8K_Albedo, 2 x 2 dalles -> ~46 cm sur nos trottoirs),
    éclaircies à la luminosité des trottoirs actuels.
    python tools/metaroad/composer.py   -> assets/metaroad/*.png"""
import os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S = os.environ.get('CASA_TEX_OUT', r'C:\Users\anass\AppData\Local\Temp\claude\9d5cc9691a2e2284\ae11f0a1-15bb-403b-8dd1-52172a4b0dd5\scratchpad\tex') + '/'
O = 'C:/dev/game/assets/metaroad/'; os.makedirs(O, exist_ok=True)
lin = lambda a: (a / 255.0) ** 2.2
srgb = lambda l: (np.clip(l, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)

def charger(n, taille):
    return np.asarray(Image.open(S + n + '.png').convert('RGB').resize((taille, taille), Image.LANCZOS)).astype(float)

def paver(t, nx, ny): return np.tile(t, (ny, nx, 1))

# --- asphalte en bande ---
T = 1366; asp = lin(charger('Asphalt_Road__8K_Albedo', T)); nrm = charger('Asphalt_Road__4K_Normal', T)
A = paver(asp, 3, 2)[:2048, :4096]; N = paver(nrm, 3, 2)[:2048, :4096]
fis = lin(np.asarray(Image.open(S + 'SurfaceFeature__T_CrackTileLarge_C.png').convert('RGB').resize((2048, 2048), Image.LANCZOS)).astype(float))
fis = np.tile(fis, (1, 2, 1)); fm = fis.mean(2); k = np.clip((np.median(fm) - fm) / np.median(fm), 0, 1)   # fissures = plus sombres que la médiane
A *= (1 - 0.45 * k)[..., None]
v = np.linspace(0, 1, 2048)[:, None]
bord = 1 - 0.30 * (np.exp(-v / 0.05) + np.exp(-(1 - v) / 0.05))                     # bords salis (caniveaux)
roues = 1 - 0.07 * (np.exp(-((v - 0.30) / 0.05) ** 2) + np.exp(-((v - 0.70) / 0.05) ** 2))
A *= (bord * roues)[..., None]
A *= 0.075 / A.mean()                                                                  # (2e réglage) bitume plus sombre, comme la photo de l'utilisateur
Image.fromarray(srgb(A)).save(O + 'T_MR_Asphalte_C.png'); Image.fromarray(N.astype(np.uint8)).save(O + 'T_MR_Asphalte_N.png')
# --- asphalte uni (bouche-trous) : une répétition = 4 m ---
P = lin(charger('Asphalt_Road__8K_Albedo', 2048)); P *= 0.075 * 0.97 / P.mean()
Image.fromarray(srgb(P)).save(O + 'T_MR_Plaque_C.png'); Image.fromarray(charger('Asphalt_Road__4K_Normal', 2048).astype(np.uint8)).save(O + 'T_MR_Plaque_N.png')
# --- trottoir ---
W = lin(charger('Sidewalks__8K_Albedo', 2048)); W = W / W.mean()
lw = W.mean(2); joint = np.clip((np.median(lw) * 0.82 - lw) / 0.3, 0, 1)          # joints des dalles (plus sombres que la médiane)
W = (W - 1) * 0.55 + 1                                                               # dalles plus unies, gris clair
W *= (1 - 0.55 * joint)[..., None]; W *= 0.27 / W.mean()                          # (2e réglage) trottoir clair, joints marqués
Image.fromarray(srgb(W)).save(O + 'T_MR_Trottoir_C.png'); Image.fromarray(charger('Sidewalks__2K_Normal', 2048).astype(np.uint8)).save(O + 'T_MR_Trottoir_N.png')
# --- granit des bordures (face + dessus de 25 cm, M_ihuu3v) : gris clair moucheté, joint tous les ~1 m (bord u = 0) ---
rng = np.random.default_rng(3); G = np.full((1024, 1024, 3), 0.42)
G *= (lin(charger('Sidewalks__T_sidewalk_concreteNoLines_Color', 1024)) / 0.18) ** 0.35 * 0.9
for taille, n, f in ((1, 60000, 0.55), (2, 9000, 0.6), (1, 40000, 1.5)):
    ys, xs = rng.integers(0, 1024 - taille, n), rng.integers(0, 1024 - taille, n)
    for dy in range(taille):
        for dx in range(taille): G[ys + dy, xs + dx] *= f
G[:, :5] *= 0.45; G[:, -3:] *= 0.6
Image.fromarray(srgb(G)).save(O + 'T_MR_Granit_C.png')
# --- caniveau : 2 pavés par mètre (u), une rangée de 30 cm (v), joints ---
C2 = lin(charger('Sidewalks__T_sidewalk_concreteNoLines_Color', 1024))[:512] ; C2 *= 0.30 / C2.mean()
for x0 in (0, 512): C2[:, max(0, x0 - 3):x0 + 4] *= 0.4
C2[:5] *= 0.5; C2[-5:] *= 0.5
Image.fromarray(srgb(C2)).save(O + 'T_MR_Caniveau_C.png')
for f in sorted(os.listdir(O)): print(f, os.path.getsize(O + f) // 1024, 'Ko')
