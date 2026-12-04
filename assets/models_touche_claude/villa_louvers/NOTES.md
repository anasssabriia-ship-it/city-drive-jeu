# villa_louvers — touche Claude (2026-10-29)

## Écarts relevés (référence vs modèle Codex v23)
- Le brise-soleil n'était qu'un écran plat collé à la façade : la référence montre un caisson bois profond en porte-à-faux qui enveloppe l'angle, avec un rez-de-chaussée en retrait dessous.
- Portique bois : montants fins plaqués contre le mur, peu lisibles ; sur la référence ils sont épais, avancés sur la terrasse, avec une poutre haute et une couverture à solives.
- Façade gauche à l'étage trop plate ; enduit beige au lieu de blanc, bois trop clair (contraste blanc/bois/anthracite faible).

## Changements (tools/touche_claude/villa_louvers/build.py, copie de tools/villa_louvers_v2/build.py)
- Caisson de lames : avance de 1,8 m (y -0,62 → 1,2), x 8,45 → 16,75, z 3,3 → 9,4, retours à gauche et à droite (jusqu'à y 4,7), dessus/dessous en bois, 6 ailettes verticales sombres, lames inclinées à 10°, balcons blancs et garde-corps vitrés à l'intérieur, plantes.
- Rez-de-chaussée du volume droit reculé de 1,1 m (y 2,3) : porte-à-faux avec rive de dalle blanche, sous-face bois, pilier en retrait, terrasse couverte.
- Portique : montants 0,36×0,45 avancés à y 2,55, poutre haute à 10 m, 11 solives jusqu'à la toiture (garde-corps vitré frontal gauche supprimé pour éviter les collisions).
- Cadre blanc saillant (0,75 m) autour du vitrage de l'étage gauche.
- Textures recolorées vers les teintes échantillonnées (prepare_textures.py) : enduit blanc (241,238,233), bois brun foncé (92,64,47), murs de clôture/podium en béton gris.

## Chiffres
- Triangles : 24 744 → 27 368 ; poids : 2,01 Mo → 1,89 Mo ; 8 textures embarquées, sans extension requise.
- Emprise (Blender Z haut, mesurée sur les sommets) : avant min (-2,0 ; -3,5 ; -0,24) max (18,0 ; 16,5 ; 12,4) → après identique. Même origine, même orientation, même façade avant (-Y Blender).

## Reproduire
`python3 tools/touche_claude/villa_louvers/prepare_textures.py` puis
`VL_TMP=<dossier tmp> blender -b -t 4 --python tools/touche_claude/villa_louvers/build.py` (GLB dans <tmp>/villa_louvers/villa_louvers_3d_v2.glb, copié ici sous villa_louvers_claude.glb) ;
rendus : `render_compare.py -- <glb> <préfixe>` (même caméra pour Avant/Après).

## Limites
- Reconstruit depuis le script procédural V2 : les 4 retouches photographiques de vitrage de la révision v23 (rideaux individualisés) ne sont pas reprises (vitrages photo V2 d'origine).
- Demi-berceau, local de toit et façades arrière inchangés ; podium avant gauche toujours simplifié (pas de masse pleine plantée comme sur la référence).
