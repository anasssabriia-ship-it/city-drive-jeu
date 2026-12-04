# Café Vespucci Beach

Reconstruction 3D depuis la planche architecturale fournie le 3 novembre 2026.

Livraison : `assets/custom_buildings/vespucci_beach_cafe/`.

- `vespucci_beach_cafe_3d_v2.glb` : modèle autonome, textures embarquées, axe vertical Y, unités métriques.
- `vespucci_beach_cafe_3d_v2.blend` : source Blender, axe vertical Z.
- `perspective.png`, `facade.png`, `toiture.png`, `arriere.png` : rendus du GLB réimporté.
- `model_info.json`, `validation.json` : géométrie, dimensions, vérifications et empreinte du fichier.

Emprise du bâtiment : 38 × 7,2 m. Parapet : 3,6 m. Socle : 39,5 × 10 m. Les climatiseurs dépassent le parapet. Origine horizontale au centre de la façade ; sol à zéro. Façade vers -Y dans Blender, +Z dans le GLB.

Sept baies de service ouvertes, stores bleus et bras métalliques, poteaux inclinés, vitrines transparentes avec plateaux, comptoirs, étagères, tasses, machines à café, réfrigérateur, enseigne et menu en géométrie, toiture avec climatiseurs et grilles, porte et installations techniques latérales. Les reliefs de surface utilisent la normal map béton déjà présente dans le projet.

Les proportions sont guidées par les cotes de la planche ; le mobilier, les détails fins et les faces peu visibles sont interprétés. Le modèle n'est pas un asset extrait de GTA. Il n'a pas encore été placé dans la carte du jeu, aucun emplacement n'ayant été demandé. Validation par réimport Blender ; comportement et coût en jeu non mesurés.

Reconstruction depuis la racine du projet :

```sh
./blender-5.0.0-linux-x64/blender -b -t 6 --python tools/vespucci_beach_cafe/build.py
./blender-5.0.0-linux-x64/blender -b -t 8 --python tools/vespucci_beach_cafe/render.py
```
