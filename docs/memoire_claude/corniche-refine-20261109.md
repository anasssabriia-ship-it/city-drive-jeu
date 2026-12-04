---
name: corniche-refine-20261109
description: 2026-11-09 corniche Mégarama→Val d'Anfa refinements; new zone options noStreetTrees/cutMarkings, flagWave.js, lods_perimes.py, Washingtonia props, Kosakura moved in Godot
metadata:
  type: project
---

2026-11-09 refinements from the user's annotated screenshots. Each fix and its script is listed in HISTORIQUE.md. Reusable mechanisms added:

- **New zone options in main.js**:
  - `noStreetTrees` [polys] removes map street trees and lawn plants without removing buildings;
  - `cutMarkings` [convex polys] cuts only tile paint (city.js cutHoles skips non-markings meshes).
- **src/flagWave.js** waves flags in the shader (by material name, after landmarkLook). Hotel flags are excluded on purpose.
- **tools/lods_perimes.py [--refaire]**: far LODs (assets/building_lods) go stale whenever a source model is rebuilt. Run it after rebuilding any model that has a far LOD.
- **Corniche palms** are Washingtonia (palm_la_tall_free 25 m), via tools/corniche_palmiers.py.
- **build_route.py**:
  - blue edge lines are snapped 0.35 m from curbs and smoothed over 2 m;
  - the gap at plan points 145-169 is closed.

**Why:** the user refines this coast repeatedly; these mechanisms are the levers for doing it again.
**How to apply:** use cutMarkings rather than cut, which also holes the road. Use noStreetTrees, not noTrees, which needs replace polys, nor clearTrees, which kills our own palms.

Related: [[cafe-vagues]], [[corniche-elargie-parking]], [[git-github]].
