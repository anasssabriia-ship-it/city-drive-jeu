#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/complexe_terrasses_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/complexe_terrasses_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/complexe_terrasses_v2/render.py
cp assets/image_models_20261027/buildings_3d_v2/complexe_terrasses/complexe_terrasses_3d_v2.glb assets/godot/complexe_terrasses_v2.glb
