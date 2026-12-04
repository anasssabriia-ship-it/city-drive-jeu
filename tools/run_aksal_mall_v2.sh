#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/aksal_mall_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/aksal_mall_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/aksal_mall_v2/render.py
mkdir -p assets/godot
cp assets/image_models_20261027/buildings_3d_v2/aksal_mall/aksal_mall_3d_v2.glb assets/godot/aksal_mall_v2.glb
