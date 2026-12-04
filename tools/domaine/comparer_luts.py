"""Compare plusieurs LUT sur les MEMES captures, plus les references : l'ancienne (avant
correction par bande), l'actuelle et une variante. Sert a repondre a « les couleurs sont trop
violettes, c'etait mieux avant » par une mesure, pas par une impression.

Trois mesures :
  * part des pixels violets : teinte Lab (atan2(b*, a*)) entre 285 et 340 degres, chroma > 3.
    Cette plage est celle du violet/magenta (a* > 0, b* < 0), pas du bleu (270-285) ;
  * chroma des ombres : une courbe de chroma qui remonte les gris rend visible une derive
    qui restait invisible ;
  * marginales habituelles, pour ne pas gagner sur la teinte en perdant sur le reste.

Usage : python comparer_luts.py [dossier_captures_nues]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import controle_lut as cl
import domaine

RACINE = r'C:\dev\game'
NU = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    RACINE, 'resultats_opencode', 'domaine_nu')
LUTS = [
    ('ancienne LUT', os.path.join(RACINE, 'assets', 'lumiere',
                                  'T_Casa_Lut_ajustee_avant_correction.png')),
    ('actuelle', os.path.join(RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')),
    ('neutres proteges', os.path.join(RACINE, 'assets', 'lumiere',
                                      'T_Casa_Lut_variante_neutres.png')),
]
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
SORTIE = os.path.join(RACINE, 'resultats_opencode', 'comparaison_luts')
BANDES = [(2, 18), (18, 35), (35, 55), (55, 75), (75, 99)]


def charger_images(dossier):
    out = []
    for rac, _, fs in os.walk(dossier):
        for f in sorted(fs):
            if not f.endswith(('.png', '.jpg')):
                continue
            im = domaine.charger(os.path.join(rac, f))
            if im is not None and domaine.est_valide(im):
                out.append(im)
    return out


def teinte_lab(lab):
    return (np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) + 360.0) % 360.0


def decrire_teinte(lab):
    a, b = lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    h = teinte_lab(lab)
    L = lab[..., 0]
    violet = (h >= 285) & (h <= 340) & (C > 3)
    ombres = L < 25
    return {
        'violet_pct': 100.0 * violet.mean(),
        'chroma_ombres': float(C[ombres].mean()) if ombres.sum() > 500 else float('nan'),
        'a_ombres': float(a[ombres].mean()) if ombres.sum() > 500 else float('nan'),
        'b_ombres': float(b[ombres].mean()) if ombres.sum() > 500 else float('nan'),
    }


def resumer(frames):
    stats, bandes, teintes = [], [[] for _ in BANDES], []
    for im in frames:
        lab = domaine.lab(im)
        stats.append(decrire_teinte(lab))
        teintes.append(domaine.decrire(im))
        for i, (lo, hi) in enumerate(BANDES):
            m = (lab[..., 0] >= lo) & (lab[..., 0] < hi)
            if m.sum() > 500:
                bandes[i].append((lab[..., 1][m].mean(), lab[..., 2][m].mean()))
    moy = domaine.moyenne(teintes)
    res = {k: float(np.mean([s[k] for s in stats if not np.isnan(s[k])])) for k in stats[0]}
    res.update({k: moy[k] for k in ('L_moy', 'L_noir', 'C_p95', 'satHSV_moy')})
    res['bandes'] = [tuple(np.mean(b, axis=0)) if b else (float('nan'), float('nan'))
                     for b in bandes]
    return res


def main():
    os.makedirs(SORTIE, exist_ok=True)
    images = charger_images(NU)
    if not images:
        print('aucune capture dans', NU)
        return 1
    _, _, f_ref = domaine.corpus(REF, limite=170, graine=1, hud=True)
    refs = []
    for f in f_ref:
        im = domaine.charger(f)
        if im is not None and domaine.est_valide(im):
            refs.append(im)

    table = {'reference': resumer(refs)}
    rendus = {}
    for nom, chemin in LUTS:
        if not os.path.exists(chemin):
            print('absente :', chemin)
            continue
        table_lut = cl.lire(chemin, 33)
        ims = [(cl.echantillonner(im.astype(np.float64) / 255.0, table_lut,
                                  entree_lineaire=False) * 255.0).clip(0, 255).astype(np.uint8)
               for im in images]
        rendus[nom] = ims
        table[nom] = resumer(ims)

    ordre = ['reference'] + [n for n, _ in LUTS if n in table]
    largeur = max(12, *(len(n) for n in ordre)) + 9
    cles = [('violet_pct', 'pixels violets (%)'), ('chroma_ombres', 'chroma des ombres'),
            ('a_ombres', 'a* des ombres'), ('b_ombres', 'b* des ombres'),
            ('L_moy', 'luminance L*'), ('C_p95', 'chroma 95e pct'),
            ('satHSV_moy', 'saturation HSV')]
    print('%-20s' % 'mesure' + ''.join('%*s' % (largeur, n) for n in ordre))
    for cle, nom in cles:
        print('%-20s' % nom + ''.join('%*s' % (largeur, '%.2f' % table[n][cle])
                                      for n in ordre))

    print('\nbandes a*/b*')
    for i, (lo, hi) in enumerate(BANDES):
        print('  L* %2d-%2d  ' % (lo, hi) + '  '.join(
            '%+5.1f/%+5.1f' % table[n]['bandes'][i] for n in ordre))

    from PIL import Image, ImageDraw
    for k in range(min(2, len(images))):
        tuiles = [(nom, rendus[nom][k]) for nom in rendus]
        largeurs = 520
        hauteur = max(int(largeurs * t.shape[0] / t.shape[1]) for _, t in tuiles)
        total = Image.new('RGB', (largeurs * len(tuiles) + 10 * (len(tuiles) - 1),
                                  hauteur + 30), (14, 22, 34))
        d = ImageDraw.Draw(total)
        for i, (nom, im) in enumerate(tuiles):
            tu = Image.fromarray(im).resize((largeurs, hauteur))
            total.paste(tu, (i * (largeurs + 10), 30))
            d.text((i * (largeurs + 10) + 6, 8), nom, fill=(238, 244, 251))
        p = os.path.join(SORTIE, 'prise_%02d.png' % k)
        total.save(p)
        print('planche :', p)
    print('\nLecture : « pixels violets » = teinte Lab 285-340 degres avec chroma > 3.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
