#!/bin/sh
set -eu
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"
output_root=${BUILDING_V2_OUTPUT_ROOT:-$repo_root/assets/image_models_20261026/hotel_suisse_v3}
export BUILDING_V2_OUTPUT_ROOT="$output_root"
export BUILDING_PIPELINE_VERSION=v3
if [ -n "${BUILDINGS_V2_BLENDER:-}" ]; then
    blender_bin=$BUILDINGS_V2_BLENDER
elif [ -x "$repo_root/blender-5.0.0-linux-x64/blender" ]; then
    blender_bin=$repo_root/blender-5.0.0-linux-x64/blender
elif command -v blender >/dev/null 2>&1; then
    blender_bin=$(command -v blender)
else
    printf 'Blender introuvable. Définis BUILDINGS_V2_BLENDER ou installe blender dans le PATH.\n' >&2
    exit 127
fi
python3 tools/hotel_suisse_v3/prep_reference.py
"$blender_bin" -b --python-exit-code 1 --python tools/hotel_suisse_v3/build_hotel_suisse.py
BUILDING_V2_NO_STUDIO_GROUND=1 "$blender_bin" -b --python-exit-code 1 --python tools/hotel_suisse_v3/render.py -- hotel_suisse
python3 tools/hotel_suisse_v3/compare.py
