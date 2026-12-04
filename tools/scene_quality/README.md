# Qualité de la scène de départ — 9 novembre 2026

Référence : les deux images fournies par l'utilisateur (avenue vers la mosquée et capture du jeu). Cette passe vise les défauts visibles dans cette scène, sans changer le soleil, l'exposition, l'étalonnage ni les couleurs de base.

## Changements

### 1. Débordement noir des atlas du café et de l'immeuble marocain

Les atlas contenaient de nombreux petits îlots UV séparés par du noir. Lors de leur réduction, ce noir contaminait leurs couleurs. `pad_atlases.py` rasterise les UV des triangles, protège leur zone et une marge de deux pixels, puis prolonge les couleurs des bords dans une marge inutilisée de 24 pixels. Les pixels protégés restent exactement identiques avant encodage PNG sans perte ; les normales sont traitées séparément. L'enseigne conserve aussi son alpha d'origine.

Fichiers : `assets/godot/angle_cafe_light.glb` et `assets/godot/marocain_light.glb`. Tous les buffers de géométrie, UV, normales, matériaux et transformations sont identiques aux originaux. Les variantes KTX2 ont été régénérées ; les index et empreintes des sources/LOD ont été actualisés. Les LOD de bâtiments empruntent les matériaux du modèle proche, donc leurs géométries n'ont pas besoin d'être reconstruites.

Les dimensions et le nombre de textures du café et de l'immeuble restent identiques. Les deux GLB compressés totalisent environ 2,14 Mo de plus sur disque ; leurs dimensions de textures et donc leur budget de texels GPU ne changent pas. `asset-validation.json` décrit le contrôle des buffers et des registres. `atlas-padding-report.json` mesure un diagnostic de réduction RGB des atlas, et non la luminosité/FPS d'Electron.

Limite : les ombres déjà peintes à l'intérieur des zones UV, notamment sous la terrasse du café, restent présentes. Cette correction empêche le débordement des marges noires ; elle ne reconstruit pas les meubles ni les visages du scan.

### 2. Palmiers, agaves et feuillage

Les palmiers du kit de terre-plein sont remplacés visuellement par le modèle existant `palmier_canaries_grand.glb`, plus détaillé, avec écorce et palmes texturées. Il est normalisé aux hauteurs et positions d'origine ; les collisions existantes sont conservées. Tous les types de palmiers partagent les mêmes trois niveaux de détail, avec une marge de transition autour de 42 et 130 m. Les pièces sont regroupées par matériau et niveau, et les niveaux vides ne sont pas dessinés. Les ombres du palmier détaillé sont limitées au premier niveau.

`naturalMaterials.js` traite la végétation comme un matériau non métallique, conserve ses couleurs/cartes et protège sa rugosité minimale. Les feuilles disposent d'une légère diffusion enveloppante (0,18) dans leur réponse au soleil, sans émission lumineuse ni changement des lumières de la scène. Les reflets spéculaires gardent leur formule d'origine. Les cartes transparentes restent découpées avec écriture de profondeur, y compris sur un matériau non éclairé. Le bois n'utilise pas cette diffusion de feuille.

### 3. Herbe courte sur les terre-pleins

`GrassField` ne recevait que les points des pelouses des tuiles : la bande centrale de cette avenue restait plate. Les surfaces de pelouse du terre-plein fournissent désormais aussi des points. Elles utilisent le pool de touffes existant, la même capacité et la même portée de 16 m. Les touffes des terre-pleins sont plus courtes (facteur 0,45). Les points de terrain déjà recouverts par la pelouse surélevée sont écartés. Aucun nouveau lot de dessin n'est ajouté pour l'herbe ; le nombre de touffes effectivement visibles peut augmenter là où il en manquait.

### 4. Détails de façade autour du joueur

La passe précédente réservait le budget aux premiers murs d'une tuile de 1 km, même loin du joueur. Le chemin de chargement du jeu utilise maintenant `NearbyFacadeDetails`. Il conserve des matrices candidates compactes et réattribue ses huit lots de dessin et ses 192 ouvertures au voisinage du joueur (105 m), après un déplacement d'au moins 6 m. Les faces tournées à l'opposé et les tuiles lointaines sont écartées. Les buffers d'instances et modèles sont réutilisés ; aucun maillage n'est reconstruit pendant ces déplacements.

Le planificateur conserve au maximum 8 192 candidats photographiques et 8 192 procéduraux par tuile. Les données CPU sont comptabilisées par le gestionnaire de ressources. Sur les trois tuiles contrôlées avec les règles de matériaux du jeu, il conserve 340 à 8 398 candidats (23 à 571 Ko de matrices). Les sélections mesurées coûtent environ 0,04 à 2,7 ms dans ce diagnostic CPU ; la préparation initiale est répartie en tranches coopératives. Les découpes par monuments/masques et le rendu complet du jeu ne sont pas reproduits par cet audit. Le plafond de candidats peut encore limiter la couverture d'une tuile particulièrement dense.

### 5. Voiture procédurale de secours

Le vitrage de la voiture procédurale utilisait une métallicité de 0,9. Il est maintenant diélectrique, avec sa couleur, sa rugosité et son environnement existants. Cela conserve des reflets de verre au lieu de teinter les reflets comme du métal noir. Aucun modèle ou paramètre de conduite n'a été changé.

## Vérification

```sh
node --test tests/scene-quality.test.mjs tests/vegetation-sampling.test.mjs tests/landmark-materials.test.mjs tests/graphics-deep.test.mjs tests/streaming-cache.test.mjs tests/tile-vegetation-handoff.test.mjs tests/facade-relief.test.mjs tests/architectural-props.test.mjs tests/urban-surfaces.test.mjs
node tools/scene_quality/audit_details.mjs
python tools/scene_quality/validate_assets.py
node tools/scene_quality/shader_check.mjs
LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libstdc++.so.6 LIBGL_DRIVERS_PATH=/usr/lib/x86_64-linux-gnu/dri /usr/bin/python3 tools/scene_quality/compile.py
```

Les neuf suites ciblées passent. Le nouveau calcul de feuille est compilé et lié en GLES dans une enveloppe simplifiée, pas dans le moteur Three.js complet. Le test des matériaux a été adapté pour distinguer les scans inchangés et la végétation désormais traitée explicitement.

## Reproduction des assets et aperçus

```sh
python tools/scene_quality/pad_atlases.py --apply
python tools/scene_quality/refresh_compressed.py
./blender-5.0.0-linux-x64/blender -b -t 8 --python tools/scene_quality/render.py
```

Les fichiers originaux, variantes compressées, registres et sources sont sauvegardés dans `render-backups/scene_quality_20261109/`. Les rendus de palmiers et du café sont des contrôles isolés Blender avec les vrais modèles. Ils ne sont pas des captures du jeu et ne reproduisent pas exactement le shader de feuille ni le post-traitement Electron. Les performances FPS et la scène complète restent à vérifier dans Electron. L'image de référence demeure une direction artistique, pas un niveau de fidélité déjà atteint par tous les assets.
