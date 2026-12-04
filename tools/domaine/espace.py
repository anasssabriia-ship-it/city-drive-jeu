"""Espace latent d'apparence : chaque image est resumee par un vecteur de descripteurs
classiques (couleur, texture, structure, nettete), puis projete par ACP sur les deux
corpus melanges. La distance entre les deux domains est une distance de Frechet
(ecart de type FID) dans cet espace : 0 = memes distributions.

C'est la version « apprentissage non profond » de ce que donne un reseau de prediction
de caractéristiques : on compare les distributions, pas les images deux a deux.
"""
import numpy as np
from skimage.feature import local_binary_pattern, hog
from skimage.color import rgb2lab
import cv2

NB_HUE = 24
NB_L = 20
NB_C = 16
GRILLE_HOG = (4, 2)
NB_ORIENT = 8


def vecteur(im):
    """im : RGB uint8 -> vecteur d'apparence (longueur ~110)."""
    L = rgb2lab(im.astype(np.float32) / 255.0)
    l, a, b = L[..., 0], L[..., 1], L[..., 2]
    c = np.hypot(a, b)
    im8 = np.clip(im, 0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(im8, cv2.COLOR_RGB2HSV_FULL)
    hue = hsv[..., 0].astype(np.float32) * 360.0 / 255.0
    poids = c / (c.max() + 1e-6)

    hl, _ = np.histogram(l, bins=NB_L, range=(0, 100), density=True)
    hc, _ = np.histogram(c, bins=NB_C, range=(0, 100), density=True)
    hh, _ = np.histogram(hue, bins=NB_HUE, range=(0, 360), weights=poids, density=True)
    moments = np.array([l.mean(), l.std(), a.mean(), a.std(), b.mean(), b.std(),
                        c.mean(), np.percentile(c, 95)])

    # texture : LBP uniforme sur la luminance reduite
    petit = cv2.resize(l, (256, 144), interpolation=cv2.INTER_AREA)
    petit8 = np.clip(petit, 0, 99).astype(np.uint8)
    lbp = local_binary_pattern(petit8, 8, 1.0, method='uniform')
    h_lbp, _ = np.histogram(lbp, bins=10, range=(0, 10), density=True)

    # structure : histogramme d'orientations de gradients par bloc (HOG grossier)
    g = cv2.Sobel(petit, cv2.CV_32F, 1, 0, ksize=3)
    h = cv2.Sobel(petit, cv2.CV_32F, 0, 1, ksize=3)
    mag, ang = cv2.cartToPolar(np.abs(g), np.abs(h), angleInDegrees=True)
    hist_o, _ = np.histogram(ang, bins=NB_ORIENT, range=(0, 180), weights=mag, density=True)
    ny, nx = petit.shape
    hb, wb = GRILLE_HOG
    blocs = []
    for by in range(hb):
        for bx in range(wb):
            m = np.zeros((hb, wb), bool)
            m[by, bx] = True
            s = np.kron(m, np.ones((ny // hb, nx // wb), bool))
            ho, _ = np.histogram(ang[s], bins=NB_ORIENT, range=(0, 180),
                                 weights=mag[s], density=False)
            blocs.append(ho / (ho.sum() + 1e-6))
    hogv = np.concatenate(blocs)

    # nettete / flou
    grad = np.hypot(g, h)
    nett = np.array([grad.mean(), np.percentile(grad, 90), grad.std()])
    # profil vertical (ciel vs sol)
    prof = petit.reshape(petit.shape[0] // 4, 4, -1).mean(axis=(0, 2))
    return np.concatenate([hl, hc, hh, moments, h_lbp, hist_o, hogv, nett, prof]).astype(np.float64)


def noms():
    """Noms des 157 composantes du vecteur, dans l'ordre de concatenation de vecteur()."""
    n = []
    n += ['L* bin %d' % (i + 1) for i in range(NB_L)]
    n += ['chroma bin %d' % (i + 1) for i in range(NB_C)]
    n += ['teinte %d degres' % (i * 15) for i in range(NB_HUE)]
    n += ['L* moyen', 'L* ecart-type', 'a* moyen', 'a* ecart-type', 'b* moyen', 'b* ecart-type',
          'chroma moyenne', 'chroma p95']
    n += ['LBP %d' % (i + 1) for i in range(10)]
    n += ['gradient %d degres' % (i * 22.5) for i in range(NB_ORIENT)]
    for by in range(GRILLE_HOG[0]):
        for bx in range(GRILLE_HOG[1]):
            n += ['bloc %d%d gradient %d' % (by, bx, i * 22.5) for i in range(NB_ORIENT)]
    n += ['gradient moyen', 'gradient p90', 'ecart gradient']
    n += ['bande verticale %d' % (i + 1) for i in range(4)]
    return n


def acp(apprendre, dims=12):
    """ACP centree-reduite sur le corpus melange -> (moyenne, ecart-type, base)."""
    mu = apprendre.mean(axis=0)
    sd = apprendre.std(axis=0) + 1e-9
    z = (apprendre - mu) / sd
    u, s, vt = np.linalg.svd(z - z.mean(axis=0), full_matrices=False)
    base = vt[:dims].T
    return mu, sd, base, float((s[:dims] ** 2).sum() / (s ** 2).sum())


def projeter(matrice, mu, sd, base):
    return ((matrice - mu) / sd) @ base


def frechet(a, b):
    mu_a, mu_b = a.mean(axis=0), b.mean(axis=0)
    ca = np.cov(a, rowvar=False)
    cb = np.cov(b, rowvar=False)
    d = mu_a - mu_b
    from scipy.linalg import sqrtm
    covm = sqrtm(ca @ cb)
    if np.iscomplexobj(covm):
        covm = covm.real
    return float(d @ d + np.trace(ca) + np.trace(cb) - 2 * np.trace(covm))
