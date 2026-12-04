"""Analyse du « domaine » visuel : decrit un corpus d'images, mesure la distance entre deux
corpus, et ajuste une transformation qui rapproche notre rendu des references.

Espace choisi : CIE Lab (D65, sRGB) — perceptuellement uniforme, donc les distances
correspondent a ce que l'oeil voit. Par image :
  - histogrammes de luminance L*, de chroma C*, de teinte h (ponderee par la chroma)
  - moments (moyenne, ecart-type) de L*, a*, b*, percentiles de noir et de blanc
  - chroma moyenne par decile de luminance (l'enveloppe qui dit « trop sature » ou non)
  - energie de gradient (nettette / flou de mouvement) et profil radial (vignettage)
Distance entre corpus : Wasserstein tranche (1-D sur 48 directions) sur les nuages de pixels
Lab, complete par la distance de Frechet dans l'espace latent d'espace.py.
"""
import glob
import os

import numpy as np
from skimage.color import rgb2lab
import cv2

TAILLE_MAX = 640          # redimension pour les statistiques (les moments y sont peu sensibles)
NB_ECHANTILLONS = 40000   # pixels gardes par image pour le Wasserstein


def charger(chemin, taille_max=TAILLE_MAX, rogner=10):
    """Charge, rogne les bords (coins arrondis et cadre de fenetre des captures PrintWindow,
    sinon le 1er percentile de luminance tombe a 0 et fausse toute la mesure des noirs) puis
    redimensionne pour les statistiques."""
    im = cv2.imread(chemin, cv2.IMREAD_COLOR)
    if im is None:
        return None
    h, w = im.shape[:2]
    if rogner and h > 4 * rogner and w > 4 * rogner:
        im = im[rogner:h - rogner, rogner:w - rogner]
        h, w = im.shape[:2]
    f = taille_max / max(h, w)
    if f < 1.0:
        im = cv2.resize(im, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def est_valide(im):
    """Vire les images de chargement, toutes noires, les ecrans de menus et les cartes de texte."""
    if im is None:
        return False
    L = rgb2lab(im.astype(np.float32) / 255.0)
    l = L[..., 0]
    if np.percentile(l, 50) < 4.0:          # quasi noir
        return False
    if l.std() < 6.0:                        # unie (ciel plein, ecran de chargement)
        return False
    bord = np.concatenate([im[:3].reshape(-1, 3), im[-3:].reshape(-1, 3),
                           im[:, :3].reshape(-1, 3), im[:, -3:].reshape(-1, 3)])
    if bord.std(axis=0).mean() < 3.0:        # bande noire autour de l'image
        return False
    # interface / carte de texte : une seule couleur remplit la moitie de l'image
    bin3 = np.round(L / 12).astype(int).reshape(-1, 3)
    compte = np.unique(bin3, axis=0, return_counts=True)[1]
    if compte.max() / len(bin3) > 0.38:
        return False
    if (np.hypot(L[..., 1], L[..., 2]) < 1.5).mean() > 0.55:   # fonds plats, sous-titres
        return False
    # grosse masse noire : camera bloque contre un mur ou interieur non eclaire. Sans ce tri,
    # ces frames tireraient le 1er percentile de noir et la luminance moyenne vers le bas.
    if (l < 2.0).mean() > 0.22:
        return False
    return True


def lab(im):
    return rgb2lab(im.astype(np.float32) / 255.0)


def masque_hud(im):
    """Exclut les coins ou s'affiche le HUD des videos de reference (mini-plan en bas a gauche,
    compteur en bas a droite, bandeau en haut a droite) : leurs couleurs vertes et cyan faussent
    la teinte et la chroma moyennes."""
    h, w = im.shape[:2]
    m = np.ones((h, w), dtype=bool)
    m[int(h * 0.82):, :int(w * 0.17)] = False
    m[int(h * 0.80):, int(w * 0.72):] = False
    m[:int(h * 0.08), int(w * 0.76):] = False
    return m


def nettoyer_hud(im):
    """Remplace les zones HUD par le contenu environnant (inpainting) avant de decrire une
    frame de reference : la mini-plan verte et le compteur fausseraient teinte et chroma."""
    m = (~masque_hud(im)).astype(np.uint8) * 255
    if m.max() == 0:
        return im
    bgr = cv2.cvtColor(im, cv2.COLOR_RGB2BGR)
    fixe = cv2.inpaint(bgr, m, 6, cv2.INPAINT_TELEA)
    return cv2.cvtColor(fixe, cv2.COLOR_BGR2RGB)


def decrire(im, masque=None):
    """Description complete d'une image -> dict de flottants (seriable en JSON).

    Le masque s'applique aux statistiques pixel par pixel ; la nettete et le vignettage
    restent mesures sur toute l'image (le HUD ne represente que quelques pourcents).
    """
    L = lab(im)
    l, a, b = L[..., 0], L[..., 1], L[..., 2]
    C = np.hypot(a, b)
    im8 = np.clip(im, 0, 255).astype(np.uint8)
    hsl = cv2.cvtColor(im8, cv2.COLOR_RGB2HSV_FULL)
    hue = hsl[..., 0].astype(np.float32) * 360.0 / 255.0
    sat = hsl[..., 1].astype(np.float32) / 255.0
    if masque is not None:
        sel = masque
        l_v, a_v, b_v, C_v, hue_v, sat_v = l[sel], a[sel], b[sel], C[sel], hue[sel], sat[sel]
    else:
        l_v, a_v, b_v = l.ravel(), a.ravel(), b.ravel()
        C_v, hue_v, sat_v = C.ravel(), hue.ravel(), sat.ravel()

    gl = cv2.Sobel(l, cv2.CV_32F, 1, 0, ksize=3)
    gh = cv2.Sobel(l, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.hypot(gl, gh)
    yy, xx = np.mgrid[0:l.shape[0], 0:l.shape[1]]
    r = np.hypot((xx / l.shape[1] - 0.5) * 2, (yy / l.shape[0] - 0.5) * 2)

    hist_l, _ = np.histogram(l_v, bins=32, range=(0, 100), density=True)
    hist_c, _ = np.histogram(C_v, bins=32, range=(0, 100), density=True)
    poids = C_v / (C_v.max() + 1e-6)
    hist_h, _ = np.histogram(hue_v, bins=24, range=(0, 360), weights=poids, density=True)

    chroma_lum = []
    for i in range(10):
        dans = (l_v >= i * 10) & (l_v < (i + 1) * 10)
        chroma_lum.append(float(C_v[dans].mean()) if dans.sum() > 50 else 0.0)

    return {
        'L_moy': float(l_v.mean()), 'L_ecart': float(l_v.std()),
        'L_noir': float(np.percentile(l_v, 1)), 'L_blanc': float(np.percentile(l_v, 99.5)),
        'a_moy': float(a_v.mean()), 'a_ecart': float(a_v.std()),
        'b_moy': float(b_v.mean()), 'b_ecart': float(b_v.std()),
        'C_moy': float(C_v.mean()), 'C_mediane': float(np.median(C_v)),
        'C_p95': float(np.percentile(C_v, 95)),
        'satHSV_moy': float(sat_v.mean()),
        'gradient_moy': float(grad.mean()), 'gradient_p90': float(np.percentile(grad, 90)),
        'vignette': float(l[r < 0.5].mean() - l[r > 0.9].mean()),
        'hist_L': [float(v) for v in hist_l],
        'hist_C': [float(v) for v in hist_c],
        'hist_H': [float(v) for v in hist_h],
        'chroma_par_lum': chroma_lum,
    }


def pixels_lab(im, nb=NB_ECHANTILLONS, graine=0, masque=None):
    L = lab(im)
    L = L[masque] if masque is not None else L.reshape(-1, 3)
    idx = np.random.default_rng(graine).choice(len(L), size=min(nb, len(L)), replace=False)
    return L[idx]


def corpus(dossiers, motifs=('*.png', '*.jpg', '*.jpeg'), limite=250, graine=0, hud=False):
    """Charge un corpus d'images valides -> (descriptions, nuage Lab global, fichiers gardes)."""
    fichiers = []
    for d in dossiers:
        if not os.path.isdir(d):
            continue
        for m in motifs:
            fichiers += glob.glob(os.path.join(d, '**', m), recursive=True)
    fichiers = sorted(set(fichiers))
    rng = np.random.default_rng(graine)
    if len(fichiers) > limite:
        fichiers = list(rng.choice(fichiers, size=limite, replace=False))
    decs, nuages, gardes = [], [], []
    for f in fichiers:
        im = charger(f)
        if not est_valide(im):
            continue
        m = masque_hud(im) if hud else None
        decs.append(decrire(im, m))
        nuages.append(pixels_lab(im, masque=m))
        gardes.append(f)
    return decs, (np.vstack(nuages) if nuages else np.zeros((0, 3))), gardes


def wasserstein_tranche(pa, pb, directions=48, graine=0, pas=128):
    """Distance 1-Wasserstein approximee par projection sur des directions aleatoires."""
    if len(pa) == 0 or len(pb) == 0:
        return float('nan')
    rng = np.random.default_rng(graine)
    q = (np.arange(pas) + 0.5) / pas
    pa = pa - pa.mean(axis=0)
    pb = pb - pb.mean(axis=0)
    ech_a = pa[rng.integers(0, len(pa), 20000)]
    ech_b = pb[rng.integers(0, len(pb), 20000)]
    total = 0.0
    for _ in range(directions):
        u = rng.normal(size=3)
        u /= np.linalg.norm(u)
        qa = np.quantile(np.sort(ech_a @ u), q)
        qb = np.quantile(np.sort(ech_b @ u), q)
        total += np.abs(qa - qb).mean()
    return float(total / directions)


def moyenne(decs):
    return {k: float(np.mean([d[k] for d in decs])) for k in decs[0]}


CLES_SCALAIRES = ['L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'a_moy', 'a_ecart', 'b_moy', 'b_ecart',
                  'C_moy', 'C_mediane', 'C_p95', 'satHSV_moy', 'gradient_moy', 'gradient_p90',
                  'vignette']
