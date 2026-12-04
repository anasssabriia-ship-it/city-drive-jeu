"""Distance de domaine dans un espace latent d'apparence (ACP de descripteurs), en comparant
les DEUX corpus reels : LUT coupee (domaine_nu) contre LUT installee (domaine_nu_avec_lut).

Le 18/11, cette mesure appliquait une transformation SIMULEE par-dessus le rendu deja corrige,
et annoncait une « regression de 50 % » alors que le Wasserstein reel passait de 4,34 a 1,81.
Un transfert calibre sur le rendu nu n'a aucun sens applique a une image deja etalonnee.

Usage : python espace_domaine.py [--points 150]
  DOMAINE_NOTRE : corpus avec LUT (defaut domaine_nu_avec_lut)
  DOMAINE_AVANT : corpus sans LUT (defaut domaine_nu)
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import domaine
import espace

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
NOTRE = [os.environ.get('DOMAINE_NOTRE',
                        os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut'))]
AVANT = [os.environ.get('DOMAINE_AVANT',
                        os.path.join(RACINE, 'resultats_opencode', 'domaine_nu'))]
SORTIE_PNG = os.path.join(RACINE, 'resultats_opencode', 'preuves', 'espace_latent.png')
SORTIE_JSON = os.path.join(RACINE, 'resultats_opencode', 'espace_latent.json')


def vecteurs(fichiers, tr=None, hud=False):
    v = []
    for f in fichiers:
        im = domaine.charger(f, taille_max=480)
        if im is None:
            continue
        if hud:
            im = domaine.nettoyer_hud(im)
        if tr is not None:
            im = np.clip(tr.appliquer_srgb(im.astype(np.float32) / 255.0) * 255.0, 0, 255).astype(np.uint8)
        v.append(espace.vecteur(im))
    return np.array(v)


def nuage_png(pa, pb_avant, pb_apres, chemin):
    w, h, marg = 900, 560, 46
    img = Image.new('RGB', (w, h), (14, 22, 34))
    d = ImageDraw.Draw(img)
    pts = np.vstack([pa, pb_avant, pb_apres])
    x0, x1 = pts[:, 0].min(), pts[:, 0].max()
    y0, y1 = pts[:, 1].min(), pts[:, 1].max()

    def px(p):
        return (marg + (p[0] - x0) / (x1 - x0 + 1e-9) * (w - 2 * marg),
                h - marg - (p[1] - y0) / (y1 - y0 + 1e-9) * (h - 2 * marg))
    d.line([(marg, h - marg), (w - marg, h - marg), (w - marg, marg)], fill=(70, 92, 116))
    for nuage, couleur, nom in ((pa, (255, 190, 90), 'references GTA 6'),
                                (pb_avant, (90, 200, 255), 'notre projet, LUT coupee'),
                                (pb_apres, (120, 255, 150), 'notre projet, LUT installee')):
        for p in nuage:
            x, y = px(p)
            d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=couleur)
    y = 16
    for couleur, nom in (((255, 190, 90), 'references GTA 6'),
                         ((90, 200, 255), 'notre projet, LUT coupee'),
                         ((120, 255, 150), 'notre projet, LUT installee')):
        d.ellipse([marg, y, marg + 12, y + 12], fill=couleur)
        d.text((marg + 20, y), nom, fill=(235, 244, 252))
        y += 18
    d.text((marg, h - 26), 'composante latente 1 ->', fill=(170, 190, 210))
    d.text((10, marg), 'composante\nlatente 2', fill=(170, 190, 210))
    img.save(chemin)
    return chemin


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--points', type=int, default=120)
    a = ap.parse_args()

    _, _, f_ref = domaine.corpus(REF, limite=a.points, graine=1, hud=True)
    _, _, f_avant = domaine.corpus(AVANT, limite=60, graine=2)
    _, _, f_apres = domaine.corpus(NOTRE, limite=60, graine=2)
    if len(f_ref) < 10 or len(f_avant) < 5 or len(f_apres) < 5:
        print('corpus insuffisant (lancer balayage_domaine.py / extraire_references.py)')
        return 1
    vr = vecteurs(f_ref, hud=True)
    v_avant = vecteurs(f_avant)
    v_apres = vecteurs(f_apres)
    mu, sd, base, variance = espace.acp(np.vstack([vr, v_avant, v_apres]), dims=12)
    pr = espace.projeter(vr, mu, sd, base)
    p_avant = espace.projeter(v_avant, mu, sd, base)
    p_apres = espace.projeter(v_apres, mu, sd, base)
    d_avant = espace.frechet(pr, p_avant)
    d_apres = espace.frechet(pr, p_apres)

    print('%d references, %d sans LUT, %d avec LUT — ACP garde %.0f %% de la variance (%d axes)'
          % (len(vr), len(v_avant), len(v_apres), variance * 100, base.shape[1]))
    print('distance de Frechet dans l’espace latent : %.2f -> %.2f (%+.0f %%)'
          % (d_avant, d_apres, 100 * (d_avant - d_apres) / d_avant))
    ecarts = (p_avant.mean(axis=0) - pr.mean(axis=0))
    tri = np.argsort(-np.abs(ecarts))
    print('axes les plus decales (avant correction) :')
    for i in tri[:8]:
        print('   axe %2d : %+.2f' % (i + 1, ecarts[i]))

    # ce que signifient ces axes : descripteurs qui y contribuent le plus
    noms = espace.noms()
    for i in tri[:4]:
        charges = base[:, i]
        top = np.argsort(-np.abs(charges))[:6]
        detail = []
        for j in top:
            a_ref = vr[:, j].mean()
            a_nos = v_avant[:, j].mean()
            detail.append('%s (%+.2f : %.3f vs %.3f)' % (noms[j], charges[j], a_ref, a_nos))
        print('\naxe %d (reference -> nous) :\n   ' % (i + 1) + '\n   '.join(detail))
    chemin = nuage_png(pr[:, :2], p_avant[:, :2], p_apres[:, :2], SORTIE_PNG)
    json.dump({'references': len(vr), 'rendus_sans_lut': len(v_avant),
               'rendus_avec_lut': len(v_apres), 'variance': variance,
               'frechet_avant': d_avant, 'frechet_apres': d_apres,
               'centres': {'reference': pr.mean(axis=0).tolist(),
                           'nous_avant': p_avant.mean(axis=0).tolist(),
                           'nous_apres': p_apres.mean(axis=0).tolist()}},
              open(SORTIE_JSON, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print('nuage :', chemin)
    print('chiffres :', SORTIE_JSON)
    return 0


if __name__ == '__main__':
    sys.exit(main())
