---
name: city-tile-regen
description: "How to run the full Casablanca tile regeneration (tile_city.py) safely: RAM, duration, logging, what changed on 2026-10-19"
metadata:
  node_type: memory
  type: project
  originSessionId: 99310147-cd13-4ebe-aab0-150b900daebf
  modified: 2026-10-19T14:30:04.719Z
---

Full regen = `blender -b --python-exit-code 1 --python tools/tile_city.py -- ~/Téléchargements/casablanca-morocco-city-and-urban/2025-M-049.fbx assets/casablanca_tiles -900 3950 34.21592712402344 1000` then `python3 tools/hollow_tiles.py assets/casablanca_tiles`, then copy tile_*.glb + tile_*.props.json to ~/mygame (Godot). ~1 h, peaks ~8.5 GB: user must close Brave (ask first; `pkill -x brave`, never `pkill -f` with a word in my own command line).
Run with PYTHONUNBUFFERED=1 so the log is live (FBX/C output still buffered). tile_city imports city_processing.py only after the FBX import (~10 min), so the file can be edited after "override area" appears in the log without affecting the run.
**Never** do shapely ops on the whole city's outline per item (unary_union/buffer(0) on it takes hours): work per 500 m cell, like the roads outline loop.
2026-10-19 additions in city_processing.py: rounded block corners, 297 roundabouts as true circles (find_roundabouts: round hole, no building, no overlap), white edge lines from the curbs + dashed lane circle on rings ≥7 m, yellow lines removed on rings, gardens/lawns/woods rounded (smooth_green, also cut vegetation 1.04M→115k tris), island grass = disk. Outline simplification tried: did not reduce sidewalk triangles (arcs are the cost), reverted.
**How to apply:** for any tile change, verify with top-view renders from the glb (PIL rasterizer scripts) before copying to ~/mygame; backups in game/assets/old/.
2026-10-22: regen done (Claude Code's memory-pressure reaper killed the first run when run as a background task: launch with nohup sh -c ... & instead; Brave closed). road_gaps had applied 0 m2 (the narrow medians ran past the zone, code required containment): city_processing.py now takes the part of narrow holes inside the zone — NOT yet regenerated with it. Pending since 2026-10-19: overrides.json 'road_gaps' (corniche west of Zerktouni, x -632..-1220) + GAP_WIDTH code turn the gap between the two carriageways and the star island in front of the marina corner building into road; applies at the next full regen. Marina corner building added to Godot too (landmarks L22, coverage zones+381 cells) on 2026-10-19.
