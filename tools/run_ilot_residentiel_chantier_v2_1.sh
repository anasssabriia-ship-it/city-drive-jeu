#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/ilot_residentiel_chantier_v2_1/annotate.py
python3 tools/ilot_residentiel_chantier_v2_1/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2_1/build.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2_1/render.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2_1/compare_previous.py
python3 tools/ilot_residentiel_chantier_v2_1/finish.py
