#!/bin/sh
set -eu
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$repo_root"
blender_bin=${BUILDINGS_V2_BLENDER:-$repo_root/blender-5.0.0-linux-x64/blender}
opra_glb=${OPRA_HI3D_GLB:-/home/videtics/Images/3DGenerator-fa-ade-moderne-opra-casablancacale-png.glb}
bab_glb=${BAB_ATLAS_HI3D_GLB:-/home/videtics/Images/3DGenerator-hi3d-image-2026-10-26-3-png.glb}
"$blender_bin" -b --python-exit-code 1 --python tools/buildings_image_v3/process_glbs.py -- \
  --item "opra|$opra_glb|assets/image_models_20261026/batiments_v3/references/opra_casablanca.png" \
  --item "bab_atlas|$bab_glb|assets/image_models_20261026/batiments_v3/references/restaurant_bab_atlas.png" \
  --item "eurolux|assets/image_models_20261025/buildings_3d_v2/immeuble_eurolux/immeuble_eurolux_3d_v2.glb|assets/image_models_20261026/batiments_v3/references/eurolux.jpeg"
"$blender_bin" -b --python-exit-code 1 --python tools/buildings_image_v3/render_previews.py
python3 tools/buildings_image_v3/make_comparisons.py
