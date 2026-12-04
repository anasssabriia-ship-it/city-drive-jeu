"""Corrige la LUT cuite SANS refaire la chaine : luminance, chroma et derive par bande.

Pourquoi : la cuisson ajuste un transfert par cellules (teinte x luminance), mais son effet
realise ne tombe pas sur ses propres cibles. Mesure sur le corpus de captures : la LUT sortait
L* 48,4 pour une cible de 42,6, saturation 0,19 pour 0,27, et — mesure plus fine — des hautes
lumieres nettement trop jaunes (b* +9,6 pour +3,9 en reference) alors que les ombres, elles,
etaient bonnes. Un simple a* ou b* moyen ne voit pas cette erreur : les bandes se compensent.

Ce que fait ce script, sur la table elle-meme (espace display) :
    L*'       = clip(L* + decalage, 0, 100)
    (a*, b*)' = gain * (a*, b*) + (ca(L*), cb(L*))
ou ca/cb sont donnees aux centres de bande de luminance et interpolees lineairement. C'est ce
qui permet, par exemple, de monter le b* de +4 dans les tons moyens sans toucher aux tres
hautes lumieres — chose qu'aucun reglage global ne peut faire.

Vitesse : le balayage ne rejoue PAS le shader sur des images entieres. Il echantillonne une
fois chaque capture en un nuage de ~34 000 pixels, puis applique la table a ces nuages (~1 s
par essai). Chaque nuage reste PAR IMAGE : un percentile calcule sur le nuage groupe de toutes
les images n'est pas la moyenne des percentiles par image (le nuage groupe est plus large), et
confondre les deux a deja fait annoncer un C_p95 de 44,5 la ou le rendu donnait 25,6.

Les parametres sont resolus par POINT FIXE (mesurer l'erreur par bande -> la reporter dans la
correction -> recommencer) et non par balayage : la correction necessaire n'est pas monotone en
luminance, une grille assez fine pour l'exprimer couterait des milliers d'essais. La solution
retenue est revalidee par le rejeu fidele sur les images completes, et l'ecart entre les deux
mesures est affiche.

Usage : python corriger_lut.py [--essai] [entree.png] [sortie.png]
"""
import os
import sys

import cv2
import numpy as np
from skimage.color import lab2rgb, rgb2lab

sys.path.insert(0, os.path.dirname(__file__))
import controle_lut as cl
import domaine

RACINE = r'C:\dev\game'
# Les options (--essai) ne doivent pas etre prises pour des chemins : c'est ainsi qu'OpenCV a
# recu '--essai' comme nom de fichier au premier essai.
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
LUT = ARGS[0] if len(ARGS) > 0 else os.path.join(
    RACINE, 'assets', 'lumiere', 'T_Casa_Lut_ajustee.png')
SORTIE = ARGS[1] if len(ARGS) > 1 else os.path.join(
    RACINE, 'assets', 'lumiere', 'T_Casa_Lut_corrigee.png')
NU = os.environ.get('DOMAINE_NU', os.path.join(RACINE, 'resultats_opencode', 'domaine_nu'))
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]

BANDES = [(2, 18), (18, 35), (35, 55), (55, 75), (75, 99)]
# Centres des bandes : abscisses ou les derivees ca/cb sont donnees (interpolation lineaire).
KNOTS = [10.0, 26.5, 45.0, 65.0, 87.0]

M_REF = {'L_moy': 42.55, 'L_blanc': 89.10, 'L_noir': 4.72, 'C_moy': 11.03,
         'C_p95': 24.07, 'satHSV_moy': 0.27, 'a_moy': 3.00, 'b_moy': 1.11}
# Pivot de la courbe de chroma (chroma Lab ou la courbe ne change rien) et exposants testes.
CHROMA_PIVOT = 20.0
CPS = [0.60, 0.70, 0.80, 0.90, 1.00]
VERBEUX = False


def charger_strip(chemin):
    strip = cv2.imread(chemin, cv2.IMREAD_COLOR)
    if strip is None:
        raise SystemExit('LUT illisible : ' + chemin)
    return cv2.cvtColor(strip, cv2.COLOR_BGR2RGB).astype(np.float64) / 255.0


