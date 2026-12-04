# anfa_place — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/anfa_place/anfa_place_3d_v2.glb` (Codex V2.3), modifié par
`tools/touche_claude/anfa_place/build.py` (Blender -t 4) ; rendus : `render.py` + `compose.py`.

## Écarts relevés (référence = collage, panneau entrée + panorama)
- Porche peu saillant (1,6 m de retrait, cadre plat), alors que la référence montre un portique profond à sous-face sombre.
- Lettres ANFA PLACE MALL quasi plates (12 mm) et petites, alors qu'elles sont grandes, en relief, posées sur l'acrotère.
- Verrière à ossature acier visible derrière l'acrotère sur la référence : absente (les voûtes centrales ne se voient pas depuis la rue).
- Chevrons de teinte uniforme (variation aléatoire par lame, moyennée) ; la référence a de grands pans alternés clair/foncé, une pierre plus brune.
- Longue boîte sans ressaut : pas de casquettes, pas de variation de hauteur, pas de couronnement.

## Changements
- Porche monumental est : cadre en pierre saillant de 5,5 m, monté à 16,2 m (1,8 m au-dessus de l'acrotère), sous-face sombre avec spots, filets bronze, couronnement clair. La rampe PMR, qui traversait le porche, est refaite le long du mur à gauche (comme sur la référence).
- Lettres en relief (0,45 m d'épaisseur, 2,9 m de haut, 31 m de long) sur un rail d'acier posé sur l'acrotère.
- Verrière cintrée (10 × 69 m, flèche 2,5 m) avec arcs, pannes et fermes en treillis derrière l'acrotère est ; les clims, extracteurs et lanterneaux qui se trouvaient dans cette zone sont retirés.
- Attique : le bloc aveugle sud-ouest (0 à 30 m) monte de 1,65 m, chevrons prolongés : ça crée le ressaut.
- Façade vitrée sud : casquette bronze saillante (1,2 m) en tête de chaque baie et bandeau d'étage saillant ; couronnement clair continu sur tout l'acrotère.
- Teintes : chevrons teintés par panneau de 2,1 m (alternance clair/foncé, 18 % de variation par lame) ; pierre assombrie et plus brune (référence ≈ RGB 140/100/70).

## Chiffres
- Triangles : 523 924 → ~536 100 (+2,3 %). Poids : 36,0 Mo → 38,7 Mo.
- Bounds (Blender, Z haut ; X long, Y profondeur) : avant X −11…155, Y −11…92,6, Z −0,5…17,87 ; après identiques
  (le porche avance jusqu'à x = 149,75, à l'intérieur du parvis ; point haut inchangé à 17,87 = voûtes centrales).
  Même origine, échelle et orientation ; remplacement en place possible.

## Limites
- Le cadre du porche est en pierre unie (sans chevrons) : il reste un peu plat et orangé de près.
- La façade vitrée et les baies Codex ne sont pas changées (largeurs irrégulières conservées).
- La verrière est une interprétation (position et dimensions estimées).
