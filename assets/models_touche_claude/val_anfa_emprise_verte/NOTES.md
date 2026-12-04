# Val d’Anfa — emprise du tracé vert

Demande : occuper le terrain dessiné en vert sur `/home/videtics/Images/Captures d’écran/2026-10-31_23-14.png`.

Identification confirmée par superposition du modèle existant et par la vue `comparaisons/parcours_anfa_toits_rouges_20261031/07_hotels_calypso_eurolux.jpg` (caméra cible −4140,0,1300, position −3910,160,1360, FOV vertical 55°). Un recalage SIFT de 239 correspondances a permis de reporter le tracé au sol. Les extrémités dépassant les intersections des coups de crayon ont été écartées.

Le modèle d’origine est conservé : ses nœuds, ses transformations et les 30 images intégrées sont inchangés. Ajout d’ailes sur le plan concave de la parcelle : murs percés, 162 fenêtres en arc, baies basses en retrait, corniches, acrotères et toiture gravillonnée. Retrait de 1,25 m par rapport au trait pour les bordures et corniches.

- Emprise de référence : environ 4 874 m² ; nouvelle dalle : 4475 m², contre 1 080 m² pour le corps principal initial.
- Hauteur du corps : 17,4 m ; hauteur maximale avec enseignes : 22,75 m, conservée.
- 372,174 triangles stockés (géométrie partagée) ; 819,558 triangles affichés, copies comprises ; collision simplifiée de la nouvelle emprise ajoutée à la collision d’origine.
- Contrôles : textures identiques, nœuds d’origine conservés, hauteur conservée, normales de toiture, valeurs finies et aucune intersection au sol avec les chaussées du maillage de la tuile (raster de 10 cm).

## Installation

Remplacement des seuls fichiers :

- `game/assets/godot/hotel_val_anfa_3d_v2.glb`
- `mygame/props/plants/hotel_val_anfa_3d_v2.glb`
- `game/assets/godot/hotel_val_anfa_3d_v2.collision.glb` et son cache MD5.

Le placement dans `main.tscn` et `edits.json` n’a pas changé. Les autres modèles et le rendu général ne sont pas modifiés. Recharger le jeu / le projet Godot pour importer le nouveau GLB.

## Aperçus et limites de contrôle

`apercu.jpg` est le rendu Blender du nouveau modèle. `controle_emprise.jpg` est un montage de projection dans la vue d’origine, explicitement légendé ; ce n’est pas une capture du jeu après intégration. Le lancement du jeu complet n’a pas fourni une capture exploitable ; la vérification porte sur les assets installés, la géométrie, les chaussées et les collisions. Les ombres et l’exposition du rendu de contrôle peuvent différer du jeu.

## Reproduction et annulation

Scripts : `tools/touche_claude/val_anfa_emprise_verte/`.

```bash
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/val_anfa_emprise_verte/build.py
python3 tools/touche_claude/val_anfa_emprise_verte/validate.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/val_anfa_emprise_verte/render.py
python3 tools/touche_claude/val_anfa_emprise_verte/install.py
```

Les originaux sont dans `sauvegarde_avant/`, avec les empreintes dans `installation.json`. Pour annuler :

```bash
python3 tools/touche_claude/val_anfa_emprise_verte/restore.py
```

L’annulation refuse d’écraser des changements intervenus après cette installation.

## Correction des matières et détails — 31 octobre 2026

La première extension utilisait des façades simplifiées et une toiture trop uniforme. Cette révision reprend directement les modules du GLB source : claustras du RDC et leurs cadres, pilastres décoratifs, climatisations et édicules. Leurs géométries, matériaux et UV sont conservés. Les tableaux de fenêtres, corniches et autres surfaces minérales ont maintenant une projection UV par face, après application des épaisseurs ; les panneaux reçoivent les joints et corniches de la façade source.

- Les **30 images intégrées** sont identiques à celles de l’original, sans recoloration.
- 282 instances réutilisent 8 maillages source partagés ; 45 équipements de climatisation sur les nouvelles ailes.
- GLB : 372,174 triangles de géométrie stockée et 819,558 triangles avec toutes les copies affichées ; environ 25 Mo. Le partage évite une version aplatie de 71 Mo.
- UV exportées vérifiées sur toutes les primitives texturées de l’extension. Hauteur, emprise et collision conservées ; intersection avec les chaussées : 0 m².
- Chargement vérifié avec **Three.js GLTFLoader** : 30 textures, aucune erreur de chargement. Voir `validation_webgl.json` et `comparaison_webgl.jpg`. Cet aperçu isolé ne mesure pas les performances de la ville complète.

`comparaison_textures.jpg` compare avant/après avec les mêmes caméras, le même éclairage et la même exposition. `apercu.jpg` montre la version corrigée. L’ancienne extension et ses scripts sont conservés dans `avant_correction_textures/` ; `sauvegarde_avant/` reste l’original non agrandi.

Pour reproduire la comparaison :

```bash
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/val_anfa_emprise_verte/compare_materials.py
# Pour ne refaire que les vues après correction : ajouter -- --apres-seulement
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/val_anfa_emprise_verte/render.py
python3 tools/touche_claude/val_anfa_emprise_verte/package_materials.py
```
