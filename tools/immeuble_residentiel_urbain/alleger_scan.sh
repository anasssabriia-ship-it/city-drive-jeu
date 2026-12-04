#!/bin/bash
# Allège un scan Hi3D de bâtiment (2026-12-03) : décimation -> mètres (hauteur) -> sommets soudés + lissage 30° ->
# carte métal/rugosité en JPEG 1024 -> rendus de contrôle.
#   bash tools/immeuble_residentiel_urbain/alleger_scan.sh <dossier_source> <triangles> <hauteur_m> <dossier_rendus>
# (le dossier source contient source.glb ; sortie <dossier_source>/l_<triangles>.glb)
set -e
B="/c/Program Files/Blender Foundation/Blender 5.0/blender.exe"; D=$1; T=$2; H=$3; C=$4; cd /c/dev/game
"$B" -b --python tools/rochers_plage/alleger.py -- $D/source.glb $D/a_$T.glb $T 4096 ${WELD---weld} 2>&1 | grep -E "^  triangles"
"$B" -b --python tools/immeuble_residentiel_urbain/normaliser.py -- $D/a_$T.glb $D/n_$T.glb $H 2>&1 | grep DIMS
"$B" -b --python tools/bureaux_minimaliste/souder.py -- $D/n_$T.glb $D/s_$T.glb 30 2>&1 | grep -iE "^error" || true
python tools/immeuble_residentiel_urbain/repack_textures.py $D/s_$T.glb $D/l_$T.glb Image_1=1024:85 | tail -1
"$B" -b --python tools/immeuble_residentiel_urbain/inspecter.py -- $D/l_$T.glb $C/v_$T 2>&1 | grep TRI
rm -f $D/a_$T.glb $D/n_$T.glb $D/s_$T.glb
