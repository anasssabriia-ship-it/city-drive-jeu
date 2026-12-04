#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
python3 tools/touche_claude/halle_dents_de_scie/prepare.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/halle_dents_de_scie/build.py -- --volumes
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/halle_dents_de_scie/render.py -- --volumes
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/halle_dents_de_scie/build.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/halle_dents_de_scie/validate.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/halle_dents_de_scie/render.py
python3 tools/touche_claude/halle_dents_de_scie/package.py
