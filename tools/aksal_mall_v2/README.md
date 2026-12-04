# Aksal Mall V2

Commande complète : `tools/run_aksal_mall_v2.sh`.

Reconstruction avec la bibliothèque architecturale V2 à partir de la planche `Complexe commercial Aksal Mall.png`. Les grands volumes sont reconstruits : coque rectangulaire, façade elliptique rouge et blanche, atriums à fenêtres en retrait, deux verrières bombées et leur ossature, ellipsoïde métallique à panneaux et oculus, tour indépendante à section variable, enseignes, acrotères et équipements de toiture. La façade centrale porte deux pentagrammes en géométrie.

Les vues aérienne et arrière guident le plan et les volumes techniques. La distribution exacte des gaines et machines reste estimée ; les équipements répétés ne sont pas une copie de chaque appareil de la planche. Dimensions et petits détails d'enseignes sont également approximatifs. Les verrières et vitrages sont opaques, sans intérieur complet. Les textures des atriums et portes proviennent de la référence, les grands matériaux neutres utilisent une teinte et un grain discret. Pas de rue ni de véhicules.

Le rendu réimporte le GLB, vérifie les ouvertures, les géométries courbes, les textures intégrées et le poids, puis produit cinq vues. `AKSAL_VIEW=facade` permet de ne rendre qu'une vue (facade, avant, hauteur, arriere, geometrie).

Fichiers dans `assets/image_models_20261027/buildings_3d_v2/aksal_mall/`. Copie Godot : `assets/godot/aksal_mall_v2.glb`. Projet Godot externe non modifié.
