# (2026-11-30) BMW réimportée (siège recalé) + tissu du t-shirt + essais BMW / combat
$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\entree_combat_tissu\reimport_un.ps1
Add-Content "$J\suite1.log" "$(Get-Date -Format HH:mm:ss) tissu"
& "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/tissu/unreal_tissu.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\tissu_editeur.log" | Out-Null
Add-Content "$J\suite1.log" "$(Get-Date -Format HH:mm:ss) essai bmw"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\entree_combat_tissu\essai.ps1 -Nom apres_bmw2 -Opts "-CasaTest -CasaVoiture=bmw_m5_f90 -CasaTestVueVitre"
Add-Content "$J\suite1.log" "$(Get-Date -Format HH:mm:ss) essai combat"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\entree_combat_tissu\essai.ps1 -Nom combat_avant -Opts "-CasaTestCombat -CasaSansTissu" -Max 240
Add-Content "$J\suite1.log" "$(Get-Date -Format HH:mm:ss) FINI"
