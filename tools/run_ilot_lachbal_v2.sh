#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/ilot_lachbal_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_lachbal_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_lachbal_v2/render.py
mkdir -p assets/godot
cp assets/image_models_20261027/buildings_3d_v2/ilot_commercial_lachbal/ilot_commercial_lachbal_3d_v2.glb assets/godot/ilot_commercial_lachbal_v2.glb
