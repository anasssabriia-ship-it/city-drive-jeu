"""Signature visuelle d'un materiau par defaut sur une zone donnee d'une capture.

Le defaut d'Unreal (gris 0,5, rugosite 0,5, sans texture) se reconnait sans discussion :
chroma quasi nulle et tres peu de nuances. On le mesure sur une boite qu'on designe a la main
 autour du vehicule, ce qui tranche la question « les avertissements de cuisson ont-ils un effet
visible ? » sans rien reparer au hasard.

Usage : python signature_materiau.py <image> <x0> <y0> <x1> <y1>
"""
import sys

import cv2
import numpy as np

sys.path.insert(0, r'C:\dev\game\tools\domaine')
import domaine


def main():
    img = cv2.imread(sys.argv[1])
    if img is None:
        print('image illisible')
        return 1
    x0, y0, x1, y1 = (int(v) for v in sys.argv[2:6])
    zone = img[y0:y1, x0:x1][:, ::-1]                      # BGR -> RGB
    L = domaine.lab(zone)
    a, b = L[..., 1], L[..., 2]
    c = np.hypot(a, b)
    l = L[..., 0]
    nuances = len(np.unique(np.round(l / 3).astype(int)))
    chroma_nuances = len(np.unique(np.round(c / 2).astype(int)))
    print('zone %dx%d | L* %.1f (ecart %.1f) | chroma moyenne %.2f (p95 %.2f) | '
          'nuances de L* %d | nuances de chroma %d'
          % (zone.shape[1], zone.shape[0], l.mean(), l.std(), c.mean(),
             np.percentile(c, 95), nuances, chroma_nuances))
    if c.mean() < 2.0 and nuances < 25:
        print('=> signature d un materiau par defaut (gris plat).')
    elif c.mean() < 4.0:
        print('=> tres peu colore : a verifier (vitre, chrome, pneu ?).')
    else:
        print('=> materiau reellement colore : pas de matériau par defaut dans cette zone.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
