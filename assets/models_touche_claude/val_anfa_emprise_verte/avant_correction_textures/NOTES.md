# Val d’Anfa — emprise du tracé vert

Demande : occuper le terrain dessiné en vert sur `/home/videtics/Images/Captures d’écran/2026-10-31_23-14.png`.

Identification confirmée par superposition du modèle existant et par la vue `comparaisons/parcours_anfa_toits_rouges_20261031/07_hotels_calypso_eurolux.jpg` (caméra cible −4140,0,1300, position −3910,160,1360, FOV vertical 55°). Un recalage SIFT de 239 correspondances a permis de reporter le tracé au sol. Les extrémités dépassant les intersections des coups de crayon ont été écartées.

Le modèle d’origine est conservé : ses nœuds, ses transformations et les 30 images intégrées sont inchangés. Ajout d’ailes sur le plan concave de la parcelle : murs percés, 162 fenêtres en arc, baies basses en retrait, corniches, acrotères et toiture gravillonnée. Retrait de 1,25 m par rapport au trait pour les bordures et corniches.

- Emprise de référence : environ 4 874 m² ; nouvelle dalle : 4475 m², contre 1 080 m² pour le corps principal initial.
- Hauteur du corps : 17,4 m ; hauteur maximale avec enseignes : 22,75 m, conservée.
- 352,254 triangles ; collision simplifiée de la nouvelle emprise ajoutée à la collision d’origine.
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
