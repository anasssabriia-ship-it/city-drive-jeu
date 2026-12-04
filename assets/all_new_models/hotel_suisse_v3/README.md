# Pipeline Hotel Suisse V3

Snapshot autonome de la pipeline de reconstruction V2.3, sauvegardé comme V3 le 26 octobre 2026. Les scripts V3 sont dans `tools/hotel_suisse_v3/`; ils ne modifient pas la pipeline V2.3.

## Relancer la génération

Depuis la racine du dépôt :

```sh
tools/run_hotel_suisse_v3.sh
```

Le script prépare la calibration et les textures locales, construit le bâtiment avec Blender, réimporte le GLB pour vérifier les ouvertures et les textures, produit les rendus de contrôle et crée la comparaison avec l’image de référence. Blender doit être dans le `PATH`, dans `blender-5.0.0-linux-x64/`, ou défini par `BUILDINGS_V2_BLENDER`.

Les résultats sont écrits dans `assets/image_models_20261026/hotel_suisse_v3/`. Le GLB Godot est `hotel_suisse/hotel_suisse_3d_v3.glb`. La comparaison est `comparaison_reference_v3.png`.

## Contenu

- `hotel_suisse/`: GLB, fichier Blender, image source, calibration, textures, vues de contrôle et `validation.json`.
- `comparaison_reference_v3.png`: image source et rendu du GLB côte à côte.
- `superposition_controle_v3.png`: superposition pour contrôler l’alignement.

## Résultat enregistré

Le GLB a été généré et validé lors de la sauvegarde de la V3. Il contient les textures, passe les contrôles de loggia ouverte et de mur en retrait, et reste sous 10 Mo. La calibration caméra affiche une erreur RMS d’environ 10,56 px sur l’image de référence de 2048 px de large.

La référence ne fournit qu’une seule vue : profondeurs, façades cachées et détails hors champ restent des estimations. Les scripts reprennent la source canonique `tools/reality/sources/models8/hotel_suisse.jpeg` et la texture de relief `assets/textures/pbr/concrete034_n.jpg`, ainsi que le palmier existant `assets/plants/palm_tree_tall.glb`.
