---
name: hotel-cloture
description: 2026-11-11 site SW of Val d'Anfa roundabout: Codex hotel + curved building placed, Mediterranean wall rebuilt as path generator, modular planted fence; tools/hotel_cloture chain
metadata:
  type: project
---

From the user's annotated top views of comparaisons/vue_haut_valdanfa_mall_20261111 (series continues, see [[go-slow]]).
Chain: tools/hotel_cloture/traits.py (SIFT + longest skeleton path) → plan.py (system python shapely; crossed tile buildings read from assets/casablanca_tiles via place_buildings.read_glb + pieces_of) → textures.py → `blender -b --python build.py [-- hotel immeuble mur cloture zone]` (zone step needs the _palmiers_*.json written by mur/cloture). Outputs assets/hotel_cloture; HOTEL_CLOTURE in main.js. Not in Godot.
Choices: hotel stretched x1.56 to the user's 40 m footprint (looked fine); Mediterranean wall = new path generator (the old 32 m model in planches_20261111 untouched). Gotcha: corniche Ixora scaled ~4x has radius ≈0.68*s — offset shrubs by that or leaves poke through walls; hanging "curtain" instances looked like stray leaves, dropped.
Related: [[six-planches]], [[corniche-mall]].
