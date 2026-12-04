#!/bin/bash
# Étape nuit : tour rapide dans l'éditeur (-game, sans cuisson) : essai_editeur.sh <sous-dossier> <heure> <tour.csv> [options...]
D=C:/dev/game/comparaisons/nuit_20261201/essais/$1; H=$2; T=$3; shift 3
mkdir -p "$D"; rm -f "$D"/*.png
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "C:/dev/Casa/Casa.uproject" -game -windowed -ResX=1600 -ResY=900 -unattended -NoSound -CasaQualite -CasaSansVie -CasaHeure=$H -CasaTour=$T -CasaTourSortie=$D -CasaTourAttente=14 -abslog=$D/jeu.log "-ExecCmds=r.SetRes 1600x900w,DisableAllScreenMessages,r.MotionBlurQuality 0,fov 80" "$@"
grep -a "\[nuit\]\|\[tour\] [0-9]" $D/jeu.log | sed 's/.*Display: //' | tail -12
