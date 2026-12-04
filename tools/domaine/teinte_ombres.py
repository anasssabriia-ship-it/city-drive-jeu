"""Teinte des ombres et des hautes lumieres : ou se situe notre virage de couleur, par bande.

Pourquoi cet outil : les marginales globales (a* moyen, b* moyen) melangent ombres, tons moyens
et hautes lumieres. Un rendu peut tomber juste en moyenne tout en ayant des ombres violettes et
des hautes lumieres jaunes — les deux erreurs s'annulent. Les hautes lumieres sont ce que l'oeil
repere en premier sur une scene de rue (facades blanches, ciel, capots), il faut donc les mesurer
separement.

Deux pieges de methode evites ici :
  * la reference est moyennee IMAGE PAR IMAGE, pas sur le nuage groupe : sur les ombres, le
    nuage groupe donne a* +2,4 / b* -0,5 alors que la moyenne par image donne a* +3,1 / b* -2,5 ;
  * le HUD des frames de reference est masque (mini-plan verte, compteur), sinon il tire la
    teinte des basses lumieres.

Aucune hypothese de contenu : on ne compare que la chromaticite moyenne (a*, b*) des pixels
d'une meme bande de luminance, dans l'espace Lab (D65).

Usage : python teinte_ombres.py [--json] [corpus_nous ...]
"""
import json
import os
import sys

import numpy as np
from skimage.color import rgb2lab

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
SORTIE_JSON = os.path.join(RACINE, 'resultats_opencode', 'teinte_bandes.json')
BANDES = [(2, 18), (18, 35), (35, 55), (55, 75), (75, 99)]
NOMS = ['ombres', 'bas', 'moyens', 'hauts', 'tres hauts']


def images(dossier):
    out = []
    for rac, _, fs in os.walk(dossier):
        for f in sorted(fs):
            if not f.endswith(('.png', '.jpg', '.jpeg')):
                continue
            im = domaine.charger(os.path.join(rac, f))
            if im is not None and domaine.est_valide(im):
                out.append(im)
    return out


def bandes(lab):
    """(a*, b*, part des pixels) par bande, pour UNE image (ou un nuage de pixels)."""
    out = []
    for lo, hi in BANDES:
        m = (lab[..., 0] >= lo) & (lab[..., 0] < hi)
        out.append((float(lab[..., 1][m].mean()), float(lab[..., 2][m].mean()),
                    float(m.mean())) if m.sum() > 500 else None)
    return out


def moyenne_par_image(frames, masque_hud=False):
    """Moyenne des bandes sur le corpus, chaque image pesant pareil."""
    acc = [[] for _ in BANDES]
    parts = [0.0] * len(BANDES)
    n = 0
    for im in frames:
        lab = domaine.lab(im)
        if masque_hud:
            m = domaine.masque_hud(im)
            lab = lab[m]
        else:
            lab = lab.reshape(-1, 3)
        b = bandes(lab)
        for i, v in enumerate(b):
            if v is not None:
                acc[i].append((v[0], v[1]))
                parts[i] += v[2]
        n += 1
    res = []
    for i in range(len(BANDES)):
        res.append({'a': float(np.mean([x[0] for x in acc[i]])) if acc[i] else None,
                    'b': float(np.mean([x[1] for x in acc[i]])) if acc[i] else None,
                    'part': parts[i] / max(1, n)})
    return res, n


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    corpus = args or [os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut')]
    _, _, fichiers = domaine.corpus(REF, limite=170, graine=1, hud=True)
    refs = []
    for f in fichiers:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            refs.append(im)
    b_ref, n_ref = moyenne_par_image(refs, masque_hud=True)

    donnees = {'reference': {'images': n_ref, 'bandes': b_ref}, 'corpus': {}}
    print('reference : %d images' % n_ref)
    print('%-12s %-18s %s' % ('bande L*', 'reference a*/b*', 'nous a*/b* (ecart)'))
    for dossier in corpus:
        frames = images(dossier)
        b, n = moyenne_par_image(frames)
        nom = os.path.basename(dossier)
        donnees['corpus'][nom] = {'images': n, 'bandes': b}
        print('-- %s (%d images)' % (nom, n))
        for i, (lo, hi) in enumerate(BANDES):
            if b[i]['a'] is None or b_ref[i]['a'] is None:
                print('%-12s (bande vide)' % ('%d-%d' % (lo, hi)))
                continue
            print('%-12s %+5.1f / %+5.1f    %+5.1f / %+5.1f (%+5.1f / %+5.1f)  %2.0f%% des px'
                  % ('%s %d-%d' % (NOMS[i], lo, hi), b_ref[i]['a'], b_ref[i]['b'],
                     b[i]['a'], b[i]['b'], b[i]['a'] - b_ref[i]['a'], b[i]['b'] - b_ref[i]['b'],
                     100 * b[i]['part']))

    if '--json' in sys.argv:
        with open(SORTIE_JSON, 'w', encoding='utf8') as f:
            json.dump(donnees, f, indent=1, ensure_ascii=False)
        print('JSON :', SORTIE_JSON)
    print()
    print('Lecture : un ecart a* > +2 signifie des rouges/violets en trop dans la bande ; '
          'un b* < -2 des bleus en trop. Les bandes se compensent souvent en moyenne globale, '
          'ce qui rend l\'erreur invisible sur un simple a* moyen.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
