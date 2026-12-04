---
name: unreal-migration
description: "User announced 2026-11-11 the game will move to Unreal Engine soon; study of 2 \"AI makes GTA 6\" videos gives the migration plan"
metadata:
  node_type: memory
  type: project
  originSessionId: 592555e8-fe18-468d-82fb-fd4c4e0fcaae
  modified: 2026-11-12T01:12:30.821Z
---

2026-11-11: the user said « on passera en unreal engine prochainement ». Study report with an 8-step migration plan: game/comparaisons/etude_videos_ia_gta_20261111/ETUDE.md (reference = "Petit Soleil", UE 5.8 game made by Claude in video Ml8kNLfVenw).

2026-11-12 (new Windows PC, RTX 3070 8 GB): user confirmed « on va migrer tout vers unreal engine » — everything moves, not just part. Epic Games Launcher installed, Unreal Engine itself not yet (C:\Program Files\Epic Games has only Launcher). Godot (C:\dev\mygame) and three.js game stay as asset sources until the move is done.

**Why:** future work should favour things that survive the move (assets, Blender build chains, roads.json, plan.json, tuning numbers) over new three.js systems.
**How to apply:** before investing in a big three.js-only feature, mention it may be replaced by Unreal and suggest the asset-side version instead; for Unreal: Game Animation Sample (motion matching) + IK Retargeter for morocco.glb, Chaos Vehicles with car.js SPEC numbers, cars as skeletal meshes with wheel bones, Nanite buildings, roads rebuilt from roads.json splines, MetaSounds with our engine recordings; 6 GB VRAM laptop GPU → watch scalability.
Related: [[game-perf]], [[sons-moteur]], [[player-walk-run]], [[s600-lite]].
