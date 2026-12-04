#!/bin/bash
# Reproduit la touche Claude de complexe_terrasses (Blender -t 4).
set -e; cd "$(dirname "$0")/../../.."
S=${WORK:-/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/complexe_terrasses}; B=./blender-5.0.0-linux-x64/blender; T=tools/touche_claude/complexe_terrasses; O=assets/models_touche_claude/complexe_terrasses
mkdir -p $O; python3 $T/prepare.py $S/work
$B -b -t 4 --python $T/build.py -- $S/work
cp $S/work/complexe_terrasses/complexe_terrasses_3d_v2.glb $O/complexe_terrasses_claude.glb
$B -b -t 4 --python $T/render.py -- assets/all_new_models_v23/complexe_terrasses/complexe_terrasses_3d_v2.glb $S/old_ref.png ref $S/old_stats.json
$B -b -t 4 --python $T/render.py -- $O/complexe_terrasses_claude.glb $S/new_ref.png ref $S/new_stats.json
$B -b -t 4 --python $T/render.py -- $O/complexe_terrasses_claude.glb $O/apres_trois_quarts.png tq
python3 $T/compose.py $S/old_ref.png $S/new_ref.png $O/comparaison.jpg
