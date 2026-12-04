#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
python3 tools/touche_claude/kosakura/prepare.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/kosakura/build.py -- --volumes
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/kosakura/render.py -- --volumes
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/kosakura/build.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/kosakura/validate.py
blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/kosakura/render.py
python3 tools/touche_claude/kosakura/package.py
