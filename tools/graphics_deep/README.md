# Passe approfondie — 9 novembre 2026

## Problèmes trouvés et changements

1. La précédente passe ne donnait du volume qu'aux façades générées. Six photographies réellement utilisées par `CASABLANCA_LOOK` ont maintenant des ouvertures repérées : `g_vitrines`, `g_rideaux`, `g_volets_bleus`, `mixte_rose`, `cafe_beige`, `t_moderne`. Au total, 29 rectangles ont été vérifiés visuellement. Les encadrements sont extrudés autour de ces zones. La photo originale est projetée continûment sur leurs surfaces ; les images sources et leurs couleurs ne sont pas réécrites. Les fenêtres coupées par le bord des images sont omises. Ce ne sont pas des percements de maillage ni des pièces aménagées.
2. Les nouveaux détails photographiques sont regroupés par matériau et cellule, plutôt que dessinés ouverture par ouverture. Dans les échantillons, deux vitrines, quatre volets bleus ou dix fenêtres roses se dessinent chacun en un seul lot. Les détails photographiques et procéduraux partagent le plafond existant de 192 ouvertures / 8 lots par tuile, la portée de 95 m depuis la sphère du lot, et ne projettent pas d'ombres supplémentaires. Les géométries photographiques regroupées appartiennent à la tuile et sont libérées avec elle. Les textures sont partagées, sans nouveau fichier image à charger.
3. Les voitures lointaines utilisaient une rugosité de 0,45 et une métallicité de 0,3 pour leurs pneus, plastiques et chromes. Elles conservent désormais les facteurs de leurs matériaux et la moyenne des cartes ORM, dans deux octets normalisés par sommet du groupe concerné. Pas de texture ni d'appel de dessin supplémentaire. Les couleurs de sommets restent calculées comme avant.
4. La BMW du joueur reçoit un vernis sur sa peinture identifiée, des vitrages diélectriques et un caoutchouc plus mat. Les matériaux sont identifiés explicitement après inspection du GLB ; aucune classification par couleur n'est faite. La correction ne remplace pas les finitions préexistantes des autres modèles.
5. Les normales de la carrosserie BMW sont recalculées par moyenne des aires, avec conservation des angles supérieurs à 45°. L'audit du vrai GLB confirme les 3 390 triangles, les positions et les UV strictement identiques. Pour conserver les normales différentes aux plis sans modifier les coordonnées, ce panneau utilise 10 170 sommets au lieu de 3 040 : davantage de mémoire géométrique, aucun triangle supplémentaire. Traitement unique au chargement. Le fichier GLB n'est pas modifié.
6. Les choix de détail du trafic et des bâtiments instanciés disposent d'une marge de 10 % autour des seuils. Cela évite les oscillations lorsque la caméra frôle un seuil ; il ne s'agit pas d'un fondu entre les niveaux. Le niveau détaillé peut subsister un peu plus loin, donc un léger coût supplémentaire est possible.

La lumière, l'étalonnage, la palette de base et les paramètres de conduite n'ont pas été modifiés. Les performances FPS dans Electron ne sont pas mesurées ici.

## Fichiers de rendu

`src/photoFacadeLayouts.js` est généré par `tools/graphics_deep/annotate.py` à partir des repères en pixels. `src/photoFacadeRelief.js` reconstruit les encadrements ; `src/facadeProjection.js` partage la projection UV ; `src/facadeRelief.js` applique les budgets et le regroupement. `src/trafficFinish.js`, `src/vehicleFinish.js`, `src/bodyNormals.js` et `src/lodSelection.js` isolent les autres corrections.

Les versions précédentes des six fichiers existants modifiés sont sauvegardées dans `render-backups/graphics_deep_20261109/src/`.

## Validation reproductible

```sh
node --test tests/graphics-deep.test.mjs tests/facade-relief.test.mjs tests/architectural-props.test.mjs tests/streaming-cache.test.mjs tests/tile-vegetation-handoff.test.mjs tests/landmark-materials.test.mjs tests/urban-surfaces.test.mjs
node tools/graphics_deep/audit_car.mjs
node tools/graphics_deep/review.mjs
node tools/graphics_deep/shader-check.mjs
LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libstdc++.so.6 LIBGL_DRIVERS_PATH=/usr/lib/x86_64-linux-gnu/dri /usr/bin/python3 tools/graphics_deep/compile.py
```

Les tests vérifient notamment les UV réels des murs, qui sont inversés sur certaines orientations, les textures partagées, la propriété des géométries regroupées, les budgets, le chargement coopératif, les LOD instanciés et la conservation des couleurs/coordonnées. Le nouveau hook de finition du trafic est compilé et lié dans GLES avec une enveloppe simplifiée ; ce contrôle ne remplace pas une exécution complète de Three.js.

Deux suites élargies ne passent pas dans cet environnement : `building-lods.test.mjs` appelle encore `createLandmarkLod()` sans attendre son API asynchrone ; `driving-diagnostics.test.mjs` réussit ses six contrôles CPU, mais son test de port réseau reçoit `listen EPERM`. Ces problèmes sont indépendants de cette passe ; ni ces tests ni `buildingLods.js` n'ont été modifiés.

## Rendus de contrôle

```sh
./blender-5.0.0-linux-x64/blender -b -t 8 --python tools/graphics_deep/render.py
./blender-5.0.0-linux-x64/blender -b -t 8 --python tools/graphics_deep/render_car.py
```

Les photos de façades et les géométries exportées proviennent du code réel. Les rendus BMW emploient le GLB original et les mêmes valeurs de finition, avec un calcul de normales équivalent dans Blender. Ce sont des aperçus isolés avec éclairage de contrôle, pas des captures du jeu. Les cartes de rugosité et le post-traitement du jeu ne sont pas reproduits dans les aperçus de façade.
