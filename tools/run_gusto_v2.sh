#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/gusto_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/gusto_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/gusto_v2/render.py -- restaurant_gusto
mkdir -p assets/godot
cp assets/image_models_20261027/buildings_3d_v2/restaurant_gusto/restaurant_gusto_3d_v2.glb assets/godot/restaurant_gusto_v2.glb
