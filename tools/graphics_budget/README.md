# Améliorations de surfaces à faible coût — 9 novembre 2026

Les quatre fichiers de rendu modifiés sont `src/main.js`, `src/retexture.js`, `src/surfaceFx.js`, `src/landmarkLook.js`. Leurs versions précédentes sont sauvegardées dans `render-backups/graphics_budget_20261109/src/`.

La palette de base et les réglages d'éclairage restent identiques. Les règles de marquages et bordures activent un détail neutre en coordonnées mondiales. Les réparations d'asphalte partagent la grille existante des plaques d'égout. Grain, petites marques et joints s'atténuent selon la taille du pixel. La distance ne supprime pas les instructions du shader : elle évite le scintillement. Aucun gain FPS n'est revendiqué.

Le rendu du jeu ne charge aucune nouvelle texture et ne reçoit aucun nouveau triangle ou appel de dessin. Les calculs par fragment augmentent légèrement. Les matériaux métalliques respectent les paramètres existants au lieu de forcer le métal peint à briller ; les vitrages ordinaires restent diélectriques, les masques métalliques existants sont conservés.

## Vérification

```sh
node --test tests/subtle-wear.test.mjs tests/asphalt-continuity.test.mjs tests/urban-surfaces.test.mjs tests/paving-detail.test.mjs tests/landmark-materials.test.mjs
node tools/graphics_budget/review.mjs
LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libstdc++.so.6 LIBGL_DRIVERS_PATH=/usr/lib/x86_64-linux-gnu/dri /usr/bin/python3 tools/graphics_budget/render.py
```

Le diagnostic réutilise les fonctions de compilation GLES de `render-backups/asphalt_20261029/verify_gles.py` et l'enveloppe de matériau simplifiée de `tools/validate_urban_surfaces.mjs`. Il compile et lie les hooks réels sur une petite route synthétique, puis capture les états sec/pluie avant/après. Éclairage simplifié : ni la scène complète, ni les cartes de normales/ORM, ni le post-traitement Three.js ne sont affichés. `render-validation.json` décrit ce périmètre. Les captures ne mesurent pas les FPS d'Electron.

Les tests couvrent notamment les couleurs de base, le nombre de matériaux, les positions du maillage, les propriétés opaques et les variantes du cache de shaders. L'essai de lancement Chrome a échoué sur la restriction système des sockets ; Electron et le rendu complet restent à contrôler dans le jeu.
