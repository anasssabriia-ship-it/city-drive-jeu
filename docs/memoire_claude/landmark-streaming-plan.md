---
name: landmark-streaming-plan
description: Landmarks are streamed by distance like the tiles (done 2026-10-20, src/tiles.js)
metadata:
  type: project
---

Done 2026-10-20 (user asked before going to sleep). src/tiles.js TiledCity: landmarks loaded at start in batches of 6 (LANDMARK_BATCH) to get their footprint BVH + bounds + minY (kept forever, used by prepareCityPart to cut tile buildings); only those within loadRadius (900) of the spawn get their model + collider attached, the others are freed at once (geometry/textures disposed with the last copy of a file, city.js releaseFile drops the GLTF cache). updateLandmarks() each frame: free beyond unloadRadius (1400), load the nearest missing one within loadRadius (one at a time); loadAround also awaits them. Landmarks taller than 60 m (ALWAYS_HEIGHT: mosque...) always stay.
Measured: 101 landmarks (villa cells included); start 38 s, 34/101 loaded at spawn, 73 in the villa quarter, back to 37; renderer ~3.9–4.4 GB. With everything always loaded the game did not finish loading in 20 min (villa cells' colliders).
Test harness: scratchpad stream/mem.cjs pattern (app.getAppMetrics + game.city.landmarks.filter(l=>l.root)).
