#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/pershing_v3/prep_pershing_fidele.py
blender -b -t 4 --python tools/pershing_v3/build_pershing_fidele.py
blender -b -t 6 --python tools/pershing_v3/render_pershing_fidele.py
mkdir -p assets/godot
cp assets/image_models_20261026/pershing_fidele/pershing_fidele/pershing_fidele_3d_v3.glb assets/godot/pershing_fidele_v3.glb
