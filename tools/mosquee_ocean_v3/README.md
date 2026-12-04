# Mosquée océan V3

Pipeline pour la référence frontale `Mosquée majestueuse au bord de l’océan.png`.
Sorties dans `assets/image_models_20261030/mosquee_ocean_v3/`, copie livrée
dans `assets/godot/mosquee_ocean_v3.glb`. Le modèle existant reste en place.

Ordre : `silhouette.json` et source conservée → textures/relevés → masse grise
et relecture → façades à ouvertures individuelles → comparaison et autres
vues → contrôle du GLB réimporté → copie livrée, empreinte vérifiée.

```bash
bash tools/mosquee_ocean_v3/run.sh
```

La silhouette et la référence sont conservées dans le dossier de sortie.
Lors d'une nouvelle variante, revoir le rendu gris avant de valider les
façades. La géométrie utilise `tools/silhouette_kit.py` et des fonctions
analytiques figées de l'ancien constructeur de Hassan II dans
`geometry_helpers.py` ; l'ancienne scène, ses mesures et son atlas ne sont
pas exécutés/réutilisés. La source de chaque texture est la nouvelle image.

Étapes séparées pour inspecter la silhouette avant les façades :

```bash
python3 tools/mosquee_ocean_v3/prepare.py
./blender-5.0.0-linux-x64/blender -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/build.py -- silhouette
./blender-5.0.0-linux-x64/blender -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/render.py -- silhouette
./blender-5.0.0-linux-x64/blender -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/build.py -- final
./blender-5.0.0-linux-x64/blender -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/render.py -- final
./blender-5.0.0-linux-x64/blender -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/render.py -- context
./blender-5.0.0-linux-x64/blender -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/validate.py
python3 tools/mosquee_ocean_v3/finish.py
```

`prepare.py` et `finish.py` utilisent Pillow, NumPy et SciPy disponibles dans
l'environnement Python du dépôt ; les autres scripts utilisent Blender.
L'eau et le ciel de l'aperçu sont du contexte de rendu ; ils ne sont pas
inclus dans le GLB. Aucun nouveau modèle image/IA ni service payant utilisé.

Les limites de la reconstruction et les dimensions estimées figurent dans
le `NOTES.md` du dossier de sortie. Comparaison et relecture visuelle avant
une éventuelle intégration en carte : la nouvelle emprise est plus large.
