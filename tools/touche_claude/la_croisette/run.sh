#!/bin/bash
# Reproduit la touche Claude de La Croisette. Usage : run.sh <dossier_temporaire>
set -e
G=$(cd "$(dirname "$0")/../../.." && pwd); H=$(dirname "$0"); TMP=${1:?dossier temporaire}
B=$G/blender-5.0.0-linux-x64/blender; D=$G/assets/models_touche_claude/la_croisette; mkdir -p "$D"
python3 "$H/prepare.py" "$TMP/build"
BUILDING_V2_OUTPUT_ROOT="$TMP/build" "$B" -b -t 4 --python "$H/build.py"
cp "$TMP/build/la_croisette/la_croisette_3d_v2.glb" "$D/la_croisette_claude.glb"
SAMPLES=48 "$B" -b -t 4 --python "$H/render.py" -- "$D/la_croisette_claude.glb" "$TMP/after" ref tq
SAMPLES=48 "$B" -b -t 4 --python "$H/render.py" -- "$G/assets/all_new_models_v23/la_croisette/la_croisette_3d_v2.glb" "$TMP/before" ref
python3 -c "import cv2,sys;im=cv2.imread(sys.argv[1]);cv2.imwrite(sys.argv[2],im[0:445,1000:1774])" "$G/assets/all_new_models_v23/la_croisette/reference.png" "$TMP/ref_panel.png"
python3 "$H/compose.py" "$TMP/ref_panel.png" "$TMP/before_ref.png" "$TMP/after_ref.png" "$D/comparaison.jpg"
cp "$TMP/after_tq.png" "$D/apres_trois_quarts.png"
