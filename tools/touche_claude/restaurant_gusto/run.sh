#!/bin/bash
# Reproduit la touche Claude du Restaurant Gusto. Usage : run.sh <dossier_temporaire>
set -e
G=$(cd "$(dirname "$0")/../../.." && pwd); H=$(cd "$(dirname "$0")" && pwd); TMP=${1:?dossier temporaire}
B=$G/blender-5.0.0-linux-x64/blender; D=$G/assets/models_touche_claude/restaurant_gusto; mkdir -p "$D" "$TMP"
BUILDING_V2_OUTPUT_ROOT="$TMP/build" "$B" -b -t 4 --python "$H/build.py"
cp "$TMP/build/restaurant_gusto/restaurant_gusto_3d_v2.glb" "$D/restaurant_gusto_claude.glb"
SAMPLES=48 "$B" -b -t 4 --python "$H/render.py" -- "$D/restaurant_gusto_claude.glb" "$TMP/after" ref tq
SAMPLES=48 "$B" -b -t 4 --python "$H/render.py" -- "$G/assets/all_new_models_v23/restaurant_gusto/restaurant_gusto_3d_v2.glb" "$TMP/before" ref
python3 "$H/compose.py" "$G/assets/all_new_models_v23/restaurant_gusto/reference.png" "$TMP/before_ref.png" "$TMP/after_ref.png" "$D/comparaison.jpg"
cp "$TMP/after_tq.png" "$D/apres_trois_quarts.png"
"$B" -b -t 4 --python "$H/stats.py" -- "$G/assets/all_new_models_v23/restaurant_gusto/restaurant_gusto_3d_v2.glb" "$D/restaurant_gusto_claude.glb" | grep STATS
