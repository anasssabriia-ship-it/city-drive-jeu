# Vues verticales (caméra droit vers le sol) en damier le long d'un corridor (2026-11-14, Val d'Anfa -> mall).
# Écrit nom;cam x y z;cible x y z (cm Unreal) pour -CasaTour. Haut de l'image = côté terre/mer selon le corridor,
# droite de l'image = sens A -> B. Usage : python tour_vue_haut.py sortie.txt
import math, sys
A = (-417212, 140486, 781)       # cible val_anfa_mall_1
B = (-670682, 303341, 1357)      # cible val_anfa_mall_6
H = 40000                        # hauteur caméra 400 m -> emprise ~800 x 450 m (FOV 90, 16:9)
MARGE, PAS, RANGS = 45000, 60000, (-40000, 0, 40000)
ux, uy = B[0] - A[0], B[1] - A[1]; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
fx, fy = uy, -ux                 # avant de la caméra (haut de l'image) = droite tournée de -90°
n = int(math.ceil((L + 2 * MARGE) / PAS)) + 1
pas = (L + 2 * MARGE) / (n - 1)
lignes = []
for r, dec in enumerate(RANGS):
    for i in range(n):
        s = -MARGE + i * pas
        t = min(max(s / L, 0), 1)
        x = A[0] + ux * s - fx * dec; y = A[1] + uy * s - fy * dec   # rang 0 = haut de la mosaïque
        z = A[2] + (B[2] - A[2]) * t
        lignes.append('haut_r%d_c%02d;%.0f;%.0f;%.0f;%.0f;%.0f;%.0f' % (r, i, x, y, z + H, x + fx * 10, y + fy * 10, z))
# (une vue d'ensemble à 2 km est noyée dans le brouillard : pas gardée)
open(sys.argv[1], 'w', encoding='utf8').write('\n'.join(lignes) + '\n')
print(len(lignes), 'vues,', n, 'colonnes x', len(RANGS), 'rangs, longueur %.0f m' % (L / 100))
