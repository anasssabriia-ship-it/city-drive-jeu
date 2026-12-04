"""Cuire la transformation ajustee au format reellement utilise par le jeu.

Le rendu de Casa passe par M_Casa_Rendu (noeud Custom) qui echantillonne sa propre LUT,
T_Casa_Lut, avec la convention three.js : 33 tranches de bleu de 33 px de large (rouge en x,
vert en y), soit 1089 x 33, centre de case = i/32. Le volume PostProcess_GTA6 et son
« Color Grading LUT » ne sont pas sur le chemin applique.

Usage : python cuire_lut_materiau.py [force_l force_ab force_chroma] [sortie.png]
"""
import os
import sys

import numpy as np
import cv2
from skimage.color import lab2rgb, rgb2lab

sys.path.insert(0, os.path.dirname(__file__))
import domaine
import ajuster_domaine as adj

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
# Le domaine de reference est le corpus de captures du jeu le plus recent : dossier passe en
# parametre (resultats_opencode/domaine_actuel par defaut, ou le dossier d'une combinaison
# choisie par optimiser_contraste.py).
NOTRE = [os.environ.get('DOMAINE_NOTRE',
                        os.path.join(RACINE, 'resultats_opencode', 'domaine_actuel'))]
SORTIE = os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
N = 33          # cas par axe, comme TailleLut dans le materiau
# Le materiau est en BlendableLocation = BL_REPLACING_TONEMAPPER. On aurait pu croire qu'il indexe
# donc la LUT avec la couleur lineaire de scene : mesure faite, la cuisson en mode « lineaire »
# degrade le resultat (distance 4,355 contre 2,688 en « display »). Le mode par reste donc
# display, et l'autre est garde pour d'autres essais (INDEXATION=lineaire).
INDEXATION = os.environ.get('INDEXATION_LUT', 'display')


def encode_srgb(v):
    """Lineaire -> display (sRGB)."""
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def decode_srgb(v):
    """Display -> lineaire."""
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def grille(n):
    x = np.arange(n) / (n - 1.0)
    r, g, b = np.meshgrid(x, x, x, indexing='ij')
    return np.stack([r, g, b], axis=-1)


def vers_strip(couleurs, n=N):
    """[rouge, vert, bleu, 3] -> image (n, n*n, 3) : tranche k de bleu a x = k*n."""
    strip = np.zeros((n, n * n, 3), dtype=np.float64)
    for k in range(n):
        strip[:, k * n:(k + 1) * n, :] = np.transpose(couleurs[:, :, k], (1, 0, 2))
    return strip


def lire_strip(chemin, n=N):
    """Relit une LUT deja cuite (strip 1089x33) -> grille [rouge, vert, bleu, 3] de ses valeurs."""
    strip = cv2.imread(chemin, cv2.IMREAD_COLOR)
    if strip is None:
        raise FileNotFoundError(chemin)
    strip = cv2.cvtColor(strip, cv2.COLOR_BGR2RGB).astype(np.float64) / 255.0
    grille = np.zeros((n, n, n, 3), dtype=np.float64)
    for k in range(n):
        bloc = strip[:, k * n:(k + 1) * n, :]          # [vert, rouge, 3]
        grille[:, :, k] = np.transpose(bloc, (1, 0, 2))
    return grille


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = [float(a) for a in args[:4]] if len(args) >= 4 else \
        [adj.FORCE_L, adj.FORCE_AB, adj.FORCE_CHROMA, adj.FORCE_TEINTE]
    if len(args) == 3:
        force = [float(a) for a in args] + [adj.FORCE_TEINTE]
    base = None
    for a in sys.argv[1:]:
        if a.startswith('--base='):
            base = a.split('=', 1)[1]
    _, n_ref, f_ref = domaine.corpus(REF, limite=150, graine=1, hud=True)
    _, n_nos, f_nos = domaine.corpus(NOTRE, limite=40, graine=2)
    # stats et nuages calculates IMAGE PAR IMAGE (le pool de corpus biaise chroma et luminance)
    decs_ref, nuages_ref = [], []
    for f in f_ref[:80]:
        im = domaine.charger(f)
        if im is None:
            continue
        m = domaine.masque_hud(im)
        decs_ref.append(domaine.decrire(im, m))
        nuages_ref.append(domaine.pixels_lab(im, masque=m))
    m_ref = domaine.moyenne(decs_ref)
    nuages = []
    for f in f_nos:
        im = domaine.charger(f)
        if im is not None:
            nuages.append(domaine.pixels_lab(im))
    tr = adj.Transfert(*force).ajuster_par_image(
        nuages, nuages_ref, m_ref,
        appariement_lumiere=(os.environ.get('APPARIEMENT', '0') == '1'))
    print('appariement par condition d’eclairage :',
          'actif' if os.environ.get('APPARIEMENT', '0') == '1' else 'inactif (cible poolée)')
    biais = float(os.environ.get('BIAIS_L', '0'))
    if biais:
        tr.b_l += biais
        print('biais de luminance supplementaire : %+.2f' % biais)
    print('parametres : pente L %.3f, decalage L %+.2f, releveur noir %.2f, '
          'moments a*/b* %s -> %s' % (tr.k_l, tr.b_l, tr.toe,
                                      np.round(tr.mu_s, 2), np.round(tr.mu_t, 2)))

    rgb = grille(N).astype(np.float64)
    if INDEXATION == 'lineaire':
        # le HLSL indexe avec la couleur lineaire de scene : la valeur de la case i/(n-1)
        # correspond donc a l'entree lineaire i/(n-1), qu'il faut encoder en display avant
        # d'appliquer la transformation (qui est definie en espace perceptuel display).
        rgb_entree = encode_srgb(rgb)
    else:
        rgb_entree = rgb
    if base is not None:
        print('(!) mode lineaire : la composition avec une LUT existante n est pas utilisee,'
              ' on recalibre depuis le domaine nu.')
    out = np.clip(lab2rgb(tr.appliquer_lab(rgb2lab(rgb_entree))), 0, 1)
    # le plancher de noir doit etre DANS la LUT : le jeu echantillonne le strip, il ne passe
    # pas par appliquer_srgb de Python.
    if tr.plancher > 0:
        out = tr.plancher + (1.0 - tr.plancher) * out
    strip = np.clip(vers_strip(out) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    cv2.imwrite(SORTIE, cv2.cvtColor(strip, cv2.COLOR_RGB2BGR))
    print('LUT materiau cuite (%s) : %s %d x %d' % (INDEXATION, SORTIE,
                                                     strip.shape[1], strip.shape[0]))

    # controle : rejouer l'echantillonnage reel (index lineaire) sur une capture
    im = domaine.charger(f_nos[0])
    avant = domaine.decrire(im)
    petit = np.clip(cv2.resize(im, (960, 540)).astype(np.float32) / 255.0, 0, 1).astype(np.float64)
    entree = encode_srgb(decode_srgb(petit)) if INDEXATION == 'lineaire' else petit
    apres = domaine.decrire(np.clip(lab2rgb(tr.appliquer_lab(rgb2lab(entree)))
                                   * 255.0, 0, 255).astype(np.uint8))
    m_ref = domaine.moyenne([domaine.decrire(domaine.charger(f)) for f in f_ref[:25]])
    print('%-12s %9s %9s %9s' % ('mesure', 'reference', 'avant', 'apres'))
    for c in ('L_moy', 'L_noir', 'C_moy', 'C_p95', 'satHSV_moy', 'a_moy', 'b_moy'):
        print('%-12s %9.2f %9.2f %9.2f' % (c, m_ref[c], avant[c], apres[c]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
