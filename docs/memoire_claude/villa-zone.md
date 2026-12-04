---
name: villa-zone
description: How the Anfa villa quarter is built (user's villa scans, rows with no gaps, ficus rows, LA palms) and what the user wants from it
metadata:
  type: project
---

Villa quarter of Anfa rebuilt 2026-10-20 evening (the kit villas of tools/build_villas.py were rejected: "ne ressemble pas du tout").
User's wishes: streets lined with big ficus and hedges, villas barely seen ("on voit presque rien"), sometimes only long weathered garden walls; villas side by side with NO gap; never the same villa repeated near another; tall LA (Washingtonia) palms. References: ~/Téléchargements/Gemini_Generated_Image_*.jpeg and captures 2026-10-20 17-57/17-59.

Pipeline (game repo tools/): villa_base.glb (user Hi3D scan, 2 houses on one ~22 m plot) → ~/mygame/tools/rebuild_from_scan.py → villa_variants.py (7 themes after the user's 7 photos villas_sheet.jpeg: wall/house colors, flowers, doors, weathering, heights) → build_villa_models.py (per theme one glb: roots _full/_L/_R + mirrored M, lod0..3, meters, front z=0) + villa_aindiab (prepare_aindiab.py also extracts the LA palm → assets/plants/palm_la.glb) + build_villa_walls.py → plan_villa_rows.py (walks whole street polylines, both sides, plots back to back, walls in gaps, sidewalk ficus every ~8.5 m, palms) → assets/villas/anfa2/zone_villas.json (detailedZones, replace = whole quarter polygon) + zone_villas.props.json (extraProps). Tree: prepare_villa_tree.py (user's arbre_villa.glb: foot clump cut, white patches painted, grey bark, inner crown added). New prop kinds in src/props.js: ficus_villa(_small), palm_la(_tall) (+ _free).
Result: ~1700 villas, 6.7 km walls, 5100 ficus; game ~3.9 GB there.

**Why:** user wants the quarter to look like the real Anfa streets.
**How to apply:** iterate on these scripts (re-run variants → models → rows); Godot does not show detailed zones.

2026-10-20 night fixes (user feedback: walls not joined, white holes in vegetation, more tall palms and no other palm, villas/walls/trees on the road, add flowers on walls like the Gemini oq3 picture): tools/street_mask.py rasterizes the tiles' road/sidewalk meshes (1 m grid, assets/villas/anfa2/street_mask.npz) and plan_villa_rows.py places fronts at the real sidewalk's back edge and never on street cells; neighbours overlap 0.6 m; palms LA only; zone noTrees removes map street trees/scattered palms. White slits = glTF UV-seam split + decimation → weld (remove_doubles) before decimating in build_villa_models.py (NOT for the ficus: welded it collapses into big shards). Flower walls: tools/build_flower_walls.py (kit lumpy masses + bougain photo texture, red/pink/mixed), 60 % of gap walls.
2026-10-20 late: user rejected wall pieces ("crées des murs continus, c'est simple"). Now: plan_villa_rows.py writes wall polylines (zone_villas.walls.json) → tools/build_wall_runs.py makes ONE continuous white wall mesh per run (500 m cells, landmarks via villaZones, noCover so detailed items along them aren't culled by underLandmark); flower_* models = only hedge band + bougainvillea over the wall (no wall box). Plain beige walls removed (user disliked). Lines < 20 m skipped (corner curb arcs); front line smoothed (max over ±12 m).
