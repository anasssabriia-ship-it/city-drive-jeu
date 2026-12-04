#!/bin/bash
# Reconstruit hotel_val_anfa_claude.glb + rendus de comparaison (Blender -t 4).
set -e
G=$HOME/Documents/videtics/gitlab/game; cd $G
S=${TMPDIR_KEY:-/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/hotel_val_anfa}; mkdir -p $S
B=./blender-5.0.0-linux-x64/blender; D=tools/touche_claude/hotel_val_anfa; O=assets/models_touche_claude/hotel_val_anfa; mkdir -p $O
BUILDING_V2_OUTPUT_ROOT=$S/build $B -b -t 4 --python $D/build.py
cp $S/build/hotel_val_anfa/hotel_val_anfa_3d_v2.glb $O/hotel_val_anfa_claude.glb
$B -b -t 4 --python $D/render.py -- assets/all_new_models_v23/hotel_val_anfa/hotel_val_anfa_3d_v2.glb $S/avant ref
$B -b -t 4 --python $D/render.py -- $O/hotel_val_anfa_claude.glb $S/apres ref tq
python3 -c "from PIL import Image;Image.open('assets/all_new_models_v23/hotel_val_anfa/reference.png').convert('RGB').crop((40,0,960,400)).save('$S/ref_crop.png')"
python3 $D/compose.py $S/ref_crop.png $S/avant_ref.png $S/apres_ref.png $O/comparaison.jpg
cp $S/apres_tq.png $O/apres_trois_quarts.png
