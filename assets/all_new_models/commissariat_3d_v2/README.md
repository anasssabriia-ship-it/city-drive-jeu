# Commissariat — reconstruction 3D V2

Le fichier à utiliser est **commissariat_3d_v2.glb** dans ce dossier.
Cette version reconstruit le bâtiment avec des murs épais et percés, un porche
profond de 1,4 m, des vitrages, des barreaux, deux portes et quatre caméras.
La toiture arrière est une voûte en tôle avec charpente et tympans vitrés.
Les murs ne portent aucune photographie de façade. Les enseignes, les petites
textures de pierre et l'asphalte sont les seuls matériaux issus d'images.

## Essai dans Godot

Un petit projet autonome est disponible dans `godot_test/project.godot`.
L'importer dans le gestionnaire de projets Godot, puis lancer avec F6 ou F5.
Depuis la racine du dépôt, on peut aussi exécuter :

```sh
./tools/test_commissariat_v2.sh
```

- Glisser avec le bouton gauche : tourner autour du bâtiment.
- Molette : zoomer.
- 1 : façade ; 2 : hauteur ; 3 : arrière ; 4 : détails.
- M : afficher la géométrie avec un matériau gris uniforme.

Pour le projet `~/mygame`, copier `commissariat_3d_v2.glb` dans `models9`,
puis instancier ce nouveau fichier. Les anciennes versions portent d'autres noms.

## Dimensions et limites

Dimensions estimées depuis une seule image : bâtiment de 12 × 8,4 m,
toiture culminant à environ 4,66 m et hampe à 8,79 m.
L'origine est le coin avant gauche au niveau du sol. Le GLB est exporté avec Y
vertical pour Godot. Le parvis est horizontal et le bâtiment dispose d'un plancher.
Les façades invisibles sur la référence sont des reconstructions simples.
Le GLB est un modèle visuel ; aucun volume de collision dédié n'est fourni.

## Reproduction et contrôle

Depuis la racine du dépôt :

```sh
python3 tools/prep_commissariat_3d_v2.py
./blender-5.0.0-linux-x64/blender -b --python tools/build_commissariat_3d_v2.py
./blender-5.0.0-linux-x64/blender -b --python tools/render_commissariat_3d_v2.py
```

Les rendus `facade.png`, `hauteur.png`, `arriere.png`, `details.png` et
`geometrie.png` sont produits en réimportant le GLB exporté.
`geometry_checks.json` vérifie les trous des murs par lancer de rayons, la
présence des quatre caméras et l'absence des anciennes images de façade.
`model_info.json` donne les dimensions estimées et le nombre de triangles.
Le fichier `.blend` contient la géométrie source organisée par partie du bâtiment.

