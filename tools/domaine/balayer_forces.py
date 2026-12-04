"""Balaye les forces de la transformation et garde le meilleur jeux de parametres, juge sur la
distance de domaine REJOUee (echantillonnage de la LUT cuite, pas la transformation theorique).

Usage : python balayer_forces.py [corpus_source]
"""
import glob
import itertools
import os
import sys

import numpy as np
import cv2
from skimage.color import lab2rgb, rgb2lab

sys.path.insert(0, os.path.dirname(__file__))
import domaine
import ajuster_domaine as adj
import cuire_lut_materiau as cm
import controle_lut as cl

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
SOURCE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RACINE, 'resultats_opencode', 'domaine_source')
GRILLE = {
    'fh': [0.0, 0.35, 0.7],
    'fc': [0.65, 0.8, 0.95],
    'fab': [0.55, 0.7, 0.85],
    'fl': [0.7, 0.85, 1.0],
}


def charger_corpus():
    _, n_ref, f_ref = domaine.corpus(REF, limite=150, graine=1, hud=True)
    decs_ref, nuages_ref = [], []
    for f in f_ref[:80]:
        im = domaine.charger(f)
        if im is None or not domaine.est_valide(im):
            continue
        m = domaine.masque_hud(im)
        decs_ref.append(domaine.decrire(im, m))
        nuages_ref.append(domaine.pixels_lab(im, masque=m))
    imgs = []
    for f in sorted(glob.glob(os.path.join(SOURCE, '**', '*.png'), recursive=True)):
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            imgs.append((f, im, domaine.pixels_lab(im)))
    return n_ref, domaine.moyenne(decs_ref), nuages_ref, imgs


def rejouer(strip, imgs):
    """Applique la LUT cuite comme le ferait le HLSL, en relisant le PNG ecrit sur disque.

    On passe bien par le fichier (et par la meme convention de strip) pour que le test prouve
    la chaine complete, pas seulement le modele mathematique.
    """
    import tempfile
    n = strip.shape[0]
    tmp = os.path.join(tempfile.gettempdir(), 'lut_test_rejou.png')
    cv2.imwrite(tmp, cv2.cvtColor(strip, cv2.COLOR_RGB2BGR))
    table = cl.lire(tmp, n)
    apres = []
    nuages = []
    for _, im, _ in imgs:
        c = im.astype(np.float64) / 255.0
        out = np.clip(cl.echantillonner(c, table, entree_lineaire=False), 0, 1)
        o8 = (out * 255.0).astype(np.uint8)
        apres.append(domaine.decrire(o8))
        nuages.append(domaine.pixels_lab(o8))
    os.remove(tmp)
    return apres, np.vstack(nuages)


def main():
    n_ref, m_ref, nuages_ref, imgs = charger_corpus()
    print('%d captures source, %d frames de reference' % (len(imgs), len(nuages_ref)))
    d0 = domaine.wasserstein_tranche(np.vstack([x[2] for x in imgs]), n_ref)
    print('distance source : %.3f' % d0)

    courant = {k: v[0] for k, v in GRILLE.items()}
    memoire = {}

    def evaluer(regl):
        cle = tuple(sorted(regl.items()))
        if cle in memoire:
            return memoire[cle]
        tr = adj.Transfert(regl['fl'], regl['fab'], regl['fc'], adj.FORCE_TOE,
                           regl['fh']).ajuster_par_image(
            [x[2] for x in imgs], nuages_ref, m_ref, appariement_lumiere=False)
        rgb = cm.grille(cm.N).astype(np.float64)
        out = np.clip(lab2rgb(tr.appliquer_lab(rgb2lab(rgb))), 0, 1)
        strip = np.clip(cm.vers_strip(out) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        decs, nuage = rejouer(strip, imgs)
        d = domaine.wasserstein_tranche(nuage, n_ref)
        m = domaine.moyenne(decs)
        memoire[cle] = (d, m, tr)
        print('fh %.2f  fc %.2f  fab %.2f  fl %.2f  ->  distance %.3f  '
              'L* %.1f (%.1f)  C_p95 %.1f (%.1f)  sat %.2f (%.2f)  a* %.1f (%.1f)  b* %.1f (%.1f)'
              % (regl['fh'], regl['fc'], regl['fab'], regl['fl'], d,
                 m['L_moy'], m_ref['L_moy'], m['C_p95'], m_ref['C_p95'],
                 m['satHSV_moy'], m_ref['satHSV_moy'], m['a_moy'], m_ref['a_moy'],
                 m['b_moy'], m_ref['b_moy']), flush=True)
        return memoire[cle]

    # descente de coordonnees : 4 parametres x 3 valeurs, au plus 12 evaluations
    for nom, valeurs in GRILLE.items():
        meilleur = evaluer(courant)
        for v in valeurs[1:]:
            essai = dict(courant)
            essai[nom] = v
            r = evaluer(essai)
            if r and meilleur and r[0] < meilleur[0]:
                courant, meilleur = essai, r
    d, m, tr = evaluer(courant)
    print('\nmeilleur jeu :', {k: round(v, 2) for k, v in courant.items()})
    print('  distance %.3f (source %.3f, soit %+.0f %%). ecarts restants :'
          % (d, d0, 100 * (d0 - d) / d0))
    for c in ('L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'C_moy', 'C_p95', 'satHSV_moy',
              'a_moy', 'b_moy'):
        print('   %-11s %7.2f  cible %7.2f  ecart %+6.2f' % (c, m[c], m_ref[c], m[c] - m_ref[c]))
    json_path = os.path.join(RACINE, 'resultats_opencode', 'domaine_meilleures_forces.json')
    import json
    json.dump({'forces': courant, 'distance': d, 'distance_source': d0,
               'moyennes': {k: m[k] for k in domaine.CLES_SCALAIRES},
               'reference': {k: m_ref[k] for k in domaine.CLES_SCALAIRES},
               'toutes': [{'forces': dict(k), 'distance': v[0]} for k, v in memoire.items()]},
              open(json_path, 'w', encoding='utf8'), indent=1, ensure_ascii=False, default=float)
    print('  ', json_path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
