"""Visage du nouveau joueur d'après la planche de l'utilisateur (2026-11-23, « affiner son visage car il ne ressemble pas à
l'image de référence ») : le portrait de face (reference/planche.png, crop 60..480 x 640..1060) est calé sur le rendu
orthographique de face de la tête (rendu_ortho.py, centre x 0 / z 1,75 m, 0,36 m pour 1000 px) par les yeux et la bouche
(échelle 1,93, milieu des yeux réf. (162,5 ; 150) -> rendu (507,5 ; 423,5)), puis projeté sur la texture couleur dans
l'espace UV, triangle par triangle (tete.npz de preparer.py) :
  - poids = face tournée vers l'avant (n . -Y de 0,35 à 0,75), fondu sous le menton et sur les côtés ;
  - crâne (au-dessus du front, hors projection) : chaume de cheveux lissé et ramené à la teinte de la peau du front de la
    référence (crâne rasé de la planche) ;
  - verres : la projection garde les yeux bleus de la planche ; la monture d'origine (brune) passe au noir.
Sortie : travail/texture_visage.png.
    python tools/personnage_maroc/visage.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
R = Path('C:/dev/game/resultats_codex/personnage_maroc_20261123'); W = R / 'travail'
d = np.load(W / 'tete.npz'); P, N, T, TUV = d['P'], d['N'], d['T'], d['TUV']
tex = Image.open(R / 'source/texture_diffuse.png').convert('RGB'); TW, TH = tex.size; A = np.asarray(tex).astype(np.float32)
ref = np.asarray(Image.open(R / 'reference/planche.png').convert('RGB')).astype(np.float32)
CX, CZ, S, RES = 0.0, 1.75, 0.36, 1000
K, M_REF, M_REN, CROP = 1.93, np.array([162.5, 150.0]), np.array([507.5, 423.5]), np.array([60, 640])
def rendu_px(p): return np.array([(p[..., 0] - CX) / S * RES + RES / 2, (CZ - p[..., 2]) / S * RES + RES / 2]).T if p.ndim == 1 else np.stack([(p[..., 0] - CX) / S * RES + RES / 2, (CZ - p[..., 2]) / S * RES + RES / 2], -1)
def ref_px(r): return (r - M_REN) / K + M_REF + CROP
def echant(img, xy):
    x = np.clip(xy[..., 0], 0, img.shape[1] - 1.001); y = np.clip(xy[..., 1], 0, img.shape[0] - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
peau = ref[640 + 75:640 + 100, 60 + 140:60 + 185].reshape(-1, 3).mean(0)       # front de la référence
flou = np.asarray(tex.filter(ImageFilter.GaussianBlur(28))).astype(np.float32)
local = np.asarray(tex.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
out = A.copy(); poids_tot = np.zeros((TH, TW), np.float32)
for t, uv in zip(T, TUV):
    p3 = P[t]; n = N[t].mean(0); n /= np.linalg.norm(n) + 1e-9
    uvp = np.array([[u * TW, (1 - v) * TH] for u, v in uv])          # (glTF : v vers le bas déjà inversé par Blender)
    x0, y0 = np.floor(uvp.min(0)).astype(int); x1, y1 = np.ceil(uvp.max(0)).astype(int)
    if x1 - x0 > 200 or y1 - y0 > 200: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
    a_, b_, c_ = uvp; den = (b_[1] - c_[1]) * (a_[0] - c_[0]) + (c_[0] - b_[0]) * (a_[1] - c_[1])
    if abs(den) < 1e-9: continue
    l1 = ((b_[1] - c_[1]) * (gx - c_[0]) + (c_[0] - b_[0]) * (gy - c_[1])) / den
    l2 = ((c_[1] - a_[1]) * (gx - c_[0]) + (a_[0] - c_[0]) * (gy - c_[1])) / den; l3 = 1 - l1 - l2
    m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
    if not m.any(): continue
    pw = l1[..., None] * p3[0] + l2[..., None] * p3[1] + l3[..., None] * p3[2]
    ix, iy = np.clip(np.floor(gx).astype(int), 0, TW - 1), np.clip(np.floor(gy).astype(int), 0, TH - 1)
    rp = rendu_px(pw); col = echant(ref, ref_px(rp))
    wf = np.clip((-n[1] - 0.05) / 0.35, 0, 1)        # (côtés compris : l'ancienne barbe dépassait)
    # (pas le fond noir de la planche) : dans l'ellipse de la tête de la référence, fondu sur 6 %
    q = ref_px(rp) - CROP; e = np.hypot((q[..., 0] - 164) / 104, (q[..., 1] - 176) / 150)
    wf = wf * np.clip((1.0 - e) / 0.06, 0, 1)
    wz = np.clip((790 - rp[..., 1]) / 40, 0, 1) * np.clip((rp[..., 1] - 150) / 170, 0, 1)   # sous le menton / haut du crâne
    w = (wf * wz) * m
    # crâne rasé : au-dessus du front (z > 1,815), hors projection
    wc = np.clip((pw[..., 2] - 1.765) / 0.03, 0, 1) * m * (1 - w)
    base = out[iy, ix]
    chauve = peau * (0.93 + 0.07 * flou[iy, ix].mean(-1, keepdims=True) / max(float(flou[iy, ix].mean()), 1))   # teinte du front, à peine modulée
    base = base * (1 - wc[..., None]) + chauve * wc[..., None]
    res = base * (1 - w[..., None]) + col * w[..., None]
    # monture : bande des lunettes (rendu y 360..530), hors intérieur des verres, texel d'origine plus sombre que son voisinage
    verre = (((rp[..., 0] > 330) & (rp[..., 0] < 482)) | ((rp[..., 0] > 540) & (rp[..., 0] < 690))) & (rp[..., 1] > 392) & (rp[..., 1] < 502)
    bande = (rp[..., 1] > 360) & (rp[..., 1] < 530) & (np.abs(pw[..., 0]) < 0.11)
    nez = (rp[..., 0] > 470) & (rp[..., 0] < 552) & (rp[..., 1] > 412)
    mont = bande & ~verre & ~nez & m & (pw[..., 1] < -0.100) & (A[iy, ix].mean(-1) < 135)   # monture : en avant du visage, sombre
    res[mont] = (22, 21, 20)
    out[iy, ix] = res
    poids_tot[iy, ix] = np.maximum(poids_tot[iy, ix], w)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(W / 'texture_visage.png')
print('texels projetés', int((poids_tot > 0.5).sum()))
