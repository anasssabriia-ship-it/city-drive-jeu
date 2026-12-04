# Café contemporain

Reconstruction depuis la planche fournie le 3 novembre 2026. Les fichiers sont dans `assets/custom_buildings/contemporary_coffee_shop/`.

GLB autonome avec textures intégrées et fichier Blender éditable. Corps architectural : environ 28 × 9,6 m, parapet du bâtiment principal à 5,8 m ; plantations, escalier et équipement de toiture dépassent cette emprise. Unités métriques, axe vertical Y dans le GLB, Z dans Blender. Façade vers +Z dans le GLB, -Y dans Blender.

Quatre ouvertures hautes, stores noirs en volume, enseignes, intérieur meublé, extension vitrée avec pergola et portail olive, escalier en pierre, garde-corps, jardinières, arbustes à feuilles individuelles, plantes pointues et fleurs, verrière bombée, climatiseurs, échelle et détails arrière.

La géométrie est interprétée depuis les vues de la planche. Les faces cachées et le mobilier sont estimés. Les normal maps proviennent du béton déjà présent dans le projet. Ce modèle n'est pas extrait de GTA ; les chiffres de polygones, textures 4K et LOD indiqués sur l'image ne décrivent pas cette livraison. Statistiques réelles dans `model_info.json`. Aucun placement dans la carte ni test de performance en jeu effectué.

Reconstruction depuis la racine :

```sh
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/contemporary_coffee_shop/build.py
./blender-5.0.0-linux-x64/blender -b -t 8 --python tools/contemporary_coffee_shop/render.py
```

Les quatre PNG sont rendus depuis le GLB réimporté. `validation.json` contient les vérifications de géométrie, transparence et intégration des textures, ainsi que l'empreinte du GLB.
