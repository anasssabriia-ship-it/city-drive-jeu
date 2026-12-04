# pershing_hi3d_affine — touche Claude (2026-10-29)

Script : `tools/touche_claude/pershing_hi3d_affine/build.py` (+ `render.py`, `compose.py`).
Source : `assets/all_new_models_v23/pershing_hi3d_affine/pershing_hi3d_affine.glb` (conservé intact,
le scan Hi3D et toutes les enseignes V23 sont gardés ; on ajoute un objet `Claude details nets`).

## Écarts relevés (référence vs V23)
- Nez de dalle / corniches du bloc Pershing mous (arêtes du scan, coulures blanches au-dessus du lounge).
- Store bleu d'Elly's plat et baveux, sans lambrequin.
- Enseignes Exchange / Elly's / Oliver / La Croisette = simples plans sans caisson ni cadre.
- Lounge sans garde-corps vitré net ; bloc La Croisette sans corniches franches (entablement, étage).

## Changements (géométrie ajoutée, positions relevées par lancer de rayons sur le GLB)
- Bloc Pershing : appui saillant sous les enseignes, nez de dalle au-dessus, nez haut/bas du bandeau « M »,
  dalle de balcon + garde-corps vitré (poteaux alu, main courante, lisse), bandeau haut net masquant les
  coulures, couronnement d'acrotère avec goutte d'eau.
- Store bleu Elly's en relief : toile inclinée, lambrequin festonné, joues, 3 bras acier.
- Caissons sombres + cadres saillants (alu ; laiton pour OLIVER et LA CROISETTE).
- La Croisette : appui sous l'entablement, corniche + filet au-dessus, corniche haute de l'étage.
- Tour gauche : couronnement.

## Chiffres
- Triangles : 244 727 → 245 863 (+1 136). Poids : 10,09 Mo → 10,17 Mo. 12 images embarquées, pas de Draco.
- Bounds (glTF, Y haut) avant : [-10.87, 0.00, -22.50] → [10.88, 26.30, 22.50] ; après : identiques.
  Même origine, orientation et échelle (remplacement direct possible).

## Limites
- Le scan reste mou ailleurs (RDC, bloc central, arrière) ; le logo « M » reste celui du scan.
- Le bâtiment reste plus compact/haut que la référence (proportions du scan non modifiées).
- Le verre du garde-corps est en alpha blend (35 %).
