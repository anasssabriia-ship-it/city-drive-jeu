# Bellevue — première application du lot V2.3

Préparer avec prepare.py puis lancer Blender sur build.py et render.py. Les sorties vont dans assets/all_new_models_v23/hotel_bellevue, jamais dans le dossier source.

facade_annotations.json conserve quatre quadrilatères de référence et les intervalles non uniformes relevés dans les bandes rectifiées. Les murs sont réellement percés par baie : les parties entre fenêtres redeviennent de la maçonnerie, au lieu d'une bande vitrée continue sur laquelle des piliers sont simplement superposés. Chaque vitre reçoit sa découpe dédiée et les mosaïques sont recalées. Les autres détails architecturaux de la V2 sont conservés. Mesures approximatives sur image, cotes et faces cachées toujours estimées ; vitrage opaque photographique. Pas de revendication de reconstruction exacte ou de résultat validé dans Godot.

Validation : réimport du GLB, rayon dans la baie, rayon sur le nouveau trumeau et sur un mur plein, textures intégrées sans extension obligatoire. Les autres éléments du lot ne sont pas déclarés convertis par ce script.
