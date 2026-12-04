# EuroLUX — touche Claude (2026-10-29)

Script : `tools/touche_claude/eurolux/build.py` (Blender `-b -t 4 --python build.py -- <dossier_tmp>`),
rendus `render.py` (caméras fixes identiques Avant/Après), `compose.py` (planche).
Modèle procédural reconstruit à partir de `build_eurolux()` (tools/build_other_buildings_3d_v2.py), même repère.

## Écarts relevés (référence vs Codex)
- Peau de lames gris foncé, dense, presque plate ; lames trop fines, aucune lecture d'épaisseur ni d'ombre.
- Façade avant droite : la référence montre une façade pliée (partie gauche en retour, mur béton aveugle dessous).
- RDC trop bas (3,9 m), vitrage au nu de la peau : pas de retrait ni de sous-face, piliers blancs absents.
- Enseigne EUROLUX petite, claire sur lames claires, peu lisible ; logo en 6 500 triangles de tiges.
- Local de toiture carré alors que l'auvent de la référence a un pan coupé.

## Changements
- Plan : pan coupé ~18° à gauche de la façade avant (de (0;2,4) à (7,5;0)), angle droit légèrement arrondi.
- Peau de lames continue, balayée le long du plan (pan coupé + arrondi + côté), détachée de 0,33–0,67 m,
  lames profilées plus épaisses gris aluminium clair (peu métallique pour ne pas noircir en jeu),
  bandeau bas, montants verticaux, joues de fin de peau, couronnement blanc.
- Étages derrière la peau : allèges grises + vitrage fumé + meneaux, nez de dalle.
- RDC 4,6 m vitré en retrait de 0,8 m, sous-face blanche, piliers blancs + colonne ronde d'angle,
  8 lisses basses devant les piliers sur la moitié haute du RDC, portes vitrées côté droit,
  mur béton brut (texture Codex teintée) sous le pan coupé.
- Enseigne côté droit : lettres EUROLUX anthracite en relief (7,8 m de long), filet clair, rails, logo anneau + « E ».
- Toiture : local à pan coupé avec bandeau vitré, auvent débordant qui suit le pan coupé, pergola conservée,
  garde-corps vitré qui suit le nouveau plan ; jardinières (3 côté droit + 2 devant).

## Chiffres
| | Avant (Codex v23) | Après (Claude) |
|---|---|---|
| Triangles | 18 603 | 19 280 |
| Poids GLB | 1,56 Mo | 1,22 Mo |
| Bounds min (Blender, Z haut) | (-1,75 ; -2,25 ; -0,16) | (-1,75 ; -2,25 ; -0,16) |
| Bounds max | (25,75 ; 20,25 ; 17,90) | (25,75 ; 20,25 ; 17,77) |
Même origine au sol, même orientation (façade avant vers -Y Blender = +Z glTF), même parvis/emprise.
Textures embarquées 384 px (enduit, béton), aucune extension glTF requise.

## Limites
- Les vitrines photographiques V23 du RDC ne sont plus utilisées (remplacées par vraie géométrie : verre, meneaux, piliers).
- Pas de palmiers (végétation laissée au jeu) ; bornes et trottoir non modélisés.
- Côté gauche et arrière toujours estimés (enduit blanc + fenêtres), non visibles sur la référence.
- Le pli de façade gauche est peu visible sous l'angle de la planche (caméra côté droit).
