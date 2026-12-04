"""Controle une LUT cuite au format du materiau AVANT de reconstruire le paquet : on rejoue
exactement le math du HLSL (echantillonnage bilineaire rouge/vert dans la tranche, lineaire
entre tranches de bleu) sur nos captures, puis on mesure le domaine obtenu.

Usage : python controle_lut.py [chemin_lut.png]
"""
import os
import sys

import numpy as np
from skimage.color import lab2rgb, rgb2lab

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
LUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
SOURCE = os.environ.get('DOMAINE_NOTRE', os.path.join(RACINE, 'resultats_opencode', 'domaine_source'))
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]


def lire(chemin, n):
    import cv2
    strip = cv2.cvtColor(cv2.imread(chemin, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float64) / 255.0
    g = np.zeros((n, n, n, 3), dtype=np.float64)
    for k in range(n):
        g[:, :, k] = np.transpose(strip[:, k * n:(k + 1) * n, :], (1, 0, 2))
    return g


def echantillonner(c, table, entree_lineaire=True):
    """Reproduit le HLSL : n = TailleLut = nombre de cas par axe (33).

    c : couleur DISPLAY de l'image (0-1). Le shader, lui, indexe avec la couleur lineaire de
    scene (le materiau remplace le tonemapper), on convertit donc d'abord en lineaire ; la
    valeur lue dans la texture est elle deja une couleur display (sortie finale).
    """
    n = table.shape[0]
    if entree_lineaire:
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    w = c * ((n - 1.0) / n) + 0.5 / n
    bz = c[..., 2] * (n - 1.0)
    b0 = np.minimum(np.floor(bz), n - 2.0).astype(int)
    t = np.clip(bz - b0, 0, 1)
    x = (w[..., 0] * (n - 1) + 0.5).astype(int).clip(0, n - 1)      # colonne rouge
    y = (w[..., 1] * (n - 1) + 0.5).astype(int).clip(0, n - 1)       # ligne verte
    s0 = table[x, y, b0]
    s1 = table[x, y, b0 + 1]
    return s0 * (1 - t[..., None]) + s1 * t[..., None]


def main():
    import cv2
    n = int(np.round(np.sqrt(np.asarray(cv2.imread(LUT, cv2.IMREAD_COLOR)).shape[1])))
    table = lire(LUT, n)
    print('LUT', LUT, '|', n, 'cas par axe (TailleLut)')
    # controle de coherence : la grille des centres de case doit se retrouver
    xs = (np.arange(n) + 0.5) / n
    r3, g3, b3 = np.meshgrid(xs, xs, xs, indexing='ij')
    idb = echantillonner(np.stack([r3, g3, b3], -1), np.stack([r3, g3, b3], -1), entree_lineaire=False)
    print('   ecart max en identite : %.4f (0,03 = arretis de la LUT)' %
          np.abs(idb - np.stack([r3, g3, b3], -1)).max())

    _, n_ref, f_ref = domaine.corpus(REF, limite=150, graine=1, hud=True)
    fichiers = []
    for rac, _, fs in os.walk(SOURCE):
        fichiers += [os.path.join(rac, f) for f in sorted(fs) if f.endswith('.png')]
    avants, apres = [], []
    nuage_apres = []
    for f in fichiers:
        im = domaine.charger(f)
        if im is None or not domaine.est_valide(im):
            continue
        c = im.astype(np.float64) / 255.0
        # la LUT installee est cuite en espace display (fait valide par l'experimentation
        # test_indexation.py) : le rejeu doit indexer en display, pas en lineaire.
        out = np.clip(echantillonner(c, table, entree_lineaire=False), 0, 1)
        avants.append(domaine.decrire(im))
        img2 = (out * 255.0).astype(np.uint8)
        apres.append(domaine.decrire(img2))
        nuage_apres.append(domaine.pixels_lab(img2))
    if not avants:
        print('aucune image source')
        return 1
    m_a, m_b = domaine.moyenne(avants), domaine.moyenne(apres)
    m_ref = domaine.moyenne([domaine.decrire(domaine.charger(f), domaine.masque_hud(domaine.charger(f)))
                             for f in f_ref[:60]])
    print('\n%-14s %10s %10s %10s' % ('mesure', 'reference', 'source', 'apres LUT'))
    for k in ('L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'C_moy', 'C_p95', 'satHSV_moy',
              'a_moy', 'b_moy', 'a_ecart', 'b_ecart', 'gradient_moy', 'gradient_p90'):
        print('%-14s %10.2f %10.2f %10.2f' % (k, m_ref[k], m_a[k], m_b[k]))
    d_a = domaine.wasserstein_tranche(np.vstack([domaine.pixels_lab(domaine.charger(f))
                                                 for f in fichiers
                                                 if domaine.est_valide(domaine.charger(f))]), n_ref)
    d_b = domaine.wasserstein_tranche(np.vstack(nuage_apres), n_ref)
    print('\ndistance de domaine : %.3f -> %.3f (%+.0f %%)' % (d_a, d_b, 100 * (d_a - d_b) / d_a))
    return 0


if __name__ == '__main__':
    sys.exit(main())
