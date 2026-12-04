# Complexe West L.A / Auto Nejma V2

Commande : `tools/run_west_la_v2.sh`.

Reconstruction avec la bibliothèque V2 depuis la planche fournie. Le restaurant comprend les terrasses, vitrines en retrait, étage en briques, enseignes orange extrudées, éclairage émissif et mobilier. Le showroom utilise un contour arrondi avec enveloppe vitrée, lames métalliques géométriques, bandeau argenté remontant à droite, terrasse sur le toit, pergola, étoiles à trois branches et totem. Jardin et palmiers simplifiés.

Trois exports : complexe complet, restaurant seul et showroom seul. Les deux fichiers séparés sont centrés sur leur propre origine ; `parts.json` conserve leur décalage dans le complexe. Fichiers prêts pour Godot dans `assets/godot/`, sources et rendus sous `assets/image_models_20261027/buildings_3d_v2/west_la_complex/`.

Les voitures du showroom et certains détails intérieurs restent dans les textures photographiques ; les vitrages sont opaques, aucun intérieur complet n'est reconstruit. Le plan, les cotes, l'arrière et les détails masqués sont estimés depuis les vues. Les lumières sont des matériaux émissifs, sans éclairages dynamiques ajoutés au GLB. Les garde-corps utilisent de l'alpha.

Le rendu réimporte le complexe et vérifie baies, lames, enseignes, textures intégrées et poids. `WEST_LA_VIEW=facade` permet de ne rendre qu'une vue. Projet Godot externe non modifié.
