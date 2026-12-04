#!/bin/bash
# Reconstruit le modèle, le rend et assemble la comparaison.  Usage : bash run.sh
set -e
G=/home/videtics/Documents/videtics/gitlab/game; K=michwate_fes
TMP=/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/$K
OUT=$G/assets/models_touche_claude/$K; D=$G/tools/touche_claude/$K; B=$G/blender-5.0.0-linux-x64/blender
mkdir -p $TMP $OUT
mkdir -p $TMP/$K; cp -r $G/assets/all_new_models_v23/$K/{textures,lettering.json,facade_annotations.json} $TMP/$K/
$B -b -t 4 --python $D/build.py -- $TMP 2>&1 | grep -E "EXPORTED|Error|Traceback|line [0-9]" || true
cp $TMP/$K/${K}_3d_v2.glb $OUT/${K}_claude.glb
$B -b -t 4 --python $D/render.py -- $G/assets/all_new_models_v23/$K/${K}_3d_v2.glb $TMP/avant ref 2>&1 | grep RENDERED
$B -b -t 4 --python $D/render.py -- $OUT/${K}_claude.glb $TMP/apres ref tq 2>&1 | grep RENDERED
cp $TMP/apres_tq.png $OUT/apres_trois_quarts.png
python3 $D/compose.py $G/assets/all_new_models_v23/$K/reference.png $TMP/avant_ref.png $TMP/apres_ref.png $OUT/comparaison.jpg
