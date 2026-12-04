---
name: batiments-flous
description: 2026-11-11 blurry-building pass — causes (poor UV packing of rebuilt Hi3D scans, sync.sh 2048 cap), tools/affiner_flous (inventaire, recuire, agrandir_glb, comparer), what was done/skipped
metadata:
  type: project
---

Tools in game/tools/affiner_flous: inventaire.py (px/m × detail ranking of Godot-added models; same for main.js landmarks), recuire.py (same mesh, new packed UVs, bake colour+normal from the 8192 Hi3D original in ~/mygame/originals, then Real-ESRGAN deblur; OptiX ~90 s/building), agrandir_glb.py (ESRGAN ×4 small textures in place, geometry bytes unchanged; --couleur-seule), comparer.sh / rendu.py (Workbench before/after at game 2048).
Gotchas: torch lives in ~/anaconda3/bin/python3 (not /usr/bin; strip PYTHON* env when called from Blender); bake rays scaled to the SCAN size; models whose walls were rebuilt outside the scan (Bloc Urbain Moyen-Oriental) bake black → skip; flat-colour Codex models (Bellevue, orange) score "blurry" but gain nothing; Codex pad_atlases.py restores its backup of angle_cafe/marocain unless the backup in render-backups/scene_quality_20261109 is removed.
Not done: elhank_light (no source scan), marocain (already 56 %), raising more models to 4096 in game (VRAM ~+20 MB per texture). Next tier = rebuild worst scans from photos ("touche Claude").
Related: [[godot-to-game-workflow]], [[touche-claude-buildings]], [[unreal-migration]].
