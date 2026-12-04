---
name: pc-windows
description: "2026-11-12 move to the new Windows PC — paths (C:\\dev\\game, C:\\dev\\mygame), installed tools, tools/chemins.py, sync.ps1/play.ps1, Windows gotchas"
metadata:
  node_type: memory
  type: project
  originSessionId: b08b1604-0916-430f-b3a9-3db9158a5fa1
  modified: 2026-11-12T00:52:05.280Z
---

Since 2026-11-12 the project lives on a Windows 11 PC (old Linux laptop retired). Memory older than that date uses Linux paths: translate them.
- game: `C:\dev\game` (was ~/Documents/videtics/gitlab/game) ; Godot project: `C:\dev\mygame` (was ~/mygame)
- hardware: RTX 3070 8 GB, 32 GB RAM, i7-9700K (old: RTX 3060 laptop 6 GB, 14 GB RAM) — memory limits in older notes (2048 texture cap in sync, earlyoom, Godot OOM) were sized for the old PC and can be revisited.
- tools: Git + LFS, Node 26 LTS, Python 3.11 (`python`, not `python3`; numpy pillow opencv scipy scikit-image shapely torch CUDA), Blender 5.0.1 (`C:\Program Files\Blender Foundation\Blender 5.0`), Godot 4.7.2 (winget, console exe), KTX-Software 4.3.2 (`C:\Program Files\KTX-Software`, needs the VC++ runtime).
- `game/tools/chemins.py`: single place for GAME, MYGAME, BLENDER, GODOT, TOKTX, FONT (env vars CITY_GAME, CITY_MYGAME, BLENDER, GODOT, TOKTX override). `python tools/chemins.py` checks them.
- Sync/play: `C:\dev\mygame\tools\sync.ps1` / `play.ps1` / double-click `play.cmd` replace sync.sh / play.sh (the .sh are kept for Linux).
- Adapted 2026-11-12: glb_to_ktx2.py, lighten_kit.py, sync_to_game.gd, mygame maj_depuis_jeu.py, visible_faces.py, remove_back_facade.py, glue_to_wall.py, cut_hidden_side.py. The ~90 one-off scripts (run_*_v2.sh, prepare.py of finished buildings, .tap logs) still have Linux paths: fix case by case when needed, using chemins.py.

**Gotchas:** Python on Windows defaults to cp1252 → user env PYTHONUTF8=1 is set, but `python -I` ignores it: add `-X utf8`. Godot's .gitattributes forces LF. npm 11+ blocks install scripts: electron needed `npm install-scripts approve electron`, and its zip extraction silently fails on Node 26 → extract `%LOCALAPPDATA%\electron\Cache\...\electron-v33.4.11-win32-x64.zip` into node_modules/electron/dist and write `electron.exe` in path.txt. Electron already picks the NVIDIA card on Windows (electron/main.cjs, ANGLE d3d11).

Related: [[godot-to-game-workflow]], [[git-github]], [[unreal-migration]].
