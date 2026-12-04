---
name: azur-quartier
description: 2026-11-08 Hotel Azur block behind/left of Bab Atlas from the user's sheet: tools/azur_quartier (plan.py frame, build.py), landmark AZUR_QUARTIER
metadata:
  type: project
---
Block east of Bab Atlas (bab_atlas_3d_v3 at -4014,956) to the side street (x ~ -3977), from the user's sheet ~/Téléchargements/Planche architecturale de l'Hôtel Azur.png (side views ignored on request). Frame u (west along the corniche wall) / v (south, inland), v=0 on the user's corniche wall (mur_plan_rouge line). plan.py -> plan.json (frame, Bab Atlas hull, sidewalk curb/back from route_plan road_boundaries) ; build.py (Blender, world coords) -> assets/azur_quartier/{azur_quartier.glb, zone.json, palmiers.props.json}; main.js landmark AZUR_QUARTIER + replaceZoneFiles + extraProps.
Gotchas: material names matching /glass|window|vitre/ get landmarkLook's sky glass (bright blue squares) -> use other names; in bmesh build, orient each face explicitly (recalc_face_normals flips open shells / single faces); the corniche wall was kept (user's wall rule), only pilasters added.
**Why:** user asked for the sheet's buildings behind and left of Bab Atlas, "prends ton temps".
**How to apply:** refine by editing build.py (volumes in u/v), rebuild, recapture with shot_series (first view on the street). Related: [[corniche-elargie-parking]], [[clubs-corniche]].

2026-11-08 later: the corner = fence (door, slope, pillars) + house behind (user correction). The same corner code is reused by tools/villa_corniche/build.py (exec of the azur build's helper + « l'angle » sections in another frame) for the house glued to the Opera; tools/villa_corniche also builds the user's sheet villa (white enclosure wall). User markers in Godot (palm, borne) are placeholders: remove them after building (the borne was scaled x17.9).
2026-11-09: same corner reused a 3rd time: villa glued to Kosakura (tools/villa_corniche plan 'kosakura', villa_kosakura.glb). Zone gotcha: never put clearTrees in a zone where we place our own palms (tiles.js drops extraProps tree kinds inside clearTreeZones); noTrees + clearProps is enough.
