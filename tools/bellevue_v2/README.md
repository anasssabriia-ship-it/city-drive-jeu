# Hôtel Bellevue V2

Commande : `tools/run_bellevue_v2.sh`.

Construction avec `tools/building_3d_common.py`, la bibliothèque architecturale V2. La préparation rectifie séparément les vitrages et les enseignes depuis la référence. Les façades sont percées, les fenêtres placées en retrait, les cadres, stores, porche, panneaux, drapeaux et clôture sont en géométrie. Échelle, arrière et toiture estimés depuis une seule vue ; les drapeaux sont simplifiés et les images gardent leurs ombres et rideaux d'origine. Aucun intérieur de chambre n'est reconstruit.

Sortie : `assets/godot/hotel_bellevue_v2.glb`. Le rendu V2 réimporte le GLB pour vérifier les ouvertures, les textures embarquées et produire cinq vues.
