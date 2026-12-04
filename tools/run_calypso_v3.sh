#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/calypso_v3/prepare.py
blender -b -t 6 --python tools/calypso_v3/build.py
mkdir -p assets/godot
cp assets/image_models_20261027/calypso_v3/calypso_affine_3d_v3.glb assets/godot/calypso_affine_v3.glb
blender -b -t 6 --python tools/calypso_v3/render.py
