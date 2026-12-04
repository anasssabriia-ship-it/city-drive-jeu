#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/residence_toits_rouges_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/residence_toits_rouges_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/residence_toits_rouges_v2/render.py -- residence_toits_rouges
mkdir -p assets/godot
cp assets/image_models_20261027/buildings_3d_v2/residence_toits_rouges/residence_toits_rouges_3d_v2.glb assets/godot/residence_toits_rouges_v2.glb
