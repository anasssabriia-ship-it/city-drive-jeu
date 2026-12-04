# Zone #24 v6 (2026-11-25, liste de l'utilisateur « à garder 1 2 3 4 5 6 7 9 10 13 17 19 20 21 (il faut fermer ces côtés) » +
# modèle de base agentic (2) texturé) : modules v6 -> assets/zone24/modules, implantation (profondeur jamais sous x 0,7,
# appartement urbain dans les îlots profonds), manifeste, acteurs des modules retirés supprimés, réimport par lots de 15,
# réglages des tuiles, instances, construction, captures (jeu6)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path assets\zone24\modules_v5)) { Copy-Item assets\zone24\modules assets\zone24\modules_v5 -Recurse }
Copy-Item assets\zone24\modules_v6\* assets\zone24\modules\ -Force
python tools/zone24/implanter.py
python tools/zone24/manifeste.py
Add-Content comparaisons\zone24_20261125\tour.csv "enceinte;-54000;35600;2500;-59000;38000;0`nstation_rue;-55600;33600;180;-58000;35600;350"
python tools/zone24/supprimer_liste.py
$urls = (Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(',')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\zone24\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone24f_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprimé' | Measure-Object).Count) + ' lignes RATÉ/Traceback/supprimé ; ' + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_SUPPRIMER = ''
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres6.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire6.log
Get-Content tools\zone24\construire6.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu6
"FINI"
