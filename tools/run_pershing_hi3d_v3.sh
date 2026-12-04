#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
blender -b -t 6 --python tools/pershing_hi3d_v3/process.py
blender -b -t 6 --python tools/pershing_hi3d_v3/render.py
mkdir -p assets/godot
cp assets/image_models_20261026/pershing_hi3d_v3/pershing_hi3d_v3.glb assets/godot/pershing_hi3d_v3.glb
