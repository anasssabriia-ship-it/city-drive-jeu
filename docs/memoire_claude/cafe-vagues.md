---
name: cafe-vagues
description: 2026-11-09 café Les Vagues + Tío Paco + vegetal wall + old white wall at Eurolux; tools/cafe_vagues chain, wall-cut gotchas, Godot re-run flag
metadata:
  type: project
---

2026-11-09, from the user's annotated top views: blue = café (sheet "UNION TOWN / CAFE LES VAGUES"), pink = low building (sheet "TIO PEPE" renamed TÍO PACO, no GTA logo), yellow = Cascade vegetal wall, green = 4 m old white wall from Eurolux's SW corner. All in tools/cafe_vagues (traits.py → plan.py → textures.py → build.py, render.py), assets/cafe_vagues, CAFE_VAGUES in src/main.js.

**Why:** the user decides walls with colored strokes; replaced walls must be cut at the source.
**How to apply:**
- plan.json `coupes` is read by corniche_elargie/mur_rouge.py and opera_val_anfa/build.py (MUR_ROUGE).
- The OVA wall really built is the MUR_DROIT-shifted path (opera build writes runs_construits.json), not plan.json runs; follow it, or the cuts miss.
- plan.py reads the raw red strokes (traits_20261108.json 'red'), not the already-cut mur_plan_rouge.json.
- Rerun ~/mygame/tools/maj_depuis_jeu.py only with SANS_DEPLACEMENTS=1 (the moves are already in main.tscn).
- In-game perspective eyes kept landing inside tile buildings: check the eye is on a road first.

Related: [[corniche-elargie-parking]], [[godot-to-game-workflow]], [[historique-du-jeu]].
