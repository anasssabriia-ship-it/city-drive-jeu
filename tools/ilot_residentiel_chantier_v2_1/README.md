# Îlot résidentiel — V2.1 guidée par la référence

Lancer `tools/run_ilot_residentiel_chantier_v2_1.sh`. Évolution générale décrite dans `tools/PIPELINE_V2_FIDELITE.md`. La V2 d'origine reste conservée sous son ancien nom.

La façade visible est reconstruite depuis 94 rectangles relevés manuellement sur l'image 2048 × 1143, stockés dans facade_annotations.json et visibles sur releve_ouvertures.jpg. Couronnements, fenêtres et volets suivent ce repère ; chaque baie reçoit sa propre texture locale de rideau/verre. Les façades visibles n'utilisent plus une répartition aléatoire des volets ou une grille uniforme de fenêtres.

Loggias du bloc blanc réellement reculées, petits balcons du bloc gauche et garde-corps du bloc droit disposés par rangée. Les anciennes bordures de fenêtre répétées sont remplacées par des panneaux saillants plus larges et asymétriques. Hauteurs des bâtiments et baies arrondies recalées. Correction de faces coplanaires entre murs et acrotères qui provoquaient des bandes sombres. Conservation de l'ossature 3D ouverte, des équipements du chantier et des commerces de la V2.

Le module réutilisable v2_reference_facade.py convertit les coordonnées et valide les annotations. Un rendu frontal orthographique est aligné sur le repère de la référence. compare_previous.py rend l'ancien GLB dans ce même cadrage ; finish.py assemble la comparaison référence / ancienne V2 / V2.1. Les cinq nouveaux rendus correspondent au nouveau GLB ; le rendu de l'ancienne version est explicitement séparé.

Sorties : assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier_v2_1/. Copie : assets/godot/ilot_residentiel_chantier_v2_1.glb. Ancien GLB préservé. Textures intégrées, percements et structure vérifiés après réimport Blender. Import Godot non testé.

Limites : relevé manuel approximatif ; une transformation globale ne supprime pas entièrement la perspective de la photo. Profondeur, arrière, silhouettes et accessoires non lisibles restent estimés. Vitrages photographiques opaques, sans intérieur complet. Les crops ne gagnent pas de détail par agrandissement. L'amélioration est évaluée visuellement, pas par un score numérique de fidélité.
