---
name: six-planches
description: 2026-11-11 six assets from the user's sheets (fences, Gazelle entrance, stairs, Mediterranean wall, green fence, ruined bridge) built in tools/touche_claude/planches_20261111, not placed yet
metadata:
  type: project
---
The user sent 6 sheets (~/Images/3d_chatgpt_à_faire_game/) to model "avec une grosse précision" and put in the game later. Built 2026-11-11 with tools/touche_claude/planches_20261111/build.py (one function per asset, `-- cloture|gazelle|escalier|mur|grillage|pont`), textures.py (procedural/cropped), vue.py/zoom.py (framed renders), Codex's render.py for validation. Outputs assets/models_touche_claude/<key>/<key>_claude.glb. Same day I also finished Codex's 3 buildings (go_deep_chantier v2, immeuble_courbe v2, hotel sign) in tools/touche_claude/trois_planches_20261111.

**Why:** next step is placing them in the city (ask the user where) and maybe LODs.
**How to apply:** gotchas: Model.text bevel on script fonts explodes triangles (use bevel=0, resolution=3); hand-built meshes need outward normals (planches common.py export does normals_make_consistent); avoid coplanar overlapping pieces (rendered black); Codex's render.py ray checks only see its own group-name prefixes -> give checks an only_group; perspective crops from sheets make kaleidoscope textures when mirrored -> generate instead. Fonts Satisfy (Apache) / Kaushan Script (OFL) in planches_20261111/polices.
