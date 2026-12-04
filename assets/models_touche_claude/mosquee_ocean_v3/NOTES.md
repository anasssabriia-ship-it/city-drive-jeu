# Mosquée océan V3 — touche Claude sur le minaret (2026-10-30)

Base : la mosquée de Codex (`tools/mosquee_ocean_v3/build.py`, `assets/godot/mosquee_ocean_v3.glb`), non modifiée.
Script : `tools/touche_claude/mosquee_ocean_v3/build.py` (copie corrigée), rendus : `render.py` dans le même dossier.

## Écarts relevés par rapport au modèle IA fourni (base.obj, 183 m/unité pour un minaret de 210 m)
- **Position** : chez Codex, le minaret est encastré au milieu de la façade, à cheval sur le porche. Dans l'IA, il est
  **isolé sur le parvis**, son axe à environ 27 m devant la façade de la salle.
- **Orientation** : dans l'IA, le carré du minaret est **tourné de −37,5°** par rapport à la salle (mesuré par tranches de
  7 m sur toute la hauteur, stable entre 37 et 38°). Chez Codex, il est aligné sur la salle.
- **Forme** : fût IA de 31 m (Codex 29,9 m), socle débordant, lanternon de 19–20 m (Codex 17 m).

## Changements
- Minaret construit comme chez Codex puis déplacé d'un bloc : centre (0 ; −34,5 m), rotation −37,5°.
- Fût de 31 m, socle à deux gradins (36 m puis 33,6 m de côté), lanternon de 19,2 m, coupole et nervures à 9,6 m de rayon.
- Le pied, désormais visible, est en pierre (l'atlas photo y montrait les arcades du porche).
- La partie centrale de la galerie avant (3 arcs, derrière le minaret) est retirée ; elle était traversée par le pied tourné.
- Le pan de façade de la salle et de l'étage, où la photo peignait l'ancien minaret, est recouvert de pierre.
- La terrasse est allongée vers l'avant (−38 → −74 m) pour porter le minaret, et les garde-corps et lampadaires suivent le bord.

## Chiffres
- Avant : 7 099 776 octets, 102 436 triangles. Après : 7 116 164 octets, 101 648 triangles.
- Bounds Blender avant : X ±188,7, Y −38..119,3, Z −24,25..210. Après : X ±188,7, Y **−74,3**..119,3, Z −24,25..210.
- Origine inchangée (ancien axe du minaret au niveau de la terrasse).

## Limites
- Le minaret reste centré en X. Dans l'IA, il est décalé de 12 m vers +X : la symétrie de la façade Codex a été gardée.
- Côtés et pied du minaret : motifs répétés et pierre unie ; pas de cour en V ni de bassins comme dans l'IA.
- Pas intégré à ~/mygame : le modèle Codex ne l'était pas non plus (emprise différente de la mosquée placée).

## Rotation de 180° (demande de l'utilisateur, 2026-10-30)
La mosquée entière (salle, minaret, terrasse) est tournée de 180° autour de l'axe vertical, à la fin de `build.py`.
L'avant et l'arrière sont échangés : la façade décorée et le minaret sont maintenant du côté +Y Blender.
Bounds après rotation : Y −119,3..74,3. Planche : `comparaison_rotation180.jpg`.
