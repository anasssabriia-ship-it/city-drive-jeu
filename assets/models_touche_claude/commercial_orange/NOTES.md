# commercial_orange — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/commercial_orange/commercial_orange_3d_v3.glb` (procédural Codex + vitrages texturés V23).
Script : `tools/touche_claude/commercial_orange/build.py` (+ `render.py`, `compose.py`).
Commande : `blender -b -t 4 --python build.py -- <glb V23> commercial_orange_claude.glb commercial_orange_claude.blend`

## Écarts relevés (référence vs V23)
- Corniche haute : sur la référence, énorme débord (~1,5 m) avec face verticale + grande face inclinée et angles en pan coupé ; V23 = boîte plate de 1,6 m, angles vifs.
- Bandeau médian : très épais (~1,5 m) et saillant, retourné sur les pignons ; V23 = 0,9 m, peu saillant.
- Retours d'angle orange au RDC (bases hautes, chutes sous bandeau) et socle interrompu aux portes ; absents en V23 (socle continu devant les portes).
- Enseigne centrale : plaque hexagonale en métal sombre à cadre épais, lettrage/treillis en relief devant une arche orange ; V23 = petite demi-lune plate.
- Logo droit : grande silhouette orange en relief à bord saillant ; V23 = petite forme plate.
- Fenêtres étroites du pignon gauche : présentes sur la référence, noyées dans le mur en V23 (invisibles).
- RDC (signalé en 2e passe) : sur la référence, presque tout vitré à droite de la porte centrale (vitrines hautes + 2 doubles portes vitrées) ; V23 = mur quasi aveugle avec 3 baies.
- Léger pli de la corniche côté droit sur la référence.
- Vide de 0–0,35 m sous les portes d'origine (fond noir visible).

## Changements
- Conservés : murs, vitrages texturés, huisseries, joints de façade.
- Supprimés/refaits : groupes Bandeaux, Toiture, Enseignes (+ joints posés dessus).
- Corniche balayée le long d'un contour à angles arrondis/facettés (R 1,6 m) : sous-face, nez à larmier arrondi, face inclinée plus claire, joints de panneaux ; dalle de toit à contour arrondi.
- Bandeau médian balayé 4,22–5,72 m, saillie 0,88 m, arêtes adoucies, retourné sur tout le périmètre, joints.
- Socle orange 0,52 m coupé aux 3 portes ; blocs d'angle en L (bas + sous bandeau) ; panneau orange gauche.
- Fronton (socle + arche orange) + enseigne hexagonale 5,2×3,1 m (cadre acier, fond sombre, lettrage « ZUANS » et treillis en relief).
- Logo droit 4,6×4 m : plaque orange + anneau saillant orange clair, support.
- 5 fenêtres étroites par pignon (cadre + vitrage).
- RDC droit (x 0,45→16) : mur, vitrages, huisseries et joints d'origine retirés (cellules du mur coupées pile à x = 0,45) puis reconstruits : 3 vitrines hautes (0,55→4,0 m, meneaux tous les ~1 m, imposte à 3,2 m) et 2 doubles portes vitrées (vantaux, poignées, seuils), vitrage sombre réfléchissant en retrait de 21 cm, trumeaux crème ; environ 12,6 m vitrés sur les 15,5 m à droite de la porte centrale. Socle coupé aux 4 portes.
- Seuils gris sous toutes les portes (bouchent le vide d'origine).
- Pli de corniche : à partir de x = 5,5 m, le nez recule de 3,5° en plan (≈0,6 m en bout), dalle, joints et logo suivent.
- Teintes rééchantillonnées : orange (246,122,32), corniche inclinée (252,140,52), crème (236,222,196).

## Chiffres
- Triangles : 5 416 → 6 250 ; poids GLB : 492 Ko → 464 Ko ; 13 textures embarquées, pas de Draco (seule extension : KHR_materials_specular, non obligatoire).
- Bounds (Blender, Z haut, avant = −Y ; GLB exporté +Y haut comme l'original) :
  - avant : (−16,70, −5,72, 0) → (16,70, 5,05, 12,27)
  - après : (−17,67, −6,76, 0) → (17,67, 6,24, 13,77)
  - Murs et emprise au sol inchangés (±16 × −4,81…4,57, origine au sol) ; l'augmentation vient uniquement des débords de corniche (+1 m/côté) et de l'enseigne plus haute.

## Limites
- Le pli ne concerne que la corniche (murs et bandeau restent droits).
- Vitrines opaques (pas d'intérieur modélisé).
- Lettrage de l'enseigne stylisé (traits), pas un logo exact.
- Vitrages et murs d'origine inchangés (pas de refonte des ouvertures).
