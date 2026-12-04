"""Livrée Casabus (photo resultats_codex/7A4WDG3JXJFMRGS3WKGCWCVEWQ.avif, 2026-11-22) peinte sur l'atlas du bus
(src_1.png) d'après la position 3D de chaque texel (pos.npy, carte_uv.py) :
moitié avant jaune sous les vitres, moitié arrière / bandeau haut / toit / arrière gris anthracite, vitres et joints
noirs gardés (grandes zones sombres de l'atlas), grand « C » blanc à l'avant, arc blanc après la porte avant,
« casabus » blanc, carré jaune « CA » derrière la roue arrière. Sortie T_Casabus_C.png (1024).
    python tools/bus_casa/livree.py"""
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ICI = Path(__file__).parent; OUT = Path(r'C:\dev\game\comparaisons\bus_casa_20261122')
src = cv2.imread(str(ICI / 'src_1.png'), cv2.IMREAD_UNCHANGED)
alpha = src[..., 3] if src.shape[2] == 4 else None
src = src[..., :3].astype(np.float32)
pos = np.load(ICI / 'pos.npy'); nrm = np.load(ICI / 'nrm.npy'); ok = np.isfinite(pos[..., 0]); S = src.shape[0]
X, Y, Z = pos[..., 0], pos[..., 1], pos[..., 2]
ZA, ZR = -6.31, 5.97; L = ZR - ZA; YB, YH = -1.335, 1.32
f = (Z - ZA) / L                                     # 0 avant, 1 arrière
lum = src.mean(2)
# vitres / joints : grandes zones sombres (les chiffres et petits détails sombres sont repeints)
sombre = (lum < 60).astype(np.uint8)
vitres = cv2.morphologyEx(sombre, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)).astype(bool)
# hauteur du bas des vitres sur les flancs (texels sombres des flancs)
flanc = ok & (np.abs(nrm[..., 0]) > 0.7)
tr = np.arange(-1.35, 1.35, 0.05)
fr = np.array([(lum[flanc & (Y >= y) & (Y < y + 0.05)] < 60).mean() if (flanc & (Y >= y) & (Y < y + 0.05)).any() else 0 for y in tr])
bande = tr[fr > 0.85]                                 # bande des vitres (presque tout sombre sur toute la longueur)
y_bas_vitre = bande.min(); y_haut_vitre = bande.max() + 0.05
print('vitres de %.2f à %.2f m' % (y_bas_vitre, y_haut_vitre))
JAUNE = np.array([30, 190, 248], np.float32)        # BGR, jaune Casabus
GRIS = np.array([66, 62, 60], np.float32)           # anthracite
GRIS_TOIT = np.array([96, 94, 92], np.float32)
BLANC = np.array([245, 245, 245], np.float32)
col = np.zeros_like(src); col[:] = GRIS
avant = f < 0.47
bas = Y < y_bas_vitre + 0.02
face_av = ok & (nrm[..., 2] < -0.6); face_ar = ok & (nrm[..., 2] > 0.6); toit = ok & (nrm[..., 1] > 0.6)
col[ok & avant & bas] = JAUNE
col[face_av & (Y < y_bas_vitre + 0.25)] = JAUNE
col[face_av & (Y > y_haut_vitre)] = GRIS
col[toit] = GRIS_TOIT
# motifs blancs et textes : toile 2D par flanc, u vers la droite de l'observateur, v vers le haut (en cm)
def toile(cote):
    """cote = -1 : flanc -x (avant à gauche, comme la photo), +1 : flanc +x (avant à droite)."""
    W, H = int(L * 100) + 1, int((YH - YB) * 100) + 1
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    def U(z): return int(((z - ZA) if cote < 0 else (ZR - z)) * 100)
    def V(y): return int((YH - y) * 100)
    yb, yh = YB + 0.25, y_bas_vitre - 0.06                    # bande jaune utile
    cy = (yb + yh) / 2; r = (yh - yb) / 2 * 0.95
    # grand « C » à l'avant (anneau ouvert vers l'arrière)
    zc = ZA + 1.25
    box = [min(U(zc - r), U(zc + r)), V(cy + r), max(U(zc - r), U(zc + r)), V(cy - r)]
    ouvert = 0 if cote < 0 else 180
    d.arc(box, ouvert + 40, ouvert + 320, fill=255, width=int(r * 100 * 0.36))
    # arc blanc après la porte avant (quart d'anneau)
    z2 = ZA + 4.55; r2 = r * 1.25
    box = [min(U(z2 - r2), U(z2 + r2)), V(cy + r2 - 0.05), max(U(z2 - r2), U(z2 + r2)), V(cy - r2 - 0.05)]
    d.arc(box, (200 if cote < 0 else -20), (270 if cote < 0 else 340) if cote < 0 else 340, fill=255, width=int(r2 * 100 * 0.22))
    # « casabus »
    try: ft = ImageFont.truetype('arialbd.ttf', 34)
    except OSError: ft = ImageFont.load_default()
    zt = ZA + 4.9 if cote < 0 else ZA + 5.75
    d.text((U(zt), V(y_bas_vitre - 0.12)), 'casabus', font=ft, fill=255)
    # carré « CA » derrière la roue arrière : blanc = 255 (lettres), 128 = fond jaune
    zq = ZR - 1.55; c = 0.36
    x0, x1 = sorted([U(zq - c / 2), U(zq + c / 2)])
    d.rectangle([x0, V(y_bas_vitre - 0.05), x1, V(y_bas_vitre - 0.05 - c)], fill=128)
    ft2 = ImageFont.truetype('arialbd.ttf', 22)
    d.text((x0 + 4, V(y_bas_vitre - 0.12)), 'CA', font=ft2, fill=255)
    return np.array(im), U, V
for cote in (-1, 1):
    t, U, V = toile(cote)
    sel = ok & (np.sign(nrm[..., 0]) == cote) & (np.abs(nrm[..., 0]) > 0.6) & ~vitres
    ys, xs = np.nonzero(sel)
    u = (((Z[ys, xs] - ZA) if cote < 0 else (ZR - Z[ys, xs])) * 100).astype(int); v = ((YH - Y[ys, xs]) * 100).astype(int)
    m = (u >= 0) & (u < t.shape[1]) & (v >= 0) & (v < t.shape[0])
    val = np.zeros(len(ys), np.uint8); val[m] = t[v[m], u[m]]
    col[ys[val == 255], xs[val == 255]] = BLANC
    col[ys[val == 128], xs[val == 128]] = JAUNE
# relief / salissures de l'atlas d'origine gardés en multiplication douce
det = lum / (cv2.GaussianBlur(lum, (0, 0), 12) + 1)
out = col * np.clip(det, 0.75, 1.15)[..., None]
out[vitres] = src[vitres]
out[~ok] = src[~ok]
out = np.clip(out, 0, 255).astype(np.uint8)
if alpha is not None: out = np.dstack([out, alpha])
cv2.imwrite(str(ICI / 'T_Casabus_C.png'), out); cv2.imwrite(str(OUT / 'atlas_casabus.png'), out[..., :3])
print('OK T_Casabus_C.png')
