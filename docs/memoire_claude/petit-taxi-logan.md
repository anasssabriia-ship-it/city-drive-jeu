---
name: petit-taxi-logan
description: 2026-11-09 red Casablanca petit taxi from a Sketchfab Dacia Logan; tools/taxi_marocain chain, traffic far-model glass gotcha
metadata:
  type: project
---
Petit taxi = Dacia Logan (Sketchfab, CC BY 4.0) made red with roof rack + PETIT TAXI/TAXI sign: `tools/taxi_marocain/logan_textures.py` then `blender -b --python tools/taxi_marocain/logan_taxi.py` → `assets/traffic/petit_taxi.glb`, traffic family `{urls, keepColors:true}` in src/main.js.

The user stopped my first attempt (rebuilding an AI-generated 600k-tri Sandero from their sheet) and asked for the simpler Logan repaint instead.

**Why:** traffic models have gotchas found here.
**How to apply:** for any new traffic car, name wheel nodes WheelFL/FR/RL/RR (else carGltf may treat roof/hood islands as wheels), and put the glass object first in the glb (traffic.js farModel gives all transparent parts the first transparent material). Brand marks are removed per [[git-github]]-era rule (no real logos). Probe in game: spawn near player with families restricted, force `car.near.visible`.

Grand taxi blanc (Dacia Lodgy, AI model from the user) done the same day: tools/taxi_blanc (decime.py → vues.py → prep.py → build.py) → assets/traffic/grand_taxi.glb, weight 2 (petit taxi 3.5). Method that worked for AI car meshes: decimate, split faces into real materials by texture color + position, cut wheels by cylinders, repaint texture per texel from 3D position (band, emblem, plates, logo). Gotchas: clear the imported material slot first; paint material name must contain "body" (traffic.js paint pick), else far LOD turns grey; AI front/rear normals unreliable.
