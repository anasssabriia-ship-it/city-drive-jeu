# anfa_place — révision de façade V2.3

Seize travées de largeur variable sur la façade panoramique : ouverture réelle, trumeaux/ailettes, photos propres par vitrage sur deux niveaux.

Annotations sauvegardées dans annotations.json et facade_annotations.json ; schéma de contrôle releve_ouvertures.jpg. Reproduire avec python3 tools/all_new_models_v23/run_job.py --key anfa_place --force. Les étapes modifient exclusivement assets/all_new_models_v23/anfa_place.

La géométrie des baies et les textures locales sont recalées depuis la référence ; les autres parties du modèle procédural sont conservées, avec les volumes et accessoires déjà présents. Dimensions et faces cachées restent estimées. Vitrages opaques photographiques sans intérieur complet ; il ne s’agit pas d’une reproduction exacte. GLB réimporté dans Blender et testé par rayons, textures intégrées sans extension obligatoire. Import Godot non testé.
