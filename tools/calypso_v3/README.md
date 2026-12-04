# Calypso — affinage V3 du GLB V2

Lancer depuis le dépôt : `tools/run_calypso_v3.sh` (Python avec Pillow, NumPy, OpenCV et SciPy ; Blender dans PATH).

`prepare.py` copie la référence et rectifie séparément les zones de texture. `build.py` importe le GLB V2, conserve les volumes et ouvertures, remplace les fresques et affine les marquises, enseignes et commerces. `render.py` réimporte le GLB exporté et produit deux vues texturées et une vue grise de contrôle de la géométrie avec Cycles CPU.

Sortie pour Godot : `assets/godot/calypso_affine_v3.glb`. Textures embarquées, aucune dépendance Draco. Le script préserve le GLB V2 original et ne modifie pas la carte Godot.

La caméra est ajustée approximativement : la référence est une image stylisée, ses perspectives ne se superposent pas parfaitement à la géométrie conservée. Les côtés masqués et les commerces sont estimés. Les fresques portent encore l'éclairage de la photographie ; les vitrages sont opaques, sans intérieur détaillé. Les textures générées par bruit discret servent uniquement aux matériaux neutres ; les fresques et panneaux proviennent de la référence. Aucun générateur d'images n'intervient.
