# Villa tropicale moderne V2

Commande : `tools/run_villa_tropicale_v2.sh`.

Reconstruction architecturale V2 à partir du collage fourni. Volume principal en pierre grise horizontale avec une baie panoramique réellement percée et son vitrage en retrait ; ailes blanches, toit plat et petites ventilations, mur de clôture, portail à joints horizontaux et poignées, marches et appliques. La pierre, la baie et la haie utilisent des découpes locales de la référence.

La végétation est en géométrie : troncs annelés avec UV d'écorce, rachis courbes, folioles individuelles pliées des palmiers, palmes en éventail plissées, grandes feuilles courbes de Strelitzia/bananier, agaves, haies volumétriques et herbes basses. Les haies ajoutent une texture locale de feuillage sur leur volume. Aucun arbre n'est un panneau photographique découpé.

Le plan arrière, les cotes et l'implantation précise des plantes sont estimés à partir des vues. Les vitrages restent opaques avec reflets/intérieurs photographiques ; pas d'intérieur habitable complet. Le rendu supplémentaire `batiment.png` masque les plantes uniquement pour inspecter la construction ; le GLB livré comprend tout le jardin. Les groupes de végétation restent séparés des murs pour faciliter leur sélection dans Godot.

Sorties : `assets/image_models_20261027/buildings_3d_v2/villa_tropicale/`. Copie Godot : `assets/godot/villa_tropicale_v2.glb`. Réimport et contrôles des percements, feuillages géométriques et portail ; six rendus. Pas de limite stricte de 10 Mo, priorité aux détails. Projet Godot externe non modifié.
