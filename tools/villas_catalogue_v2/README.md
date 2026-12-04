# Catalogue de 50 villas tropicales V2

Lancer `tools/run_villas_catalogue_v2.sh` depuis le dépôt. Blender 5, Python/Pillow. Pour reprendre une plage : les scripts Blender build.py et render.py acceptent `-- --start 12 --end 50`.

Référence principale : `50_villas_sans_numeros_8K (1).jpg`, 7680 × 5120. Extraction régulière en 5 colonnes × 10 lignes ; numéros 01 à 50 dans l'ordre de lecture. Cette numérotation remplace les erreurs de numérotation de la première planche. Les 50 configurations reproductibles sont conservées dans configurations.json.

Chaque maison possède deux niveaux creux avec façades percées, fenêtres latérales et arrière, vitrages en retrait, terrasse et garde-corps vitré, portails à joints, jardinières, toiture et ventilation. Variations explicites de largeur, retraits, hauteur, portiques, pergolas, teintes de façade, clôtures et portails. Le jardin est repris de la villa tropicale précédente : meshes de troncs, rachis, folioles et grandes feuilles, puis ajustement affine cohérent entre les groupes. Aucun bâtiment n'est un panneau portant l'image entière.

Il s'agit d'interprétations architecturales paramétriques de chaque vignette, pas de scans ni de reconstructions exactes. La disposition du jardin est partagée et ne reproduit pas plante par plante les 50 références. Les matériaux de façade sont recomposés ; les textures de verre, haies et plantes proviennent de la villa précédente. Les vitrages photographiques sont opaques, sans pièces habitables complètes. Les dimensions et élévations invisibles sont estimées.

Sorties : assets/image_models_20261027/villas_catalogue_v2/ (50 références, fichiers blend/GLB, informations, trois rendus par villa, galerie HTML et planche). Fichiers à importer manuellement : assets/godot/villas_catalogue_v2/villa_01.glb à villa_50.glb ; archive ZIP voisine. Pas d'écriture dans le projet Godot externe.

Validation : réimport de chaque GLB, test de rayon dans le percement de la baie RDC, textures intégrées sans extension obligatoire, 50 empreintes SHA256 différentes, empreinte de chaque copie livrée identique au modèle contrôlé. Les rendus montrent les GLB effectivement livrés. Pas de plafond de 10 Mo selon la préférence utilisateur.
