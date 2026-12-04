# villa_tropicale — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/villa_tropicale/villa_tropicale_3d_v2.glb` (V23 Codex), retouché par
`tools/touche_claude/villa_tropicale/build.py` (Blender, `-t 4`). Rendus : `render_compare.py`, planche : `make_comparaison.py`,
texture de feuillage procédurale : `make_texture.py` → `textures/massif.jpg`.

## Écarts relevés (référence = collage)
- Volume en pierre trop bas : il dépassait à peine de la clôture (rapport mur/haut du volume 0,46 contre ~0,35 sur la référence) ; bandeau de pierre au-dessus de la baie trop mince.
- Auvent de baie épais, peu saillant, en pierre ; aucun couronnement ni débord de toit ; ailes blanches sans casquettes (cubes nus).
- « Palmiers éventail » : grands disques couchés sur le mur, illisibles.
- Peu de vert au-dessus de la clôture (la référence montre une masse végétale dense derrière le mur) ; haies et sous-bois en découpe photo jaunâtre qui se lisaient comme des rochers.

## Changements
- Volume pierre surélevé de 1,32 m (6 lits de joints) : haut 5,85 → 7,17 m ; UV de la pierre prolongées (pas d'étirement), joints dupliqués, toit et ventilations remontés.
- Couronnement fin en débord (0,22 m) autour du toit du volume pierre ; casquette fine (0,16 m) et profonde (1,25 m) au-dessus de la baie en béton clair, à la place de l'auvent en pierre ; dalles fines en débord (0,45 m) sur les deux ailes blanches ; bandeau au-dessus de la porte latérale.
- 5 palmiers éventail reconstruits aux mêmes emplacements (24 palmes plissées dressées, pointes fendues).
- 26 massifs arbustifs denses entre clôture et villa, plus bas devant la baie pour la laisser lisible ; texture de feuillage procédurale appliquée aussi aux haies/sous-bois existants.
- Fougères du trottoir allégées (14 plantes sur 29 retirées) pour compenser.

## Chiffres
- Triangles : 257 562 → 230 151. Poids : 18,1 Mo → 15,9 Mo. Textures embarquées (15 images), pas d'extension obligatoire.
- Bounds (Blender, Z haut) identiques avant/après : min (-1,80 ; -5,30 ; -0,32), max (35,20 ; 20,50 ; 16,82). Même origine, orientation, échelle.

## Limites
- Les palmiers hauts et le reste du jardin sont conservés tels quels ; les massifs sont des volumes lissés texturés (pas de feuilles individuelles).
- Les vitrages restent les panneaux photo opaques du V23 ; la baie n'a pas été agrandie.
- Couleur de la pierre inchangée (déjà proche : ~90/255 gris sur la référence et la texture).
