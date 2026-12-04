#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/val_anfa_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/val_anfa_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/val_anfa_v2/render.py
mkdir -p assets/godot
cp assets/image_models_20261027/buildings_3d_v2/hotel_val_anfa/hotel_val_anfa_3d_v2.glb assets/godot/hotel_val_anfa_v2.glb
