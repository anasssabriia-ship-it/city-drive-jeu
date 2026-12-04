#!/bin/sh
# Recuit les modèles allégés flous (tools/affiner_flous/recuire.py) vers $OUT ; le remplacement dans ~/mygame est à part.
OUT="${1:-/tmp/recuit}"; mkdir -p "$OUT"; G="$HOME/mygame"; O="$G/originals"
B="$(dirname "$0")/../../blender-5.0.0-linux-x64/blender"
run() { "$B" -b --python "$(dirname "$0")/recuire.py" -- "$1" "$2" "$OUT/$(basename "$1")" 4096 "$3" 2>&1 | grep -E 'RECUIRE|Error|assert' | sed "s|^|$(basename "$1"): |"; }
run "$G/moderne_light.glb" "$O/Hi3D_Modèle 3D d'Immeuble d'Appartements Moderne Photoréaliste_allparts_20261019_230115.glb" rebuilt
run "$G/vetuste_light.glb" "$O/Hi3D_Modèle 3D d'Appartement Méditerranéen Vétuste Photoréaliste_allparts_20261018_202810.glb" rebuilt
run "$G/urbain_mixte_light.glb" "$O/Hi3D_Modèle 3D de bâtiment urbain mixte photoréaliste_allparts_20261018_044354.glb" rebuilt
run "$G/rangee_light.glb" "$O/Hi3D_Modèle 3D de rangée d'appartements méditerranéens photoréaliste_allparts_20261018_210818.glb" rebuilt
run "$G/oiseaux_light.glb" "$O/Hi3D_Modèle 3D de logement public avec mural d'oiseaux_allparts_20261019_234213.glb" rebuilt
run "$G/mixte_med_light.glb" "$O/Hi3D_Modèle 3D d'immeuble mixte méditerranéen photoréaliste_allparts_20261019_195759.glb" rebuilt
run "$G/angle_cafe_light.glb" "$O/Hi3D_Modèle 3D de bâtiment d'angle avec café et appartements photoréaliste_allparts_20261018_202033.glb" rebuilt
run "$G/Hi3D_Modèle 3D Bloc Urbain Moyen-Orientale Photoréaliste_allparts_20261019_200555.glb" "$O/Hi3D_Modèle 3D Bloc Urbain Moyen-Orientale Photoréaliste_allparts_20261019_200555.glb" pbr_material
