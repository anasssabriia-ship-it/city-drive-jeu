# Hôtel Club Val d'Anfa V2

Commande : `tools/run_val_anfa_v2.sh`.

Reconstruction avec la bibliothèque architecturale V2 depuis la planche fournie. Trois niveaux de chambres au-dessus du rez-de-chaussée : baies rectangulaires à brise-soleil en façade, fenêtres latérales/arrière en arc avec véritables écoinçons et vitrages en retrait, claustras étoilés ajourés en géométrie, entrée profonde, lettres verticales extrudées, panneaux et charpentes sur le toit, équipements et bordures.

Les enseignes utilisent des textures rectifiées de la référence ; leur texte, y compris les inscriptions arabes, reste celui de l'image fournie. Les claustras sont une interprétation géométrique simplifiée des motifs fins de la référence ; la version détaillée dépasse 10 Mo, ce que l'utilisateur a accepté. `VAL_ANFA_CLAUSTRA_CELL=.95` permet de produire une version allégée. Les vitrages sont opaques et photographiques ; les chambres ne sont pas reconstruites. Échelle, parties masquées et équipement de toiture estimés.

Le rendu réimporte le GLB et vérifie notamment la baie frontale, l'ouverture réelle d'un arc et la présence de pierre dans son coin supérieur. Sorties : `assets/image_models_20261027/buildings_3d_v2/hotel_val_anfa/`, copie Godot `assets/godot/hotel_val_anfa_v2.glb`. Projet Godot externe non modifié.
