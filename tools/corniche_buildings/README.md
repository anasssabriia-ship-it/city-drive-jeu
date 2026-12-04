# Contrôle des bâtiments Mégarama → Val d’Anfa — 2026-11-09

Inventaire : 38 placements, 36 fichiers distincts, dont 25 corrigés. Les matrices
des ajouts Godot suivent les mêmes conditions et le même ordre de déplacements
Bellevue/corniche que `src/main.js`. Les modèles fixes supplémentaires sont inclus.
Le rectangle d’inventaire englobe le parcours ; ce n’est pas un inventaire de la
visibilité réelle après streaming, masquage du terrain et déformation des monuments.

## Intervention

- 10 176 triangles sans surface supprimés.
- 4 142 triangles strictement identiques supprimés. Même primitive, même orientation
  et **tous** les attributs identiques : positions, normales, UV, etc. Les faces
  opposées ou avec des attributs différents sont conservées.
- Onze pièces reçoivent une projection UV à une répétition pour 3 m, conforme à la
  densité des matériaux de parement déjà texturés. Neuf n’avaient pas d’UV ; deux
  étaient réduites à une coordonnée constante. Les coutures de projection dupliquent
  seulement les sommets nécessaires, sans déplacer ni lisser la géométrie.
- Pièces concernées : écoinçons de Val d’Anfa ; marquise, nervures et couvre-joint de
  Calypso ; nez de dalle de l’hôtel Suisse ; couvertine, casquette, noyau et trottoir
  de Kosakura ; tableau incliné de Gusto ; cheminée de la halle.
- Aucun nouveau matériau, aucune nouvelle image, aucune primitive de dessin en plus.
  Matériaux, images embarquées, normales et positions des faces conservées vérifiés.
  Les angles architecturaux voulus restent en place.
- Douze variantes KTX2 corrigées avec les **images compressées existantes intactes**,
  neuf géométries distantes reconstruites, empreintes de cache mises à jour.
- Sources corrigées : +228 404 octets au total, soit +0,2034 % ; 14 318 triangles en
  moins. Ce bilan n’est pas une mesure des performances en jeu.

## Fichiers et vérification

`render-backups/corniche_buildings_20261109/` contient les sauvegardes `before_assets`,
l’inventaire, les audits, le détail par pièce `repair-report.json`, les rapports LOD,
le bilan `summary.json`, les journaux de tests et les rendus de contrôle.

`inventory.py` réalise l’inventaire initial. Son audit géométrique arrondit les
positions : ses « doublons » sont des candidats, pas le nombre de faces supprimées.
`repair.py` réalise les corrections conservatrices à partir des sauvegardes datées.
`refresh.py` reconstruit les LOD enregistrés et actualise les empreintes.
Ces scripts de réparation rejouent cette intervention précise : **ne pas les
appliquer à des révisions ultérieures sans créer de nouvelles sauvegardes**.

28 tests passent : `corniche_buildings_test.py` (7), `corniche_corners_test.py` (6),
`ain_diab_geometry_test.py` (6), `corniche-vegetation.test.mjs` (5),
`street-prop-materials.test.mjs` (2), `architectural-props.test.mjs` (2).
La couverture des triangles conservés est comparée avec orientation et attributs ;
les compteurs LOD incluent les instances de maillage.

`render.py` restitue les vrais modèles dans Blender ; `BUILDING_MODE=before|after`
et `BUILDING_SELECTED=nom1,nom2` permettent de choisir les contrôles. `compose.py`
assemble quatre comparaisons. Caméras et lumières de contrôle identiques. Ces vues
ne reproduisent ni la ville complète, ni ses matériaux appliqués à l’exécution,
ni son éclairage Electron. Le lancement Electron reste bloqué par son environnement
de sandbox ; aucun trajet joué ni FPS mesuré n’est revendiqué.
