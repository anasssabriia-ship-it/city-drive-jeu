$env:CASA_IMPORT_URLS = 'assets/grand_chantier/sol_mosquee.glb'
$e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash','-log=import_mosq.log' -PassThru
$p.WaitForExit()
Get-Content C:\dev\game\tools\mur_foret\import_unreal.txt
$env:CASA_TUILES = 'SM_tile_0_0'
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> C:\dev\game\tools\grand_chantier\apres_mosq.log
Get-Content C:\dev\game\tools\grand_chantier\unreal_apres.txt | Select-String "mosquee|absent"
& C:\dev\game\tools\unreal\construire_windows.ps1 *> C:\dev\game\tools\grand_chantier\construire_mosq.log
Set-Location C:\dev\game
python tools/villas_reference/capturer.py comparaisons/grand_chantier_20261124/controle_mosquee jeu
python tools/grand_chantier/planche.py comparaisons/grand_chantier_20261124/controle_mosquee/planche.jpg (Get-ChildItem comparaisons/grand_chantier_20261124/controle_mosquee/jeu/*.jpg).FullName
