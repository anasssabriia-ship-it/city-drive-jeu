# Corrections Ain Diab — Mégarama → Val d’Anfa

Revue du 8 novembre 2026 sur les 1 418 m de chaussée personnalisée, plus son
raccord au rond-point du Mégarama.

Corrections enregistrées dans les générateurs et les modèles du jeu :

- Fermeture du défaut de 71 cm entre les deux morceaux du trottoir au Mégarama.
- Découpe régulière des pointillés et continuité de leur phase entre les fichiers.
- Lignes des voies maintenues dans l’axe aux débouchés des rues latérales.
- Correction du bord intérieur replié dans le virage de Val d’Anfa, sur les
  stations 1380–1405 : suppression des surfaces superposées et triangles noirs.
  L’axe de la route et les extrémités du raccord sont conservés.
- Épaisseur constante des murs aux angles, correction de leurs bouchons et
  fermeture d’une couture de 50 cm appartenant au même tracé d’origine.
  Les coupures d’origine aux bâtiments et aux accès sont conservées.

Les huit GLB `assets/corniche_elargie/route_*.glb` et `mur_*.glb`, leurs copies
KTX2 et les empreintes de l’index du jeu ont été actualisés. `zone.json` suit
le nouveau contour de la chaussée. Le mobilier reste généré par le même plan.

## Vérifications

`validation.json` contrôle les fichiers exportés : coordonnées finies, triangles
non dégénérés, marquages dans la chaussée, absence de sommet de mur dans la
chaussée, identité de géométrie GLB/KTX2 et empreintes des fichiers chargés.
Les six tests de `tests/ain_diab_geometry_test.py` couvrent les raccords, les
pointillés, les accès, les angles et les bords du virage.

Les images `before-*.png` et `after-*.png` sont des rendus Blender des routes et
murs isolés, sans les autres bâtiments du quartier. Les changements ont été
inspectés sur ces rendus. La vérification dans Electron reste à faire : son
lancement est bloqué par le sandbox de l’environnement de travail.

Sauvegarde avant modification : `render-backups/ain_diab_review_20261108`.

## Reconstruire depuis le dossier du jeu

```sh
python3 tests/ain_diab_geometry_test.py
./blender-5.0.0-linux-x64/blender -b --python tools/corniche_elargie/build_route.py
./blender-5.0.0-linux-x64/blender -b --python tools/corniche_elargie/build_mur.py
python3 tools/ain_diab_review/update_compressed.py
python3 tools/ain_diab_review/validate.py
./blender-5.0.0-linux-x64/blender -b --python tools/ain_diab_review/render.py
```
