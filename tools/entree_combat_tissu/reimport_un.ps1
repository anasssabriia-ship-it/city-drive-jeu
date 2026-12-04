# (2026-11-30) réimport des portières recoupées (coupe générique recalée) : chaine.py B C D F + fiches
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$env:CASA_ETAPES = 'CF'
$env:CASA_PACK_SEUL = $(if ($env:PACK) { $env:PACK } else { 'bmw_m5_f90' })
$env:CASA_CS_SEUL = '-'
Add-Content "$J\reimport.log" "$(Get-Date -Format HH:mm:ss) chaine.py"
& "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/voitures_toutes/chaine.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\reimport_editeur.log" | Out-Null
Add-Content "$J\reimport.log" "$(Get-Date -Format HH:mm:ss) chaine.py fini ($LASTEXITCODE)"
$env:CASA_FICHES_NOMS = $env:CASA_PACK_SEUL
& python -X utf8 C:\dev\game\tools\unreal\voitures_fiches.py *>> "$J\reimport.log"
Add-Content "$J\reimport.log" "$(Get-Date -Format HH:mm:ss) FINI"
