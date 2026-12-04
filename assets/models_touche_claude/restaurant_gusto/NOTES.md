# Restaurant Gusto — touche Claude

Script : `tools/touche_claude/restaurant_gusto/run.sh <dossier_tmp>` (build.py → GLB, render.py, compose.py, stats.py).
Base : `tools/gusto_v23/build.py`. Mêmes textures relevées, mêmes lettrages tracés et mêmes 8 baies inclinées mesurées (lus en lecture seule dans `assets/all_new_models_v23/restaurant_gusto/`).

## Écarts relevés (référence vs Codex)
- Bâtiment trop bas et écrasé : 8,8 m pour le bloc gauche, alors que la référence montre RDC + gros bandeau + étage + attique haut (~11 m).
- Pas de pilastre d'angle pleine hauteur à gauche ; attique trop fin ; pas d'attique bas à bandeau gris à droite du monogramme.
- Bandeau au-dessus des vitrines trop mince (0,38 m), sans porte-à-faux profond ni sous-face sombre, sans extrémité arrondie.
- Monogramme petit (2,8 m, relief 3,5 cm) sur un panneau plat ; enseigne « Gutado » petite.
- Bloc central et bloc droit sans encorbellement ni angles arrondis ; vitrines au même plan que l'étage.

## Changements
- Bloc gauche : vitrines en retrait (1,1 m), gros bandeau blanc en porte-à-faux 4,0→5,9 m (débord 1,4 m) à extrémité droite arrondie (R 1,1 m), corniche, sous-face sombre à spots ; étage de baies inclinées recalé entre le pilastre et le bloc central ; attique haut 8,45→11,2 m à joints de panneaux + garde-corps ; panneau du monogramme saillant (13,5–17,5 m, jusqu'à 11,85 m, angles arrondis, couvertine) ; attique bas à bandeau gris + garde-corps.
- Pilastre d'angle pleine hauteur (0→11,75 m) à joints.
- Monogramme ≈ 3,05 m × 2,7 m, relief 9 cm ; enseigne 5,7 m × 1,55 m, relief 7 cm, bordeaux plus saturé.
- Bloc central : étage en encorbellement (0,9 m) à angle avant droit arrondi (R 1 m), bandeaux saillants, couvertine grise, piliers d'entrée, menu sur pilier ; toiture-terrasse à pergola remontée à 9,45 m.
- Bloc droit : étage avancé sur vitrines en retrait, bandeaux saillants + bandeau gris en tête, angle droit arrondi (R 0,6–0,7 m), écrans à lames bois au RDC ; pergola à 9,05 m.
- Terrasse, soubassement en pierre, marches, garde-corps, mobilier, jardinières conservés.

## Chiffres
- Triangles : 32 478 → 31 510. Poids : 2 493 988 → 2 444 936 octets. 14 images intégrées, pas d'extension requise.
- Bounds Blender (Z haut ; glTF +Y haut) : avant min (0, −5, 0) max (46,06, 11, 11,01) → après min (−0,05, −5, 0) max (46, 11, 12,17).
  Même origine, même orientation (façade vers −Y Blender), même emprise ; seule la hauteur augmente (attique 11,2 m, panneau 11,85 m, pergolas ~12,2 m).

## Limites
- Vue unique : arrière, retours et profondeurs estimés ; façade toujours rectiligne (la référence est en légère perspective/biais à droite).
- Pierre photo un peu plus blanche que la référence sous l'éclairage de rendu ; vitrages opaques photographiques.
