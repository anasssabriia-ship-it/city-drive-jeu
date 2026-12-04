$ErrorActionPreference = 'Continue'
Set-Location C:\dev\game
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_SEULS = (Get-Content tools/clotures_villas/seuls_trottoirs.txt -Raw).Trim()
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/clotures_villas/importer_unreal.py -unattended -nosplash -nullrhi *> tools\grand_chantier\import_villas_F.log
Remove-Item Env:CASA_SEULS
"villas : " + (Select-String -Path tools\grand_chantier\import_villas_F.log -Pattern "RATÉ|RAT" | Measure-Object).Count + " ratés"
$env:CASA_IMPORT_URLS = 'tuiles/tile_-4_-1.glb,tuiles/tile_-3_-1.glb,assets/grand_chantier/chaussee_A5.glb'
$env:CASA_SUPPRIMER = 'SM_grand_chantier_chaussee_A4,SM_grand_chantier_terre_plein_12,SM_grand_chantier_terre_plein_15,SM_morocco_mall_mall'
$p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash','-log=import_F.log' -PassThru; $p.WaitForExit()
Get-Content tools\mur_foret\import_unreal.txt
Remove-Item Env:CASA_SUPPRIMER
$env:CASA_REPOSER = 'assets/godot/aksal_mall_3d_v2.glb'
$p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/grand_chantier/reposer_reperes.py"','-unattended','-nosplash','-log=reposer_F.log' -PassThru; $p.WaitForExit()
Get-Content tools\grand_chantier\reposer_reperes.txt
$env:CASA_TUILES = 'SM_tile__4__1,SM_tile__3__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\grand_chantier\apres_F.log
Get-Content tools\grand_chantier\unreal_apres.txt | Select-String "A5|Traceback"
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\grand_chantier\construire_F.log
Get-Content tools\grand_chantier\construire_F.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/grand_chantier_20261124/controle_F jeu
python tools/grand_chantier/planche.py comparaisons/grand_chantier_20261124/controle_F/planche.jpg (Get-ChildItem comparaisons/grand_chantier_20261124/controle_F/jeu/*.jpg | Select-Object -First 6).FullName
python tools/grand_chantier/planche.py comparaisons/grand_chantier_20261124/controle_F/planche2.jpg (Get-ChildItem comparaisons/grand_chantier_20261124/controle_F/jeu/*.jpg | Select-Object -Skip 6).FullName
"FINI"