def appliquer(strip, p):
    """Correction de la table : luminance, courbe de chroma, derive par bande, plancher.

    p = {'decalage', 'plancher', 'c0', 'cp', 'ca': [5], 'cb': [5], 'cn': (lo, hi) ou None}.

    La chroma n'est pas multipliee par un gain mais passee par une COURBE C' = c0*(C/c0)^cp.
    Un gain lineaire ne peut pas satisfaire a la fois la saturation moyenne et le C_p95 : il
    gonfle les couleurs deja vives (rouges des maillots, voitures) pour relever les gris.
    Avec cp < 1, les chromas faibles remontent et les fortes se tassent — ce que montre la
    reference (saturation moyenne 0,27 pour un C_p95 de 24 seulement).

    cn protege les neutres : le decalage a*/b* par bande n'est applique qu'aux cellules qui ont
    deja une chroma, avec une rampe entre cn[0] et cn[1]. Sans cette protection, un beton gris
    parfaitement neutre recoit +2,9 de a* et -1,8 de b* : sa teinte devient violette, et comme
    le decalage ne depend que de la luminance, TOUTES les ombres prennent la meme direction.
    Mesure sur le corpus nu : 48 % des pixels d'ombre basculaient dans le violet contre 24 %
    dans la reference. La moyenne etait juste, le voile ne l'etait pas.
    """
    lab = rgb2lab(strip)
    L = np.clip(lab[..., 0] + p['decalage'], 0, 100)
    lab[..., 0] = L
    a, b = lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    if p['cp'] != 1.0:
        C2 = p['c0'] * np.power(np.maximum(C, 1e-6) / p['c0'], p['cp'])
        k = np.where(C > 1e-6, C2 / np.maximum(C, 1e-6), 0.0)
        a, b = a * k, b * k
    poids = 1.0
    if p.get('cn'):
        c_lo, c_hi = p['cn']
        # Rampe sur la chroma D'ENTREE : un gris reste gris, une couleur recoit tout le decalage.
        poids = np.clip((C - c_lo) / max(1e-6, c_hi - c_lo), 0.0, 1.0)
    lab[..., 1] = a + np.interp(L, KNOTS, p['ca']) * poids
    lab[..., 2] = b + np.interp(L, KNOTS, p['cb']) * poids
    rgb = np.clip(lab2rgb(lab), 0, 1)
    if p['plancher'] > 0:
        # Lumiere residuelle ajoutee a l'image finale (noir filmique), pas une courbe.
        rgb = p['plancher'] + (1.0 - p['plancher']) * rgb
    return rgb


def table_depuis_strip(strip, n=33):
    """Meme disposition que la texture lue par le shader (voir controle_lut.lire), sans
    passer par un aller-retour disque PNG."""
    g = np.zeros((n, n, n, 3), dtype=np.float64)
    for k in range(n):
        g[:, :, k] = np.transpose(strip[:, k * n:(k + 1) * n, :], (1, 0, 2))
    return g


