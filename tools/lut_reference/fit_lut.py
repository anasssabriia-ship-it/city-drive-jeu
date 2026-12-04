"""Table de couleurs 3D (LUT) qui fait passer une capture du jeu aux couleurs de l'image retouchée par IA, au même
cadrage (2026-11-09, l'utilisateur : « un modèle qui fasse ce que fait le modèle de retouche d'image, mais en 3D »).
Paire : jeu_mosquee.png (capture du jeu au départ, avenue vers la mosquée) / ia_mosquee.png (la même vue retouchée).
- l'image IA est ramenée à la taille de la capture (même cadrage ; les points SIFT ne tiennent pas : l'IA redessine) ;
- les deux images sont floutées (l'IA ajoute ou déplace des objets : on compare des zones, pas des pixels) ;
- l'interface du jeu (commandes, crédits, mini-carte, compteurs) est masquée ;
- LUT 17^3 ajustée par moindres carrés robustes (Huber, repondérés) avec lissage (laplacien) et un rappel faible
  vers l'identité là où la capture n'a pas de couleurs ; puis rééchantillonnée en 33^3.
Sortie : assets/look/lut_mosquee.bin (33^3 x RGBA8, r le plus rapide, espace sRGB d'affichage), lut_mosquee.json
(contrôle) et comparaisons/lut_mosquee_20261109/ (capture, capture + LUT, image IA).
    python3 tools/lut_reference/fit_lut.py"""
import json
from pathlib import Path
import numpy as np, cv2
from scipy import sparse
from scipy.sparse.linalg import lsqr
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
OUT = ROOT / 'assets/look'; OUT.mkdir(parents=True, exist_ok=True)
CMP = ROOT / 'comparaisons/lut_mosquee_20261109'; CMP.mkdir(parents=True, exist_ok=True)
A = cv2.imread(str(HERE / 'jeu_mosquee.png'))[..., ::-1].astype(np.float32) / 255
H, W = A.shape[:2]
B = cv2.resize(cv2.imread(str(HERE / 'ia_mosquee.png')), (W, H), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255
mask = np.ones((H, W), bool)
mask[:245, :1335] = False            # (panneau des commandes)
mask[:130, 1420:] = False            # (étoiles, argent, heure, police)
mask[770:, :] = False                # (crédits, bas de l'écran)
cv2.circle(mask.view(np.uint8), (115, 760), 115, 0, -1)
S = 7.0
Ab, Bb = cv2.GaussianBlur(A, (0, 0), S), cv2.GaussianBlur(B, (0, 0), S)
ys, xs = np.nonzero(mask[::3, ::3]); ys, xs = ys * 3, xs * 3
X, Y = Ab[ys, xs], Bb[ys, xs]
N = 17; n = N ** 3


def weights(X):
    """Interpolation trilinéaire : indices des 8 sommets et poids."""
    g = np.clip(X, 0, 1) * (N - 1); i0 = np.minimum(g.astype(int), N - 2); f = g - i0
    idx, w = [], []
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                idx.append((i0[:, 0] + dr) + (i0[:, 1] + dg) * N + (i0[:, 2] + db) * N * N)
                w.append((f[:, 0] if dr else 1 - f[:, 0]) * (f[:, 1] if dg else 1 - f[:, 1]) * (f[:, 2] if db else 1 - f[:, 2]))
    return np.stack(idx, 1), np.stack(w, 1)


# (essai 1 : régression pixel à pixel des images floutées -> image ternie ; essai 2 : transfert de distribution 3D
# complet (Pitié) -> ombres violettes, dessous du store vert : il recopie les différences de contenu.) Essai 3, retenu :
# un étalonnage contraint, en Lab : (1) la courbe de clarté L qui fait correspondre les histogrammes (lissée,
# monotone) ; (2) la saturation (chroma) multipliée selon la clarté, rapport des chromas médians par tranche de L
# (borné 0,95 .. 1,6) ; (3) une légère dominante a/b selon la clarté (ombres / lumières, bornée à ±5).
XA = A[mask][::2]; XB = B[mask][::2]
lab = lambda C: cv2.cvtColor(C.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float64)
rgb = lambda Lb: cv2.cvtColor(Lb.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_LAB2RGB).reshape(-1, 3).astype(np.float64)
LA, LB = lab(XA), lab(XB)
Q = np.linspace(0, 1, 129)
qa, qb = np.quantile(LA[:, 0], Q), np.quantile(LB[:, 0], Q)
qb = np.convolve(np.pad(qb, 6, mode='edge'), np.ones(13) / 13, 'valid'); qb = np.maximum.accumulate(qb)
qa = np.maximum.accumulate(qa + np.arange(len(qa)) * 1e-9)
qa = np.r_[0, qa, 100]; qb = np.r_[0, qb, 100]                                      # (noir et blanc restent en place)
def courbe(l): return np.interp(l, qa, qb)
bins = np.linspace(0, 100, 11); mid = (bins[:-1] + bins[1:]) / 2
chA, chB = np.hypot(LA[:, 1], LA[:, 2]), np.hypot(LB[:, 1], LB[:, 2])
LmB = courbe(LA[:, 0])                                                              # (on compare à clarté égale après courbe)
rat, da, db = [], [], []
for lo, hi in zip(bins[:-1], bins[1:]):
    ia = (LmB >= lo) & (LmB < hi); ib = (LB[:, 0] >= lo) & (LB[:, 0] < hi)
    if ia.sum() > 500 and ib.sum() > 500:
        rat.append(np.median(chB[ib]) / max(np.median(chA[ia]), 1e-3))
        da.append(np.median(LB[ib, 1]) - np.median(LA[ia, 1])); db.append(np.median(LB[ib, 2]) - np.median(LA[ia, 2]))
    else: rat.append(np.nan); da.append(np.nan); db.append(np.nan)
def lisse(v, lo, hi, neutre):
    v = np.array(v, float); ok = ~np.isnan(v); v = np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok])
    v = np.convolve(np.pad(v, 1, mode='edge'), [.25, .5, .25], 'valid'); return np.clip(v, lo, hi)
