---
name: corniche-ain-diab-sud
description: 2026-11-01 continuation of the Ain Diab corniche around the corner to hotel Bellevue (user's red/green arrows screenshot) — how it's built and what moved
metadata:
  type: project
---

2026-11-01 the user asked (screenshot ~/Images/Captures d'écran/2026-11-01_23-21.png, red = railing + beach clubs, green = sidewalk/promenade along the yellow OSM cycleway) to continue the Ain Diab corniche around the corner, hotels pushed back, the street south of Bellevue a break.

Built with the SAME script: `CORNICHE_CFG=tools/corniche_ain_diab_sud_cfg.json blender -b --python tools/build_corniche_ain_diab.py -- assets/corniche_ain_diab_sud.glb` (without CORNICHE_CFG it rebuilds the old one byte-identical — checked). Plan: `WIDTH_MAX=70 python3 tools/plan_corniche_ain_diab.py tools/corniche_ain_diab_sud_plan.json tools/corniche_ain_diab_sud_user.json` then `python3 tools/plan_corniche_ain_diab_sud.py` (trim/smooth/gaps). Config keys: club_u, low, beach_end 330 (past it promenade only, 12 m, curb + hedge), promenade_end 509 (Val d'Anfa blocks after the street; sidewalk palms/balls continue), side_knots (7 m by Bellevue's corner), cycle_lane false (user had it removed 2026-11-01; true = yellow lane + dashed line, islands shifted past it), villa_wall false.
Sea: ocean.addDrop takes ONE drop → `tools/merge_sea_drops.py assets/corniche_ain_diab_mer.sea.json <old> <sud>`; main.js loads the merged one. Rerun the merge after rebuilding either stretch.
Screenshot fit: user's map screenshots = 0.9 m/px, no rotation (anchor: roundabout px (328,690) = game (-4089,1415)).
Moved: Bellevue lot SHIFT (-13.7, 0) in tools/touche_claude/bellevue_extension/build.py; commissariat (-4211,1230) moved by zone.json 'moves' applied in main.js — NOT in Godot main.tscn (Godot still shows old spots). New section not added to Godot either. Backups: game/assets/old/corniche_sud_20261101/. Images: comparaisons/corniche_ain_diab_sud_20261101/.
Related: [[landmark-from-picture]], [[images-in-game-repo]].