def ecrire(rgb, chemin):
    cv2.imwrite(chemin, cv2.cvtColor((rgb * 255.0 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))


def images_nu():
    images = []
    for rac, _, fs in os.walk(NU):
        for f in sorted(fs):
            if not f.endswith('.png'):
                continue
            im = domaine.charger(os.path.join(rac, f))
            if im is not None and domaine.est_valide(im):
                images.append(im)
    return images


def nuages(images, par_image=34000):
    """Un nuage RGB (0-1) par image."""
    rng = np.random.default_rng(7)
    out = []
    for im in images:
        p = im.reshape(-1, 3).astype(np.float64) / 255.0
        idx = rng.choice(len(p), size=min(par_image, len(p)), replace=False)
        out.append(p[idx])
    return out


def decrire_nuage(rgb):
    """Statistiques comparables a domaine.decrire, sur une image reduite a ses pixels (le
    gradient et le vignettage, spatiaux, ne servent pas dans le cout)."""
    lab = rgb2lab(rgb)
    l, a, b = lab[:, 0], lab[:, 1], lab[:, 2]
    C = np.hypot(a, b)
    im8 = np.clip(rgb * 255.0, 0, 255).astype(np.uint8).reshape(-1, 1, 3)
    sat = cv2.cvtColor(im8, cv2.COLOR_RGB2HSV_FULL)[:, 0, 1].astype(np.float32) / 255.0
    h = (np.degrees(np.arctan2(b, a)) + 360.0) % 360.0
    return {
        'L_moy': float(l.mean()), 'L_noir': float(np.percentile(l, 1)),
        'L_blanc': float(np.percentile(l, 99.5)), 'a_moy': float(a.mean()),
        'b_moy': float(b.mean()), 'C_moy': float(C.mean()),
        'C_p95': float(np.percentile(C, 95)), 'satHSV_moy': float(sat.mean()),
        # Part des pixels violets (teinte Lab 285-340, chroma > 3). C'est le « voile mauve » :
        # une moyenne a*/b* juste peut le cacher completement (les bandes se compensent).
        'violet_pct': float(100.0 * (((h >= 285) & (h <= 340)) & (C > 3)).mean()),
    }, lab


def bandes(lab):
    out = []
    for lo, hi in BANDES:
        m = (lab[:, 0] >= lo) & (lab[:, 0] < hi)
        out.append((float(lab[m, 1].mean()), float(lab[m, 2].mean())) if m.sum() > 200
                   else (float('nan'), float('nan')))
    return out


def evaluer(liste_pix, table):
    """Applique la table aux nuages -> (marginales moyennes, nuage Lab total, bandes)."""
    decs, labs, bands = [], [], []
    for pix in liste_pix:
        sortie = cl.echantillonner(pix, table, entree_lineaire=False)
        d, lab = decrire_nuage(sortie)
        decs.append(d)
        labs.append(lab)
        bands.append(bandes(lab))
    m = domaine.moyenne(decs)
    b = []
    for i in range(len(BANDES)):
        vals = [x[i] for x in bands if not np.isnan(x[i][0])]
        b.append(tuple(np.mean(vals, axis=0)) if vals else (float('nan'), float('nan')))
    return m, np.vstack(labs), b


def mesurer(images, table):
    """Rejeu fidele du shader sur les images completes (validation, lente)."""
    decs, nuages_lab = [], []
    for im in images:
        s = (cl.echantillonner(im.astype(np.float64) / 255.0, table, entree_lineaire=False)
             * 255.0).clip(0, 255).astype(np.uint8)
        decs.append(domaine.decrire(s))
        nuages_lab.append(domaine.pixels_lab(s))
    return domaine.moyenne(decs), np.vstack(nuages_lab)


def bandes_reference(limite=170):
    """Bandes de la reference, moyennees IMAGE PAR IMAGE (et non sur le nuage groupe).

    L'ecart n'est pas cosmetique : sur les ombres, le nuage groupe donne a* +2,4 / b* -0,5
    alors que la moyenne par image donne a* +3,1 / b* -2,5. Corriger sur la mauvaise cible
    deplacerait les ombres de pres de deux unites dans le mauvais sens.
    """
    _, _, fichiers = domaine.corpus(REF, limite=limite, graine=1, hud=True)
    acc = []
    for f in fichiers:
        im = domaine.charger(f)
        if im is None or not domaine.est_valide(im):
            continue
        acc.append(bandes(domaine.lab(im)[domaine.masque_hud(im)]))
    out = []
    for i in range(len(BANDES)):
        vals = [x[i] for x in acc if not np.isnan(x[i][0])]
        out.append(tuple(np.mean(vals, axis=0)) if vals else (float('nan'), float('nan')))
    return out


def reference_violet(limite=170):
    """Part des pixels violets dans la reference, moyennee IMAGE PAR IMAGE (meme regle que les
    bandes : le nuage groupe elargit les percentiles et les parts)."""
    _, _, fichiers = domaine.corpus(REF, limite=limite, graine=1, hud=True)
    vals = []
    for f in fichiers:
        im = domaine.charger(f)
        if im is None or not domaine.est_valide(im):
            continue
        lab = domaine.lab(im)[domaine.masque_hud(im)]
        a, b = lab[:, 1], lab[:, 2]
        C = np.hypot(a, b)
        h = (np.degrees(np.arctan2(b, a)) + 360.0) % 360.0
        vals.append(100.0 * (((h >= 285) & (h <= 340)) & (C > 3)).mean())
    return float(np.mean(vals))


def cout(m, b, d, n_ref_bandes, ref_violet=None):
    """Distance de forme + ecart aux marginales + ecart par bande.

    Les bandes pesent volontairement : deux erreurs de signe oppose (ombres trop bleues,
    hautes lumieres trop jaunes) s'annulent sur un a*/b* moyen et passeraient inapercues.
    Le terme de violet pese aussi : c'est le defaut que l'oeil repere en premier (un voile
    mauve sur le beton) et qu'aucune moyenne ne montre.
    """
    c = (d
         + abs(m['L_moy'] - M_REF['L_moy']) * 0.06
         + abs(m['L_blanc'] - M_REF['L_blanc']) * 0.02
         + abs(m['C_moy'] - M_REF['C_moy']) * 0.05
         + abs(m['C_p95'] - M_REF['C_p95']) * 0.05
         + abs(m['satHSV_moy'] - M_REF['satHSV_moy']) * 4.0
         + abs(m['L_noir'] - M_REF['L_noir']) * 0.10
         + abs(m['a_moy'] - M_REF['a_moy']) * 0.08
         + abs(m['b_moy'] - M_REF['b_moy']) * 0.08)
    for (a, bb), (ra, rb) in zip(b, n_ref_bandes):
        if np.isnan(a) or np.isnan(ra):
            continue
        c += (abs(a - ra) + abs(bb - rb)) * 0.12
    if ref_violet is not None:
        c += abs(m['violet_pct'] - ref_violet) * 0.06
    return c


def resoudre(strip, liste_pix, n_ref, n_ref_bandes, cp=1.0, cn=None, ref_violet=None,
             iterations=12):
    """Resout les parametres par point fixe, sans balayage.

    Pourquoi pas une grille : la correction necessaire n'est pas monotone en luminance (sur la
    cuisson du 18/11 il fallait +4 de b* dans les tons moyens et +0,2 seulement dans les tres
    hauts, avec un a* a monter dans les ombres et a baisser au milieu). Un jeu de parametres
    globaux + rampe monotone ne peut pas l'exprimer, et une grille assez fine couterait des
    milliers d'essais.

    Le systeme est contractant en pratique : chaque iteration reduit l'erreur de ~60 % (la
    correction est amortie pour eviter les oscillations), et chaque etape est affichee.
    """
    p = {'decalage': 0.0, 'plancher': 0.0, 'c0': CHROMA_PIVOT, 'cp': cp, 'cn': cn,
         'ca': [0.0] * len(BANDES), 'cb': [0.0] * len(BANDES)}
    meilleur = None
    for it in range(iterations):
        m, lab, b = evaluer(liste_pix, table_depuis_strip(appliquer(strip, p)))
        d = domaine.wasserstein_tranche(lab, n_ref)
        c = cout(m, b, d, n_ref_bandes, ref_violet)
        if meilleur is None or c < meilleur[0]:
            meilleur = (c, d, dict(p, ca=list(p['ca']), cb=list(p['cb'])), m, b)

        da = [ra - a for (a, _), (ra, _) in zip(b, n_ref_bandes)]
        db = [rb - bb for (_, bb), (_, rb) in zip(b, n_ref_bandes)]
        print('  it %2d  L* %5.1f  sat %4.2f  C_p95 %5.1f  a* %+4.1f  b* %+4.1f  '
              'violets %4.1f%%  | erreurs bandes a %s  b %s  | cout %.3f'
              % (it, m['L_moy'], m['satHSV_moy'], m['C_p95'], m['a_moy'], m['b_moy'],
                 m['violet_pct'], ' '.join('%+.1f' % v for v in da),
                 ' '.join('%+.1f' % v for v in db), c), flush=True)
        if max(abs(v) for v in da + db) < 0.25 and \
                abs(m['L_moy'] - M_REF['L_moy']) < 0.4:
            break

        p['decalage'] = float(np.clip(p['decalage'] + 0.8 * (M_REF['L_moy'] - m['L_moy']),
                                     -14, 6))
        p['plancher'] = float(np.clip(
            p['plancher'] + 0.6 * (M_REF['L_noir'] - m['L_noir']) / 100.0, 0.0, 0.09))
        p['ca'] = [float(np.clip(v + 0.6 * e, -6, 6)) for v, e in zip(p['ca'], da)]
        p['cb'] = [float(np.clip(v + 0.6 * e, -8, 8)) for v, e in zip(p['cb'], db)]
    return meilleur


def main():
    strip = charger_strip(LUT)
    images = images_nu()
    if not images:
        print('aucune capture dans', NU)
        return 1
    _, n_ref, _ = domaine.corpus(REF, limite=140, graine=1, hud=True)
    n_ref_bandes = bandes_reference()
    ref_violet = reference_violet()
    liste_pix = nuages(images)

    print('%d captures, %d echantillons, LUT %s' % (len(images),
                                                    sum(len(p) for p in liste_pix),
                                                    os.path.basename(LUT)))
    print('reference : %.1f %% de pixels violets (teinte 285-340, chroma > 3)' % ref_violet)
    print('reference par bande : ' + ' | '.join(
        'L%d-%d a%+.1f b%+.1f' % (lo, hi, a, b)
        for (lo, hi), (a, b) in zip(BANDES, n_ref_bandes)))

    # Etat de depart, mesure de deux facons : le nuage doit retrouver le rejeu fidele.
    table0 = cl.lire(LUT, 33)
    m0, lab0, b0 = evaluer(liste_pix, table0)
    d0 = domaine.wasserstein_tranche(lab0, n_ref)
    mf0, nf0 = mesurer(images, table0)
    df0 = domaine.wasserstein_tranche(nf0, n_ref)
    print('LUT cuite  nuage : L* %5.1f  C_p95 %4.1f  sat %4.2f  a* %+4.1f  b* %+4.1f  '
          'noir %4.1f  distance %5.3f' % (m0['L_moy'], m0['C_p95'], m0['satHSV_moy'],
                                          m0['a_moy'], m0['b_moy'], m0['L_noir'], d0))
    print('LUT cuite  reel  : L* %5.1f  C_p95 %4.1f  sat %4.2f  a* %+4.1f  b* %+4.1f  '
          'noir %4.1f  distance %5.3f' % (mf0['L_moy'], mf0['C_p95'], mf0['satHSV_moy'],
                                          mf0['a_moy'], mf0['b_moy'], mf0['L_noir'], df0))
    print('bandes cuites : ' + ' | '.join('L%d-%d a%+.1f b%+.1f' % (lo, hi, a, b)
                                          for (lo, hi), (a, b) in zip(BANDES, b0)))
    if '--essai' in sys.argv:
        return 0

    print('resolution par point fixe (bandes : 2-18, 18-35, 35-55, 55-75, 75-99)')
    # --neutres : le decalage a*/b* par bande ne s'applique qu'aux cellules deja colorees.
    # C'est la reponse au « trop violet » : a moyenne egale, un gris qui recoit +2,9 de a* et
    # -1,8 de b* devient mauve, et comme le decalage ne depend que de la luminance, toutes les
    # ombres prennent la meme teinte. On laisse les gris tranquilles.
    cn = (1.5, 8.0) if '--neutres' in sys.argv else None
    if cn:
        print('  protection des neutres : rampe de chroma %.1f -> %.1f' % cn)
    essais = []
    for cp in CPS:
        global VERBEUX
        VERBEUX = False
        c, d, p, m, b = resoudre(strip, liste_pix, n_ref, n_ref_bandes, cp=cp, cn=cn,
                                 ref_violet=ref_violet)
        essais.append((c, d, p, m, b))
        print('  cp %.2f -> L* %5.1f | C_p95 %5.1f (24.1) | sat %.2f (0.27) | a* %+4.1f | '
              'b* %+4.1f | distance %.3f | cout %.3f'
              % (cp, m['L_moy'], m['C_p95'], m['satHSV_moy'], m['a_moy'], m['b_moy'], d, c),
              flush=True)
    essais.sort(key=lambda r: r[0])
    c, d, p, m, b = essais[0]
    ecrire(appliquer(strip, p), SORTIE)
    print('\nretenu : L* %+.1f | courbe de chroma exposant %.2f (pivot %.0f) | plancher %.3f'
          % (p['decalage'], p['cp'], p['c0'], p['plancher']))
    print('  derive a* par bande : ' + ' '.join('%+.1f' % v for v in p['ca']))
    print('  derive b* par bande : ' + ' '.join('%+.1f' % v for v in p['cb']))
    print('  nuage -> L* %.1f (42.6) | C_p95 %.1f (24.1) | sat %.2f (0.27) | a* %.1f (3.0) '
          '| b* %.1f (1.1) | noir %.1f (4.7) | blanc %.1f (89.1) | distance %.3f | cout %.3f'
          % (m['L_moy'], m['C_p95'], m['satHSV_moy'], m['a_moy'], m['b_moy'], m['L_noir'],
             m['L_blanc'], d, c))
    print('  bandes : ' + ' | '.join('L%d-%d a%+.1f b%+.1f (ref a%+.1f b%+.1f)'
                                     % (lo, hi, a, bb, ra, rb)
                                     for (lo, hi), (a, bb), (ra, rb)
                                     in zip(BANDES, b, n_ref_bandes)))

    # Validation par rejeu fidele : si le nuage trompait, l'ecart se verrait ici.
    mf, nf = mesurer(images, cl.lire(SORTIE, 33))
    df = domaine.wasserstein_tranche(nf, n_ref)
    print('  reel  -> L* %.1f | C_p95 %.1f | sat %.2f | a* %.1f | b* %.1f | noir %.1f | '
          'distance %.3f' % (mf['L_moy'], mf['C_p95'], mf['satHSV_moy'], mf['a_moy'],
                             mf['b_moy'], mf['L_noir'], df))
    print('LUT corrigee :', SORTIE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