RAT, DA, DB = lisse(rat, .95, 1.6, 1), lisse(da, -5, 5, 0), lisse(db, -5, 5, 0)
print('courbe L', np.round(courbe(np.array([10, 25, 50, 75, 90])), 1).tolist(), 'chroma x', np.round(RAT, 2).tolist())
print('dominante a', np.round(DA, 1).tolist(), 'b', np.round(DB, 1).tolist())
def transfer(C, force=1.0):
    C = np.asarray(C, np.float64); Lc = lab(C); L2 = courbe(Lc[:, 0])
    k = np.interp(L2, mid, RAT); Lc2 = np.c_[L2, Lc[:, 1] * k + np.interp(L2, mid, DA), Lc[:, 2] * k + np.interp(L2, mid, DB)]
    out = rgb(Lc2); return np.clip(C + (out - C) * force, 0, 1)
FORCE = 0.85                                                                          # (un peu moins que l'IA : rendu moins outré)
N = 33
g = np.stack(np.meshgrid(np.linspace(0, 1, N), np.linspace(0, 1, N), np.linspace(0, 1, N), indexing='ij'), -1)
ident = g.transpose(2, 1, 0, 3).reshape(-1, 3)
lut = transfer(ident, FORCE)
# lissage léger de la table (évite les marches entre cases voisines)
L3 = lut.reshape(N, N, N, 3)
for ax in range(3):
    L3 = (np.roll(L3, 1, ax) + 2 * L3 + np.roll(L3, -1, ax)) / 4 * 1 + 0 * L3
    sl = [slice(None)] * 4; sl[ax] = 0; L3[tuple(sl)] = lut.reshape(N, N, N, 3)[tuple(sl)]
    sl[ax] = N - 1; L3[tuple(sl)] = lut.reshape(N, N, N, 3)[tuple(sl)]
lut = np.clip(L3.reshape(-1, 3), 0, 1)


def apply(img, lut, Nn):
    flat = img.reshape(-1, 3); g = np.clip(flat, 0, 1) * (Nn - 1); i0 = np.minimum(g.astype(int), Nn - 2); f = g - i0
    out = np.zeros_like(flat)
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                ww = (f[:, 0] if dr else 1 - f[:, 0]) * (f[:, 1] if dg else 1 - f[:, 1]) * (f[:, 2] if db else 1 - f[:, 2])
                out += ww[:, None] * lut[(i0[:, 0] + dr) + (i0[:, 1] + dg) * Nn + (i0[:, 2] + db) * Nn * Nn]
    return out.reshape(img.shape)


lut33 = lut; N2 = N
rgba = np.concatenate([np.round(lut33 * 255), np.full((len(lut33), 1), 255)], 1).astype(np.uint8)
(OUT / 'lut_mosquee.bin').write_bytes(rgba.tobytes())
G = apply(A, lut, N)
mA, mG = (Ab[mask] - Bb[mask]), (cv2.GaussianBlur(G, (0, 0), S)[mask] - Bb[mask])
stats = {'taille': N2, 'ordre': 'r + g*N + b*N*N, RGBA8, sRGB',
         'ecart_moyen_avant': float(np.abs(mA).mean()), 'ecart_moyen_apres': float(np.abs(mG).mean()),
         'moyennes': {k: np.round(v[mask].reshape(-1, 3).mean(0) * 255, 1).tolist() for k, v in (('jeu', A), ('jeu_lut', G), ('ia', B))}}
(OUT / 'lut_mosquee.json').write_text(json.dumps(stats, indent=1, ensure_ascii=False))
print(json.dumps(stats, ensure_ascii=False))
for name, im in (('1_jeu', A), ('2_jeu_lut', G), ('3_ia', B)):
    cv2.imwrite(str(CMP / f'{name}.jpg'), (np.clip(im, 0, 1)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
