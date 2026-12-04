#!/bin/sh
# Open the standalone viewer of the new GLB.
set -eu
task_game_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
task_preview="$task_game_root/assets/image_models_20261025/commissariat_3d_v2/godot_test"
if command -v godot >/dev/null 2>&1; then
    exec godot --path "$task_preview"
elif command -v godot4 >/dev/null 2>&1; then
    exec godot4 --path "$task_preview"
else
    exec flatpak run --command=godot-bin org.godotengine.Godot --path "$task_preview"
fi
