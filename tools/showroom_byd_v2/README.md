# Showroom BYD V2

Commande : `tools/run_showroom_byd_v2.sh`.

Reconstruction avec la bibliothèque architecturale V2 depuis la planche `Planche architecturale d’un showroom BYD moderne.png`. La grande vue en perspective sert à rectifier séparément les textures des vitrages de face et de côté. Les élévations guident les proportions. Le logo est redressé depuis la grande vue, tracé puis extrudé sur les enseignes. Façades percées, vitrages en retrait, cadres, bandeaux, joints de panneaux, portes/poignées, caisson haut, colonnes et équipements du toit en géométrie.

Les voitures et détails intérieurs visibles dans les vitrages sont photographiques : les vitrages sont opaques, sans showroom intérieur complet. Les dimensions et les raccords sont estimés depuis la planche. L'arrière reprend le bardage plein et les portes techniques. Le rendu réimporte le GLB, vérifie les ouvertures, logos géométriques et textures intégrées, puis produit cinq vues.

Sorties : `assets/image_models_20261027/buildings_3d_v2/showroom_byd/`. GLB Godot : `assets/godot/showroom_byd_v2.glb`. Aucun changement de la carte Godot externe.
