---
name: personnage-marocain-v3
description: "2026-11-07 Moroccan player character v3 (regenerated, measured rig, GIF-based clips), scripts chain and known flaws"
metadata:
  node_type: memory
  type: project
  originSessionId: dec12a08-cde9-4cae-a3d6-9248425184eb
  modified: 2026-11-07T02:04:29.615Z
---

Player character since 2026-11-07 afternoon = Codex's assets/characters/morocco/morocco.glb (user's PBR model, prepare_provided.py, tests/morocco-character.test.mjs); my v3 (morocco_v3.glb) is the first fallback, then cyberpunk.
Chain (tools/morocco_character/): v3/forme.glb (Hunyuan3D-2mini) → v3/texture_views.py (4-view projection) → rig_v3.py (+ anim_v3.py clips Idle/Walk/Run/Jump, run `blender -b --python rig_v3.py -- --poses`).
In-game check: `node --experimental-websocket tools/diagnostics/shot_player.mjs <dir>` (node 20 needs the flag).

**Why:** user wanted the model regenerated with movements like their GIF (~/Téléchargements/Footballeur marocain en mouvement.gif); Codex v1/v2 tore at the arms.
**How to apply:** fix flaws in the scripts, not the glb. Known flaws: skin/orange streaks on the shirt sides under the arms; hands slightly dark. Gotcha: glTF import splits vertices at UV seams, so connectivity needs position merging. Related: [[player-walk-run]], [[historique-du-jeu]].

2026-11-07 evening: user said my mocap retarget (walkrun_and_idle) was WORSE than Codex's GIF clips -> removed; focus on the user's GIF. Improved gif_animation.py (torso lean from foreshortening, feet, de-twisted mesh yaw table, head upright), measured with gif_fit/compare.py (6.8 -> 5.4), full chain rerun. Don't swap in mocap again.
