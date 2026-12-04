# ilot_commercial_lachbal — touche Claude

Source : `assets/all_new_models_v23/ilot_commercial_lachbal/` (procédural, `tools/ilot_lachbal_v23/build.py`).
Script : `tools/touche_claude/ilot_commercial_lachbal/build_claude.py` (copie modifiée, textures lues dans le dossier v23),
rendus `render.py` (même caméra avant/après), `compose.py`.
Reproduire : `LACHBAL_TMP=<dossier tmp> blender -b -t 4 --python build_claude.py` puis copier le GLB ici.

## Écarts relevés (référence vs Codex)
- Marquise de la terrasse du café trop fine et peu débordante, sans retombée.
- Stores toile du RDC courts (1,4 m), plats, angle mal raccordé.
- Volume haut anthracite sans corniche ; faces très « bloc ».
- Tour rouge : casquettes minces, pas de couronnement incliné, montants plats.
- Boutiques de gauche : pas de nez de dalle ni de couvertines, façades plates.
- Terrasse d'angle du RDC peu lisible (pas de colonnes).

## Changements (ce qui était bon est conservé : couleurs, enseignes, vitrages, toiture)
- Marquise café : débord 1,0 m devant le garde-corps, retombée tan 0,52 m enveloppant l'angle, sous-face sombre, 5 poteaux bronze en rive.
- Stores : 2,1 m de profondeur, profil bombé en 2 pans, raccord en croupe à l'angle, coffres d'enroulement, lambrequins, bras.
- Nez de dalle saillant (0,5 m) sous le garde-corps vitré, façade + retour.
- Corniche débordante (0,4–0,5 m, 0,30 m d'épaisseur) + couvertine sur le volume haut du café.
- Tour rouge : casquettes 1,36 m × 0,26 m, fronton incliné au sommet, montants rouges saillants (0,9 m).
- Boutiques blanche/bleue/noire : nez de dalle au 1er, bandeau au 2e, couvertines colorées en acrotère.
- 5 colonnes anthracite fines devant la terrasse d'angle du RDC.

## Chiffres
- Triangles : 38 900 → 39 344 ; poids GLB : 2,53 Mo → 2,56 Mo (textures embarquées, sans extension).
- Bounds (Blender, Z haut) avant : min (-1.85, -2.5, -0.2) max (26.85, 17.1, 13.63)
- Bounds après : min (-1.85, -2.5, -0.2) max (27.14, 17.1, 13.63) — seul le store latéral dépasse de 0,29 m en +X ; même origine/orientation/échelle.

## Limites
- Les volumes restent ceux de Codex (pas de nouveaux retraits d'étages) ; arrière et faces cachées inchangés.
- Toile des stores unie (pas de rayures/plis) ; terrasse d'angle du RDC toujours vitrée (colonnes ajoutées devant).
- Un climatiseur du toit du café rehaussé pour rester au-dessus de la corniche.
