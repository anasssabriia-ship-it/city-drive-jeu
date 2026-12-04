# Pointes et raccords aigus de la corniche — 9 novembre 2026

Inspection complémentaire de la portion Mégarama → Val d’Anfa, après la passe mobilier/palmiers. Les contours des vrais GLB sont examinés, plutôt que les seuls angles des triangles : une longue surface triangulée peut avoir des triangles fins sans présenter de défaut visible.

## Trois défauts corrigés

1. **Promenade nord, près de (-4055, 929).** Dans le dernier virage, l’offset de 15,5 m passait en sens inverse sur sept segments : triangles superposés, grandes pointes et zones noires visibles dans le contrôle. Raccord local sur les stations 596–619 m de cette promenade, avec bord côté rue fixé. Le contour maritime est remplacé par une courbe tangente ; le chemin ocre cesse d’osciller à l’intérieur du virage. Le muret, le caniveau, les montants et les tubes de rambarde suivent le nouveau contour. Déplacement maximal du contour ~6,37 m, sur cette courte portion uniquement. Bancs, lampadaires, autres accessoires rigides et placements de palmiers conservés.
2. **Nez de trottoir à (-4102,26 ; 988,09).** Angle de 24° remplacé par un arrondi de rayon ~0,418 m, en douze segments, avec bordure verticale. La petite zone dégagée (~0,585 m²) reçoit de l’asphalte au niveau bas : l’emprise totale reste soutenue, sans ouvrir un trou dans les découpes du terrain. Matériaux existants réutilisés et mêmes primitives de dessin ; voies principales conservées.
3. **Fin de muret sud.** Une cellule calculée jusqu’à u=362 dépassait la limite réelle de plage u=361,5. Elle échantillonnait déjà la largeur réduite du trottoir d’hôtel au lieu du dernier point de la promenade élargie et créait une diagonale de ~27 m. La face du mur maritime et le muret sont arrêtés à la vraie limite. Cette correction conserve la fin du tracé de garde-corps demandée précédemment.

Le balayage des contours sélectionnés (trottoirs, promenade, murets) trouve **13 occurrences de sommets sous 30° avant, zéro après**. Plusieurs occurrences décrivent le même défaut sur deux niveaux d’un muret ; ce ne sont pas treize défauts indépendants. Les angles d’architecture usuels et les raccords modérés aux accès sont conservés.

**38 faces d’aire nulle** préexistantes ont aussi été retirées des deux corniches. Les couleurs, émissions, matériaux et images sont strictement conservés. Aucun changement des nouveaux palmiers, de la règle de suppression des arbres, de l’éclairage ni du personnage.

## Fichiers et chargement

- Géométrie proche : `assets/corniche_ain_diab.glb`, `assets/corniche_ain_diab_sud.glb`, `assets/corniche_elargie/route_2.glb`.
- Deux LOD distants de corniche reconstruits, trois variantes KTX2 actualisées, index/empreintes source et LOD cohérents.
- Le générateur `tools/build_corniche_ain_diab.py` utilise maintenant le correctif d’offset et borne la dernière cellule du mur/muret à `BEACH_END`, pour conserver ces corrections lors de sa génération. `frame.py` contient le calcul géométrique partagé ; sa cible est le plan nord actuel.
- `patch.py` et `sidewalk.py` reproduisent les retouches sur les sauvegardes propres à cette passe. Ils ne sont pas des correcteurs génériques de futurs modèles modifiés.

Les matériaux supplémentaires et les palmiers de la passe précédente restent installés. Les buffers des accessoires rigides et les images ont été comparés à la sauvegarde. L’arrondi réutilise les lots de dessin existants. Le bilan de triangles des trois GLB reste presque identique ; chiffres dans `validation.json`, sans nouvelle texture ou passe de rendu.

## Vérifications

**21 tests ciblés réussis** : coins/raccords 6, géométrie route 6, palmiers/végétation 5, matériaux de mobilier 2, accessoires architecturaux 2. Ils couvrent les replis, les points fixes, le contour arrondi, la conservation de l’emprise, la diagonale supprimée, les matériaux/images/accessoires, les triangles et les variantes chargées. Les 4 242 sondes de chaussée passent toujours, et les pieds des bancs restent soutenus par les surfaces de promenade.

Les rendus avant/après proviennent des modèles réels dans Blender avec les mêmes caméras et lumières de contrôle. Ils ne reproduisent pas la scène Electron complète, son retexturage de route, ses effets d’écran ou son streaming. Aucun FPS ou trajet joué dans Electron revendiqué.

Sauvegardes, rapports, journaux de tests et rendus : `render-backups/corniche_corners_20261109/`. Montage principal : `angles_avant_apres.jpg`.

```sh
python3 tools/corniche_corners/patch.py
python3 tools/corniche_corners/sidewalk.py
python3 tools/corniche_corners/refresh.py
python3 tests/corniche_corners_test.py
python3 tests/ain_diab_geometry_test.py
CORNER_MODE=after ./blender-5.0.0-linux-x64/blender -b -t 4 --python tools/corniche_corners/render.py
python3 tools/corniche_corners/compose.py
```
