# Refinement des trois versions terminées par Claude — 11 novembre 2026

Les GLB terminés par Claude sont les sources. Cette passe les réimporte pour conserver leur géométrie et retoucher les parties identifiées à l’inspection. Les scripts et sorties d’origine ne sont pas remplacés.

`common_base.py` est une copie figée des helpers de Claude, avec la même profondeur de chemin et les mêmes sorties par défaut. Les trois GLB et les textures de préparation proviennent des sauvegardes.

Sources figées : `render-backups/trois_batiments_refinement_20261111/before/`, avec empreintes dans `sources.json`. Sorties : `assets/models_touche_claude/<clé>_refine/`. Trois clés : `hotel_balcons_reference`, `go_deep_chantier`, `immeuble_courbe_contemporain`.

Depuis la racine du dépôt, avec Blender 5 et Python/Pillow/NumPy :

```sh
python3 tools/touche_claude/trois_planches_refinement_20261111/prepare.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/trois_planches_refinement_20261111/refine.py -- hotel_balcons_reference go_deep_chantier immeuble_courbe_contemporain
for key in hotel_balcons_reference go_deep_chantier immeuble_courbe_contemporain; do
  blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/trois_planches_refinement_20261111/render.py -- "$key"
  blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/trois_planches_refinement_20261111/render.py -- "$key" --before --quick
done
python3 tools/touche_claude/trois_planches_refinement_20261111/finish.py
```

Une seule instance Blender à la fois, quatre threads. Les caméras utilisent l’union des bounds avant/après pour obtenir exactement le même cadrage des deux versions. Cycles CPU, 20 échantillons, éclairage commun. `--quick` produit la perspective et le détail ; sans ce paramètre, sept vues. Le GLB est toujours réimporté, jamais rendu directement depuis la scène de fabrication.

Contrôles : rayons dans les ouvertures, textures embarquées et conservées, dimensions après réimport, coordonnées finies, aucune extension glTF obligatoire, alpha MASK des garde-corps, SHA-256 des sources toujours identiques, puis correspondance des caméras, triangles et UV des primitives texturées dans `finish.py`.

Attention Blender 5 : ne pas rappeler `image.pack()` sur une image déjà embarquée lors de l’import GLB. Cela peut vider ses pixels et supprimer la texture à la réexportation. Le script teste `packed_file` et la validation détecte une perte de texture sur les matériaux d’origine.

Les rapports et comparaisons sont dans `comparaisons/trois_batiments_refinement_20261111/`. Les premières passes restent dans `iterations/`. Les `.blend` contiennent les textures ; les GLB sont autonomes. Les textures neuves proviennent de la référence fournie ou du script local : aucune texture générée à distance.

Cette passe n’ajoute ni placement dans la ville, ni LOD, ni nouveau comportement de collision.
