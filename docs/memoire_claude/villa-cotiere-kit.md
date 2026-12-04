---
name: villa-cotiere-kit
description: 2026-11-07 coastal villa from the user's sheet = reference model/kit for villa zones; scripts chain, conventions, status
metadata:
  type: project
---
User sheet (~/Téléchargements/Planche de modèle 3D — Villa côtière.png, copied to game tools/villa_cotiere/reference.png) — wants extreme fidelity to the hero view for everything visible from the street; interior not needed. It is THE reference model for villa zones; user asked to take time on each part.
Chain (game repo tools/villa_cotiere/): textures.py (system python) → kit.py (Blender pieces) → build.py [-- --rendus] → compare.py comparaisons/villa_cotiere_<date> ; plants.py → assets/plants/palmier_canaries_{jeune,petit,moyen,grand}.glb + pin_norfolk.glb (lod0/1/2, src/props.js tree_12..16, kinds palm_canary_*_free / pine_norfolk_free).
Frame: x along front street (0..28, corner at 28), y inward, side street along x=28, z0 road, sidewalk 0.16, garden 0.45, house floor 1.0.
**Why:** villa zones will reuse these pieces. **How to apply:** fix in scripts, re-run, compare with compare.py; foliage = dark core texture (_coeur) + leaf-card fringes (key to match the sheet). Not placed in game yet (2026-11-07). Lightened same night: 30k tris, 11 materials (atlases + consolidate() in build.py), far LOD villa_cotiere_loin.glb (6.3k). User preferred the Canary palms over the corniche date palms (tried, reverted); user skips the less-visible items (L-shaped house, rear garden, roof). Related: [[villa-zone]], [[hanout-quartier]], [[3d-generation-playbook]].
