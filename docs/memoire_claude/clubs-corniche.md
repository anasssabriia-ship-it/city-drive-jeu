---
name: clubs-corniche
description: 2026-11-08 user's Tahiti club entrance copies on the Ain Diab corniche integrated: per-copy models, names, corniche railing, building on the sand
metadata:
  type: project
---
The user placed copies of models8/tahiti_beach.glb in Godot on the corniche (nodes tahiti_beach2..5; tahiti_beach6 sits off the promenade at the corner, left untouched, ask before using it). Chain: tools/clubs_corniche/plan.py (reads assets/godot/edits.json + corniche plan -> clubs.json: names, y_wall, u spans 'ouvertures', name textures) -> CLUB_K=k build_tahiti_beach.py -> ~/mygame/models8/club_corniche_k.glb (main.tscn ext_resources swapped) -> build_corniche_ain_diab.py (first corniche, reads clubs.json: railing open, our beach clubs dropped/shifted out of the spans) -> ktx2_build + ~/mygame/tools/sync.sh.
Gotcha: in Blender mat() a texture replaces the color factor -> tinted texture images (assets/clubs_corniche/enduit_noir|blanc.jpg).
**Why:** user asked same railing as the corniche, door's railing removed, all names changed, a low building like the Cascade one behind the door (black or white, Opera/Cascade plaster).
**How to apply:** if the user moves a copy in Godot, rerun the whole chain (plan.py first). Related: [[corniche-ain-diab-sud]], [[landmark-from-picture]].

2026-11-08 later: café (Godot node vespucci_beach_cafe_3d_v2, refined by tools/vespucci_beach_cafe/build_v3.py, installed under the SAME filename in ~/mygame/models8 so main.tscn untouched) and the beach-club sign (tools/enseigne_club, node enseigne_club, replaced the user's marker palm) added to plan.py: 'ouvertures' (railing) + 'emprises' (no lamps/benches) + assets/clubs_corniche/zone.json (replace/closedRoads/clearProps; a zone without 'replace' crashes main.js). Capture gotcha: shot_series spawns the player's car at the FIRST view's center — keep that view on open ground (a car on a roof = the player's car). Names: GTA/real brands renamed (AÏN DIAB BEACH CAFÉ & SNACK, Riviera Space).
