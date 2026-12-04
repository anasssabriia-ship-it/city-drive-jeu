"""#7 (2026-11-26, l'utilisateur : « un grand mur à la hauteur des immeubles à côté pour cacher ce qui est derrière, texture
brique rose et ciment déjà faite ») : mur de 14 m, 0,4 m d'épaisseur sur la ligne #7, briques + poteaux ciment
(assets/zone24/briques_ciment.png, 5,76 x 3,35 m à l'échelle réelle) sur les deux faces et les bouts ; rangée du bas
salie en pied (tex/briques_pied.jpg) ; chaperon ciment 0,5 x 0,12 m.
    blender -b --python tools/bourgogne_retouches/mur_briques.py  ->  assets/bourgogne_retouches/mur_briques.glb"""
import sys; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy
from commun import *
bpy.ops.wm.read_factory_settings(use_empty=True)
M = {'briques': mat('mb_briques_ciment', tex=R / 'assets/zone24/briques_ciment.png', rough=.9),
     'pied': mat('mb_briques_ciment_sale', tex=TEX / 'briques_pied.jpg', rough=.92),
     'chaperon': mat('mb_chaperon_ciment', tex=R / 'assets/hotel_cloture/tex/beton_cloture.jpg', rough=.9)}
g = Geo(M, {'briques': (5.76, 3.35), 'pied': (5.76, 3.35), 'chaperon': (3., 3.)})
p0, p1 = poly(7, ferme=False)[[0, -1]]
H, E, HP = 14.0, 0.4, 3.35
g.mur('pied', p0, p1, -0.2, HP, E, bouts=True)                    # (v = z / 3,35 : la rangée du bas tombe pile sur l'image salie)
g.mur('briques', p0, p1, HP, H, E, bouts=True)
d = (p1 - p0) / np.linalg.norm(p1 - p0)
g.mur('chaperon', p0 - d * .05, p1 + d * .05, H, H + .12, E + .1, bouts=True, dessous=True)
g.objets('mur_briques_')
exporter(OUT / 'mur_briques.glb')
print('longueur %.1f m' % np.linalg.norm(p1 - p0))
