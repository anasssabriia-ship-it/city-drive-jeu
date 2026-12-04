#!/bin/bash
# Tour de diagnostic rapide dans l'éditeur (-game, sans cuisson) : essai_editeur.sh <sous-dossier> [tour.csv] [options...]
D=C:/dev/game/comparaisons/rues_facades_20261201/$1; T=${2:-C:/dev/game/tools/rues_facades/tour_debug.csv}; shift 2
mkdir -p "$D"; rm -f "$D"/*.png
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "C:/dev/Casa/Casa.uproject" -game -windowed -ResX=1600 -ResY=900 -unattended -NoSound -CasaQualite -CasaHeure=16 -CasaTour=$T -CasaTourSortie=$D -CasaTourAttente=25 -abslog=$D/jeu.log "-ExecCmds=r.SetRes 1600x900w,DisableAllScreenMessages,r.MotionBlurQuality 0,fov 80" "$@"
grep -a "\[rue\] cases\|\[tour\] [0-9]" $D/jeu.log | sed 's/.*Display: //' | tail -6
