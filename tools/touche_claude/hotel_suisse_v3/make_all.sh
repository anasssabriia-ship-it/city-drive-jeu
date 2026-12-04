#!/bin/bash
# Reconstruit le GLB Claude + rendus + comparaison (hotel_suisse_v3)
set -e
G=/home/videtics/Documents/videtics/gitlab/game; cd $G
B=$G/blender-5.0.0-linux-x64/blender; T=$G/tools/touche_claude/hotel_suisse_v3
S=${TMPDIR_HS:-/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/hotel_suisse_v3}; mkdir -p $S
SRC=assets/all_new_models_v23/hotel_suisse_v3/hotel_suisse_3d_v3.glb
D=assets/models_touche_claude/hotel_suisse_v3; OUT=$D/hotel_suisse_v3_claude.glb
$B -b -t 4 --python $T/improve.py -- $SRC $OUT | grep -E "RECOLOR|TRIS"
$B -b -t 4 --python $T/render_view.py -- $SRC $S/before_ref.png ref 1000 | grep Saved
$B -b -t 4 --python $T/render_view.py -- $OUT $S/after_ref.png ref 1000 | grep Saved
$B -b -t 4 --python $T/render_view.py -- $OUT $S/tq.png tq 1400 | grep Saved
python3 -c "from PIL import Image;im=Image.open('$S/tq.png');bg=Image.new('RGBA',im.size,(250,250,250,255));bg.alpha_composite(im);bg.convert('RGB').save('$D/apres_trois_quarts.png')"
python3 $T/compose.py assets/all_new_models_v23/hotel_suisse_v3/reference.png $S/before_ref.png $S/after_ref.png $D/comparaison.jpg
