# Zone #24 v8 (2026-11-25, l'utilisateur : « les nouveaux immeubles n'ont pas la texture, je veux qu'ils aient exactement la
# même texture ; réduis un peu le nombre de portes de magasin ; le bas de l'immeuble n'est pas bien fait ; y a toujours ces
# bâtiments, supprime-les et remplace-les ») : îlots du nord-ouest ajoutés à la zone (bâtiments OSM des tuiles vidés,
# immeubles de la corniche gardés), implantation, immeubles d'angle faits de vraies façades v8 (coins.py), manifeste,
# réimport (tuiles et blocs vidés + modules + coins) par lots de 15, réglages des tuiles, instances, construction, captures (jeu8)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$b = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
python tools/zone24/retirer.py
python tools/zone24/implanter.py
$env:CASA_COINS_GROUPES = '3'
& $b -b --python tools/zone24/coins.py *> tools\zone24\coins8.log
(Get-Content tools\zone24\coins8.log | Select-String 'COINS|Traceback|Error:') -join ' | '
python tools/zone24/manifeste.py
Add-Content comparaisons\zone24_20261125\tour.csv "enceinte;-54000;35600;2500;-59000;38000;0`nstation_rue;-55600;33600;180;-58000;35600;350"
python tools/zone24/supprimer_liste.py
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @((Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(','))
"URLS : " + $urls.Count
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\zone24\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone24h_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'supprim' | Measure-Object).Count) + ' supprimés ; ' + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_SUPPRIMER = ''
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres8.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire8.log
Get-Content tools\zone24\construire8.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu8
"FINI"
