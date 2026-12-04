#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/pershing_hi3d_v3/prep_refinement.py
blender -b -t 6 --python tools/pershing_hi3d_v3/refine.py
blender -b -t 6 --python tools/pershing_hi3d_v3/render_affine.py
mkdir -p assets/godot
cp assets/image_models_20261026/pershing_hi3d_affine/pershing_hi3d_affine.glb assets/godot/pershing_hi3d_affine.glb
