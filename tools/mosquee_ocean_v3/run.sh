#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
out=assets/image_models_20261030/mosquee_ocean_v3
blender=./blender-5.0.0-linux-x64/blender
python3 tools/mosquee_ocean_v3/prepare.py
"$blender" -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/build.py -- silhouette > "$out/build_silhouette.log" 2>&1
"$blender" -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/render.py -- silhouette > "$out/render_silhouette.log" 2>&1
# Review gris_reference.png against the reference before proceeding to the
# facade stage. The first approved massing is retained in silhouette.blend.
"$blender" -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/build.py -- final > "$out/build_final.log" 2>&1
"$blender" -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/render.py -- final > "$out/render_final.log" 2>&1
"$blender" -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/render.py -- context > "$out/render_context.log" 2>&1
"$blender" -b --threads 4 --python-exit-code 1 --python tools/mosquee_ocean_v3/validate.py > "$out/validation.log" 2>&1
python3 tools/mosquee_ocean_v3/finish.py
