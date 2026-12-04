#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
blender -b -t 6 --python tools/azur_hotel_v3/process.py
python3 tools/azur_hotel_v3/prep_textures.py
blender -b -t 6 --python tools/azur_hotel_v3/refine.py
blender -b -t 6 --python tools/azur_hotel_v3/render_affine.py
mkdir -p assets/godot
cp assets/image_models_20261026/azur_hotel_v3/azur_hotel_affine_v3.glb assets/godot/azur_hotel_affine_v3.glb
