#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/west_la_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/west_la_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/west_la_v2/render.py
python3 tools/west_la_v2/package.py
