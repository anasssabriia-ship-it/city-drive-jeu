# 2026-11-26 : corrections après les captures zone29/jeu1 et zone24/jeu9 :
#  - tuiles : anciens bâtiments retirés EN ENTIER au bord des zones (retirer.py, plus de morceaux coupés en biais) ;
#  - appartement urbain : panneaux mauves recolorés (recolorer_mauve.py) ;
#  - tour de captures : caméras au milieu de la rue + vues des ruelles de #29/#30.
# Génération, manifeste (inchangé) et listes déjà faits.
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null; $env:CASA_QUARTIERS = $null
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @('assets/zone24/modules/appartement_urbain.glb')
"URLS : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_IMPORT_URLS = ($urls -join ','); $env:CASA_SUPPRIMER = ''
$p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone30_0.log" -PassThru; $p.WaitForExit()
"import : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
$env:CASA_TUILES = 'SM_tile_0__1,SM_tile_1__1,SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres30.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire30.log
Get-Content tools\zone24\construire30.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone29_20261125 jeu2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu10
"FINI"
