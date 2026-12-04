---
name: game-perf
description: "Game frame-rate work 2026-10-21 (draw calls, tree LODs, car LOD, landmark merge) and the census harness to measure it"
metadata:
  node_type: memory
  type: project
  originSessionId: aed4a3a2-bc16-4d86-aea6-31466fe1dfe4
  modified: 2026-10-21T21:23:37.392Z
---

2026-10-21 night (user: "attaque le regroupement des objets"). Measured with an Electron census harness (wraps renderer.renderBufferDirect, counts calls/triangles per category, main vs shadow pass; views spawn / El Hank (-1600,30,-230) / villas (-2268,3,698), re-set the player position every second for 10 s or he falls back to spawn). FPS capped at 60 by vsync.
Found: villas view drew 24 M triangles/frame (ficus_villa lod0 16k tris, LOD switched per 200 m chunk); traffic cars ~25 calls each.
Done (backup of src in game/old/src_20261021, plants in assets/old/plants_20261021):
- tiles.js: plant LOD now tree by tree (sortPlants/restorePlants on chunk userData.matrices), ranges PLANT_LIMITS [60, 130] m; vegetation.js parts lod = { level, last }.
- tools/add_plant_lod2.py adds a lod2 root (decimated lod1) to a plant glb: ficus_villa 700 tris, urban_tree 800 (export_image_format AUTO, else leaf PNG alpha lost).
- traffic.js: far model beyond FAR_CAR 45 m = paint + glass + rest in one vertex-colored mesh (farModel); LOD/shadow switch in showCar for all cars (parked too).
- meshUtils.mergeStatic merges landmark pieces per material per 150 m cell in attachLandmark (little gain: centre_buildings is already merged per cell).
Result: villas 43→54 fps (24 M→8 M tris), spawn 51→55, El Hank 52→58; main draw calls spawn 977→761, El Hank 690→443.
Next ideas if needed: shadow casting from lod1 instead of lod0 for near trees; spawn still ~12 M tris (Hi3D landmarks + scene instanced meshes).

2026-10-22 hitches (user: game "se coince" left of the mosque roundabout and approaching hospital Moulay Youssef). Harness: drive.cjs/drive_prof.cjs (player moved along a polyline at 15 m/s, frames > 40 ms logged with prepStats deltas; CDP Profiler for hot functions). Causes & fixes: city.js prepareCityPart: removeCoveredTriangles raycast every triangle × every nearby landmark (45 near the mosque: 1.6 s) → only triangles under the landmark's bounds; removeBuildingsInZones async + zone bbox cache (boundsOf); yieldSoon(8 ms) between steps; props/plants polygon tests box-first; buildStreetProps yields. Texture uploads at first sight (0.4–1.1 s): CITY.upload in main.js (renderer.initTexture one per frame) for tiles, streamed landmarks, startup landmarks (tiles.js init) and detailed zones; graphics.setAA only re-flags textures already on the GPU; detailedBuildings anisotropy = textureQuality. Shrunk tremie_* and hank_courts textures to 2048 (originals assets/old/big_tex_20261022). Result: mosque worst 1.6 s → ~0.2 s, hospital 1.0 s → ~0.15 s; startup load ~75 s → ~95 s (uploads moved into loading).
