#!/bin/sh
set -eu
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"
if [ -n "${BUILDINGS_V2_BLENDER:-}" ]; then blender_bin=$BUILDINGS_V2_BLENDER
elif [ -x "$repo_root/blender-5.0.0-linux-x64/blender" ]; then blender_bin=$repo_root/blender-5.0.0-linux-x64/blender
elif command -v blender >/dev/null 2>&1; then blender_bin=$(command -v blender)
else printf 'Blender introuvable.\n' >&2; exit 127
fi
python3 tools/pershing_v3/prep_reference.py
"$blender_bin" -b --python-exit-code 1 --python tools/pershing_v3/build_pershing.py
"$blender_bin" -b --python-exit-code 1 --python tools/pershing_v3/render_pershing.py
python3 tools/pershing_v3/validate.py
cp assets/image_models_20261026/pershing_v3/pershing/pershing_3d_v3.glb assets/godot/pershing_v3.glb
