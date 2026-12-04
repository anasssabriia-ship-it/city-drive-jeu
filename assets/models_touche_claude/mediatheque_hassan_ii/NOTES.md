# Médiathèque Hassan II — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/mediatheque_hassan_ii/mediatheque_hassan_ii_3d_v2.glb` (patches photo V23 conservés).
Script : `tools/touche_claude/mediatheque_hassan_ii/build.py` (+ `render.py`, `compose.py`).

## Écarts relevés (planche vs V23)
- Tour d'entrée trop basse / peu dominante (26 m ; planche : ~3,3 × la hauteur de l'arcade, baie haute vers 55 % de la hauteur).
- Baies cintrées à peine creusées (vitrage 0,30 m derrière le nu) : façades plates, peu d'ombre.
- Couronnements faibles : acrotère simple, pas de corniche ni de gradins/merlons.
- Grandes baies de la tour sans l'oriel/loggia en saillie à cadre ocre de la planche.
- Arcades frontales sans les piliers ocre à soubassement zellige ni les épis/pots au-dessus.
- Peu de contraste enduit ivoire / pierre ocre.

## Changements
- Tour rehaussée à 30,5 m (+1,5 m sous la baie haute, +3 m au-dessus) ; décor, inscriptions et portes intacts.
- 126 baies vitrées creusées : vitrage + menuiseries reculés de 0,95 m (≈1,25 m de profondeur), tableaux d'arc réels (intrados en pierre ombrée) épousant le profil outrepassé.
- Oriels en saillie (≈1 m) sur les deux grandes baies de la tour : joues, tablette sur culot, auvent et crête à degrés en pierre ocre.
- Couronnement de tour : corniche à deux gradins sur corbeaux, filet d'attique, merlons à degrés, tours d'angle et frontons à degrés au centre des deux façades.
- Merlons à degrés sur l'aile extérieure, les ailes frontales et les pavillons arrière.
- Piliers d'arcade ocre avec soubassement zellige et épis tournés (ailes frontales, pavillons) ; épis sur les pilastres des galeries.
- Teintes : enduit légèrement rosé/moins jaune, pierre sculptée plus ocre et plus sombre.

## Chiffres
- Triangles : 235 950 → 265 350 (+12 %).
- Poids : 14,95 Mo → 17,22 Mo.
- Bounds (Blender, Z haut) : avant [-2, -10, -0,3] → [114, 112, 28,12] ; après [-2, -10, -0,3] → [114, 112, 33,05].
  Emprise, origine au sol, échelle et orientation inchangées (seule la hauteur max augmente, sommet de la tour).

## Limites
- Les arcades frontales restent vitrées (pas de loggia ouverte traversante comme sur la planche).
- Vus en biais, les tableaux d'arc profonds masquent une partie du vitrage (effet réaliste mais plus « plein »).
- Parvis et jardins non modifiés ; enduit et décors fins toujours en texture/volumes simplifiés.
