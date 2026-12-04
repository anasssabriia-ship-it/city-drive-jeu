#!/bin/sh
set -eu

task_game_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$task_game_root"

task_building=${1:-all}
case "$task_building" in
    all) task_render_target="" ;;
    calypso) task_render_target="complexe_calypso" ;;
    eurolux) task_render_target="immeuble_eurolux" ;;
    suisse) task_render_target="hotel_suisse" ;;
    *)
        printf 'Usage : %s [all|calypso|eurolux|suisse]\n' "$0" >&2
        exit 2
        ;;
esac

if [ -n "${BUILDINGS_V2_BLENDER:-}" ]; then
    task_blender=$BUILDINGS_V2_BLENDER
elif [ -x "$task_game_root/blender-5.0.0-linux-x64/blender" ]; then
    task_blender="$task_game_root/blender-5.0.0-linux-x64/blender"
elif command -v blender >/dev/null 2>&1; then
    task_blender=$(command -v blender)
else
    printf 'Blender est introuvable. Définis BUILDINGS_V2_BLENDER ou installe blender dans le PATH.\n' >&2
    exit 127
fi

if [ "$task_building" = suisse ]; then
    BUILDING_V2_OUTPUT_ROOT="${BUILDING_V2_OUTPUT_ROOT:-$task_game_root/assets/image_models_20261025/buildings_3d_v2}" \
      python3 tools/prep_hotel_suisse_reference_v2.py
else
    python3 tools/prep_other_buildings_3d_v2.py
    python3 tools/prep_building_material_textures_v2.py
    if [ "$task_building" = all ]; then
        BUILDING_V2_OUTPUT_ROOT="${BUILDING_V2_OUTPUT_ROOT:-$task_game_root/assets/image_models_20261025/buildings_3d_v2}" \
          python3 tools/prep_hotel_suisse_reference_v2.py
    fi
fi

if [ "$task_building" = all ]; then
    "$task_blender" -b --python-exit-code 1 --python tools/build_other_buildings_3d_v2.py
    "$task_blender" -b --python-exit-code 1 --python tools/render_other_buildings_3d_v2.py
else
    "$task_blender" -b --python-exit-code 1 --python tools/build_other_buildings_3d_v2.py -- "$task_building"
    "$task_blender" -b --python-exit-code 1 --python tools/render_other_buildings_3d_v2.py -- "$task_render_target"
fi

if [ "$task_building" = all ] || [ "$task_building" = suisse ]; then
    BUILDING_V2_OUTPUT_ROOT="${BUILDING_V2_OUTPUT_ROOT:-$task_game_root/assets/image_models_20261025/buildings_3d_v2}" \
      python3 tools/compare_hotel_suisse_v2.py
fi
