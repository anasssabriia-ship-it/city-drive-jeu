$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$E = 'C:\dev\game\tools\entree_combat_tissu\essai.ps1'
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
& "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/tissu/unreal_tissu.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\tissu_editeur3.log" | Out-Null
& powershell -ExecutionPolicy Bypass -File $E -Nom combat_apres3 -Opts "-CasaTestCombat" -Max 240
Add-Content "$J\suite5.log" "$(Get-Date -Format HH:mm:ss) FINI"
