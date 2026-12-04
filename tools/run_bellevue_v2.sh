#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/bellevue_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/bellevue_v2/build.py
export BUILDING_V2_OUTPUT_ROOT="$PWD/assets/image_models_20261027/buildings_3d_v2"
export BUILDING_V2_NO_STUDIO_GROUND=1
blender -b -t 6 --python-exit-code 1 --python tools/render_other_buildings_3d_v2.py -- hotel_bellevue
cp "$BUILDING_V2_OUTPUT_ROOT/hotel_bellevue/hotel_bellevue_3d_v2.glb" assets/godot/hotel_bellevue_v2.glb
