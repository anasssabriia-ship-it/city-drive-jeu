# Aksal Mall — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/aksal_mall/aksal_mall_3d_v2.glb` (Codex V2.3), modifié par
`tools/touche_claude/aksal_mall/build.py` (Blender 5, `-t 4`). Rendus : `render.py`, planche : `compose.py`.

## Écarts relevés (référence vs Codex)
- Tambour elliptique rouge/blanc écrasé : la grande verrière (30×28 m) débordait devant le tambour et
  cachait le bandeau blanc ; vu d'en haut on ne voyait presque que du bleu et du toit beige.
- Pas d'anneau de couronnement ni de corniches saillantes ; étoiles petites.
- Tour totem trapue (46 m, cabine dans le prolongement du fût), lanterne dorée peu lisible.
- Toit plat beige quasi vide ; référence : toit gris clair très encombré (édicules, centrales).
- Pierre crème alors que la référence est blanc/gris clair.

## Changements
- Tambour reconstruit sur la même ellipse (centre 50,14, 30×17 m) : vitrage RDC conservé, bandeau rouge
  6,3–18 m entre deux bandeaux saillants, bandeau blanc 18,5–29 m avec rainures et joints verticaux,
  anneau complet qui émerge au-dessus du toit, double corniche (débord 0,75 m) + retrait, verrière
  posée DANS le tambour (base 31,5 m, flèche 9 m, nervures, lanterneau). Étoiles vertes 3,3 m en relief.
- Verrière arrière posée sur un tambour bas blanc avec corniche.
- Tour refaite : fût évasé 15 m → 6,2 m (z 34) → 12,6 m, arêtes alu, cabine évasée à 8 vitrages dorés
  et montants, dalle débordante, bandeau « Morocco Mall », garde-corps et arche dorés : 62,6 m au sommet.
  AKSAL / goutte / NESK encadré posés sur la face inclinée.
- Toit : 16 édicules techniques + 260 centrales/condenseurs (en plus des existants), toiture gris clair,
  pierre désaturée vers le blanc cassé, équipements gris.
- Conservé tel quel : coque, atriums photo V2.3, ellipsoïde métallique, socles, gaines, coursives.

## Chiffres
- Triangles : 99 912 → 85 692 (verrières à nervures moins denses, textes plus simples ; plus de volumes).
- Poids : 6,02 Mo → 5,57 Mo, 9 images JPEG embarquées (≤ 2048 px), aucune extension obligatoire.
- Bounds (Blender Z-haut, m) avant : (-19,0 ; -37,0 ; -0,7) → (168,04 ; 188,0 ; 52,1)
  après : (-19,0 ; -37,0 ; -0,7) → (168,04 ; 188,0 ; 62,6). Même emprise, même origine, même façade
  avant (-Y Blender = +Z glTF) ; seule la hauteur max augmente (tour plus haute).

## Limites
- Ellipsoïde, façades latérales/arrière et vitrages d'atrium non retouchés (façades latérales encore
  plus uniformes que la référence, pas de vitrines au RDC latéral).
- Pas de pelouses ni de parvis paysager (le jeu gère le sol).
- Équipements de toiture placés aléatoirement (graine fixe), pas une copie de la planche.
- `aksal_mall_claude.blend` = scène exportée (pratique pour retoucher).
