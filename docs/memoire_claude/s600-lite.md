---
name: s600-lite
description: 2026-11-10 generic "voiture légère" tool (tools/voiture_legere) — any car < 1 MB with Aventador-style 3 materials; S600 lite in game; README has the algorithm
metadata:
  type: project
---
The user asked (2026-11-10) to rebuild cars "with the same materials as the Lamborghini Aventador" under 1 MB, refined on the S600 (v1..v4, tools/s600_lite, now superseded), then asked for an algorithm for all cars: **tools/voiture_legere** (`python3 tools/voiture_legere/voiture_legere.py voitures/<car>.json --vues`; algorithm in its README.md). S600 lite = player + traffic. Since 2026-11-10 all 8 traffic cars use *_lite.glb (car, aventador, petit/grand taxi, S600, tesla, ferrari, gallardo; the user removed the Ford Fusion from traffic the same day); originals kept in assets/. Batch: tools/voiture_legere/tout.sh <names>. Same day the user removed from traffic: both low-poly packs, Honda Civic, Zhiguli GTA + soviet pack, Mercedes A45 (files kept).

**Why:** any new car should go through this tool before entering traffic.
**How to apply:** compare in game against the original at the same spot: `CITY_DRIVE_QUERY=voiture=<glb> node --experimental-websocket tools/diagnostics/shot_car.mjs <dir>` (main.js ?voiture= param; node 20 needs the flag). Gotchas learned: quantized normals must be multiplied by node scale then renormalized (else blue-grey sky reflections); metal 0 before bake; inner shells of light covers removed; no planar dissolve on paint, normals transferred; bound_box stale after bmesh edits; rename imported materials before creating same names; vehicleFinish coat only for the player car (`game_coat`). Related: [[mercedes-voitures]], [[petit-taxi-logan]].

More gotchas (all-cars pass): drop *_glows / 'lit' light copies; keep original wheel order (game uses FIRST wheel radius for all); textured paint keeps its own texture+UVs (re-baking lightened Asphalt arch liners), rebuild the image from pixels or Blender re-exports the original JPEG; parts needing no reduction keep their own normals; shape-based wheel finder for unnamed wheels; Ford Fusion original drives backwards (lite fixed with front +y).

2026-11-11: traffic cars have LOD0-3 in the same GLB (setting "lods": nodes LOD1_* pieces, LOD2_/LOD3_coque = solidify 7 cm + voxel remesh 3.5 cm, biggest piece, decimated, own 256/128 baked texture, material lodN_far tinted for recolored family). carGltf returns model.lods; traffic.js selectLod at 20/50/120 m from player; ?off=lods to compare; traffic 814k->43k tris, 154->54 draw calls. Player S600 keeps mercedes_s600_lite.glb (no LODs); traffic uses mercedes_s600_trafic.glb. Check tool: tools/diagnostics/shot_lods.mjs.
