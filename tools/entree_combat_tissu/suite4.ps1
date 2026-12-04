$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$E = 'C:\dev\game\tools\entree_combat_tissu\essai.ps1'
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
& "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/entree_combat_tissu/remplacer_sk2.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\remplacer2.log" | Out-Null
& "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/tissu/unreal_tissu.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\tissu_editeur2.log" | Out-Null
Add-Content "$J\suite4.log" "$(Get-Date -Format HH:mm:ss) editeur fini"
& powershell -ExecutionPolicy Bypass -File $E -Nom combat_apres2 -Opts "-CasaTestCombat" -Max 240
& powershell -ExecutionPolicy Bypass -File $E -Nom apres_bmw5_tissu -Opts "-CasaTest -CasaVoiture=bmw_m5_f90 -CasaTestVueVitre"
& powershell -ExecutionPolicy Bypass -File $E -Nom apres2_cs_vehCar_vehicle03 -Opts "-CasaTest -CasaTestTrafic -CasaTestModele=cs_vehCar_vehicle03 -CasaTestVueVitre"
Add-Content "$J\suite4.log" "$(Get-Date -Format HH:mm:ss) FINI"
