#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/ilot_residentiel_chantier_v2/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2/build.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2/render.py
python3 tools/ilot_residentiel_chantier_v2/finish.py
