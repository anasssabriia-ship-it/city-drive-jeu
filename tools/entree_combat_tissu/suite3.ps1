$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$E = 'C:\dev\game\tools\entree_combat_tissu\essai.ps1'
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
& "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/entree_combat_tissu/remplacer_sk.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\remplacer.log" | Out-Null
Add-Content "$J\suite3.log" "$(Get-Date -Format HH:mm:ss) remplacer fini"
& "$UE\Build\BatchFiles\Build.bat" CasaEditor Win64 Development '-Project=C:\dev\Casa\Casa.uproject' -WaitMutex *> "$J\compilation3.log"
Add-Content "$J\suite3.log" "$(Get-Date -Format HH:mm:ss) compilation ($LASTEXITCODE)"
& powershell -ExecutionPolicy Bypass -File $E -Nom combat_apres -Opts "-CasaTestCombat" -Max 240
& powershell -ExecutionPolicy Bypass -File $E -Nom combat_apres_sans_tissu -Opts "-CasaTestCombat -CasaSansTissu" -Max 240
& powershell -ExecutionPolicy Bypass -File $E -Nom apres_bmw4_tissu -Opts "-CasaTest -CasaVoiture=bmw_m5_f90 -CasaTestVueVitre"
Add-Content "$J\suite3.log" "$(Get-Date -Format HH:mm:ss) FINI"
