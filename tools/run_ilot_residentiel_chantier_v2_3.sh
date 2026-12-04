#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/ilot_residentiel_chantier_v2_3/annotate.py
python3 tools/ilot_residentiel_chantier_v2_3/prepare.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2_3/build.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2_3/render.py
blender -b -t 6 --python-exit-code 1 --python tools/ilot_residentiel_chantier_v2_3/compare_previous.py
python3 tools/ilot_residentiel_chantier_v2_3/finish.py
