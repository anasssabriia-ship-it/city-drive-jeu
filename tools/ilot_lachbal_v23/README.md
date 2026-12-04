# ilot_commercial_lachbal — révision de façade V2.3

Trois baies hautes de face de largeur mesurée, plus trois découpes latérales propres ; source distincte à chaque verre.

Annotations sauvegardées dans annotations.json et facade_annotations.json ; schéma de contrôle releve_ouvertures.jpg. Reproduire avec python3 tools/all_new_models_v23/run_job.py --key ilot_commercial_lachbal --force. Les étapes modifient exclusivement assets/all_new_models_v23/ilot_commercial_lachbal.

La géométrie des baies et les textures locales sont recalées depuis la référence ; les autres parties du modèle procédural sont conservées, avec les volumes et accessoires déjà présents. Dimensions et faces cachées restent estimées. Vitrages opaques photographiques sans intérieur complet ; il ne s’agit pas d’une reproduction exacte. GLB réimporté dans Blender et testé par rayons, textures intégrées sans extension obligatoire. Import Godot non testé.
