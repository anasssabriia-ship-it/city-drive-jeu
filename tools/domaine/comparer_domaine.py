"""Mesure l'ecart de « domaine » entre nos rendus et les images de reference, ajuste une
transformation qui le reduit, et le verifie sur des images tenues en reserve.

Usage :
  python comparer_domaine.py                 # mesure seulement
  python comparer_domaine.py --lut           # mesure, ajuste, cuit la LUT Unreal
  python comparer_domaine.py --lut --force 0.75 0.70 0.80
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine
import ajuster_domaine as adj

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
ACTUEL = [os.environ.get('DOMAINE_NOTRE',
                         os.path.join(RACINE, 'resultats_opencode', 'domaine_actuel'))]


def corpus_journal():
    """Tous les dossiers d'heures captures (le tri est_valide ecarte deja les vues trop noires
    ou unies, donc la nuit n'est pas exclue a priori : les references en contiennent aussi)."""
    base = ACTUEL[0]
    if not os.path.isdir(base):
        return [base]
    sous = [os.path.join(base, d) for d in sorted(os.listdir(base))
            if os.path.isdir(os.path.join(base, d))]
    return sous if sous else [base]
HISTORIQUE = [os.path.join(RACINE, 'comparaisons', d) for d in (
    'unreal_tour_20261112', 'unreal_boulevards_20261112', 'unreal_conduite_20261112',
    'unreal_controle_20261112', 'unreal_couleurs_20261113', 'unreal_lumiere_20261112',
    'city_sample_20261113', 'routes_20261116', 'val_anfa_mall_20261113')]
ETAT = os.path.join(RACINE, 'resultats_opencode', 'domaine_ajustement.json')
LUT = os.path.join(RACINE, 'assets', 'postprocess', 'T_LUT_GTA6.png')


def nuage_par_image(fichiers, tr=None, nb=20000, limite=80):
    """Nuage Lab agrege du corpus, en appliquant eventuellement la transformation."""
    blocs = []
    for f in fichiers[:limite]:
        im = domaine.charger(f)
        if im is None:
            continue
        v = im.astype(np.float32) / 255.0
        if tr is not None:
            v = tr.appliquer_srgb(v)
        L = domaine.lab(np.clip(v * 255.0, 0, 255)).reshape(-1, 3)
        idx = np.random.default_rng(abs(hash(f)) % 9973).integers(0, len(L), nb)
        blocs.append(L[idx])
    return np.vstack(blocs) if blocs else np.zeros((0, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lut', action='store_true', help='cuit la LUT dans assets/postprocess')
    ap.add_argument('--force', nargs=3, type=float,
                    default=[adj.FORCE_L, adj.FORCE_AB, adj.FORCE_CHROMA])
    ap.add_argument('--limite', type=int, default=150)
    a = ap.parse_args()

    d_ref, n_ref, f_ref = domaine.corpus(REF, limite=a.limite, graine=1, hud=True)
    d_act, n_act, f_act = domaine.corpus(corpus_journal(), limite=40, graine=2)
    d_hist, n_hist, f_hist = domaine.corpus(HISTORIQUE, limite=a.limite, graine=3)
    print('corpus : %d references GTA 6, %d captures actuelles du jeu, %d rendus anterieurs'
          % (len(f_ref), len(f_act), len(f_hist)))
    if len(f_ref) < 5 or len(f_act) < 5:
        print('corpus trop petit — lancer extraire_references.py et capture_serie.ps1')
        return 1

    print('\n=== distance de domaine (Wasserstein tranche dans Lab, 0 = confondus) ===')
    print('  captures actuelles vs reference : %.3f' % domaine.wasserstein_tranche(n_act, n_ref))
    print('  rendus anterieurs  vs reference : %.3f' % domaine.wasserstein_tranche(n_hist, n_ref))

    print('\n=== marginales (moyenne du corpus) ===')
    m_ref, m_act, m_hist = domaine.moyenne(d_ref), domaine.moyenne(d_act), domaine.moyenne(d_hist)
    print('%-14s %10s %10s %10s %10s' % ('mesure', 'reference', 'actuel', 'ecart', 'historique'))
    for c in domaine.CLES_SCALAIRES:
        print('%-14s %10.2f %10.2f %+10.2f %10.2f'
              % (c, m_ref[c], m_act[c], m_act[c] - m_ref[c], m_hist[c]))

    # apprentissage sur une moitie des captures actuelles, test sur l'autre
    rng = np.random.default_rng(0)
    perm = rng.permutation(len(f_act))
    fit = [f_act[i] for i in perm[::2]]
    test = [f_act[i] for i in perm[1::2]]
    tr = adj.Transfert(*a.force).ajuster(nuage_par_image(fit), n_ref)

    avant, apres = nuage_par_image(test), nuage_par_image(test, tr)
    d_avant = domaine.wasserstein_tranche(avant, n_ref)
    d_apres = domaine.wasserstein_tranche(apres, n_ref)
    print('\n=== transfert ajuste (force L %.2f / ab %.2f / chroma %.2f) ===' % tuple(a.force))
    print('  reserve : %.3f -> %.3f (%+.0f %%)'
          % (d_avant, d_apres, 100 * (d_avant - d_apres) / d_avant))

    print('\n=== ce que ca change sur les marginaux (images de test) ===')
    print('%-14s %10s %10s %10s' % ('mesure', 'reference', 'avant', 'apres'))
    for c in ('L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'C_moy', 'C_p95', 'satHSV_moy',
              'a_moy', 'b_moy', 'a_ecart', 'b_ecart'):
        av, ap_ = [], []
        for f in test[:12]:
            im = domaine.charger(f)
            av.append(domaine.decrire(im)[c])
            ap_.append(domaine.decrire(np.clip(tr.appliquer_srgb(
                im.astype(np.float32) / 255.0) * 255.0))[c])
        print('%-14s %10.2f %10.2f %10.2f' % (c, m_ref[c], np.mean(av), np.mean(ap_)))

    if a.lut:
        adj.cuire_lut(tr, LUT)
        print('\n  LUT cuite : %s | erreur d’orientation (0 attendu) : %.4f'
              % (LUT, adj.test_orientation()))
        print('  (pour le jeu, utiliser cuire_lut_materiau.py : le materiau lit T_Casa_Lut, '
              'pas cette LUT de volume)')
    json.dump({'references': len(f_ref), 'captures': len(f_act),
               'distance_actuelle': domaine.wasserstein_tranche(n_act, n_ref),
               'distance_historique': domaine.wasserstein_tranche(n_hist, n_ref),
               'reserve_avant': d_avant, 'reserve_apres': d_apres,
               'reference': m_ref, 'actuel': m_act, 'historique': m_hist,
               'force': list(a.force),
               'transfert': tr.vers_json()},
              open(ETAT, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print('  etat :', ETAT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
