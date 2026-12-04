Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/tram_usages.py -unattended -nosplash -nullrhi *> tools\grand_chantier\tram_G.log
Get-Content tools\unreal\tram_usages.txt
$env:CASA_IMPORT_URLS = 'assets/godot/mixte_med_light.glb'
$p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash','-log=import_G.log' -PassThru; $p.WaitForExit()
Get-Content tools\mur_foret\import_unreal.txt
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/insp_bouarfa.py -unattended -nosplash -nullrhi *> $null
Get-Content tools\grand_chantier\bouarfa.txt
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\grand_chantier\construire_G.log
Get-Content tools\grand_chantier\construire_G.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/tram_20261124 apres
python tools/grand_chantier/planche.py comparaisons/tram_20261124/planche_apres.jpg (Get-ChildItem comparaisons/tram_20261124/apres/*.jpg).FullName
python tools/villas_reference/capturer.py comparaisons/bouarfa_20261124 apres
python tools/grand_chantier/planche.py comparaisons/bouarfa_20261124/planche_apres.jpg (Get-ChildItem comparaisons/bouarfa_20261124/apres/*.jpg).FullName
"FINI"
