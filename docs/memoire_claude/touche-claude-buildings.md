---
name: touche-claude-buildings
description: "2026-10-29 batch rework of the 24 Codex buildings (assets/all_new_models_v23) to look less boxy / closer to references — brief, output dirs, order"
metadata:
  node_type: memory
  type: project
  originSessionId: ce653a94-5ef2-4738-9c06-bb4ad78483c7
  modified: 2026-10-29T14:31:22.847Z
---

2026-10-29 the user asked to rework all 24 buildings of game/assets/all_new_models_v23 (made by Codex, see game/codex_changes.txt) because they are "trop carrés" vs their reference images; "fait tous peu importe l'ordre".

- Brief for subagents: game/tools/touche_claude/BRIEF.md (scripts in tools/touche_claude/<key>/, outputs assets/models_touche_claude/<key>/{<key>_claude.glb, comparaison.jpg Référence|Avant|Après, NOTES.md}, log claude_changes.txt at repo root). Originals untouched; same scale/origin/orientation so the user can swap them in place.
- Run 2 subagents at a time (14 GB RAM, Blender -t 4).
- Order (worst first): aksal_mall, hotel_bellevue, commercial_orange, calypso_v3, eurolux, hotel_val_anfa, residence_toits_rouges, la_croisette, commissariat_3d_v2, complexe_terrasses, michwate_fes, restaurant_gusto, villa_louvers, villa_tropicale, west_la_complex, mediatheque_hassan_ii, anfa_place, ilot_commercial_lachbal, hotel_suisse_v3, dome_contemporain_v2, azur_hotel_v3, bab_atlas, opra, pershing_hi3d_affine.
- DONE 2026-10-29: all 24 delivered (comparaison.jpg + <key>_claude.glb each; west_la also restaurant/showroom parts), global sheet assets/models_touche_claude/planche_comparaisons.jpg. NOT yet swapped into the game/Godot — user to review first. I personally viewed only aksal, bellevue, orange (1st pass), calypso comparisons.
- SWAPPED INTO GAME 2026-10-29: same filenames in ~/mygame (props/plants/*, murals/eurolux_v3, models9/{opra_casablanca,hotel_suisse,restaurant_bab_atlas}_v3), originals + main.tscn backup in ~/mygame/originals/touche_claude_20261029/. models9 Bab Atlas/Opra old GLBs had origin mid-height → node Y lowered (11.49, 6.53×0.551). Bab Atlas models9 node is visible=false. make_collisions.py fixed for shared (instanced) meshes.

- 2026-10-29 method decided with the user: Codex keeps its V2.3 pipeline + new mandatory silhouette step (game/tools/PIPELINE_V3_SILHOUETTE.md, kit game/tools/silhouette_kit.py, tested); Claude reviews comparisons and fixes only what stays boxy (cheaper than full rebuilds). Note left for Codex at end of codex_changes.txt. Codex leftovers moved to ~/corbeille_codex (3.7 GB, not yet rm).

Related: [[3d-generation-playbook]], [[warn-heavy-tasks]].
