#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/pershing_v3/prep_pershing_fidele.py
blender -b -t 4 --python tools/pershing_v3/build_pershing_vraie_3d.py
blender -b -t 6 --python tools/pershing_v3/render_pershing_vraie_3d.py
mkdir -p assets/godot
cp assets/image_models_20261026/pershing_vraie_3d/pershing_vraie_3d/pershing_vraie_3d_3d_v3.glb assets/godot/pershing_vraie_3d_v3.glb
