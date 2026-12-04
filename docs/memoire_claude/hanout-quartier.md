---
name: hanout-quartier
description: 2026-11-05 reusable Moroccan neighbourhood shop (hanout) model built from the user's concept sheet — single-atlas method, Real-ESRGAN upscale, scripts and status
metadata:
  type: project
---

User gave a concept sheet (~/Téléchargements/Planche architecturale du hanout marocain.png, copied to game tools/hanout/reference.png) and wants a "trop parfait" hanout reused MANY times in the city.
Method: tools/upscale_x4.py (Real-ESRGAN x4plus, RRDBNet rewritten, weights ~/tools/realesrgan/, 18 s on the 3060) -> reference_x4.png; tools/hanout/prepare.py cuts/straightens elements (PIL QUAD, coords in reference.png px) + draws paving/awning/crates/shutter/swatches into ONE 2048 atlas (assets/hanout/atlas.jpg, tools/hanout/atlas.json); tools/hanout/build.py (bmesh, every face UV'd into the atlas, solid colours = 32 px swatches) -> assets/hanout/hanout.glb, 1 material = 1 draw call per copy, ~8k tris, 7.5 x 4.5 m, facade -Y, z 0 = road, sidewalk top 0.18.
Gotchas: gridded zooms of the sheet — read coordinates from the grid LABELS (I misread y twice); sample() colours from the sheet were often wrong spots -> explicit RGB swatches. Real brands (Coca-Cola) replaced by generic "Cola".
Also 2026-11-05: earlier generic gas cage tools/cage_gaz/build.py (user rejected: wanted the Sketchfab paid "noai" model copied — declined, suggested buying).
Status: not placed in game yet; next = where to place + variants (sign/awning colours) per user. Related: [[landmark-from-picture]], [[3d-generation-playbook]].
2026-11-05 same method for a modern café (tools/cafe_moderne/, assets/cafe_moderne/cafe_moderne.glb, 7.2k tris): 3 materials = cafe_atlas, cafe_lumieres (emissive = atlas: lit interior photo, letters, downlights, wall lamps), cafe_feuillage (drawn leaves PNG, alpha ROUND + DITHERED -> MASK). 3D "Café" = Blender text (DejaVuSans-BoldOblique) converted + remapped into the facade plane; GOTCHA: converted text already has a UV layer -> remove it before adding, else join keeps the wrong one (letters grey). Cup = line-art poly_tube. Sheet views disagree on proportions -> front elevation is the authority (8.6 x 5 x 3.85 m).
