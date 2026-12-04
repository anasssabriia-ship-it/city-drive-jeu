# Zone #24 v7 (2026-11-25, l'utilisateur : rue droite « trop bien faite, elle doit être comme ça » ; 3 bâtiments bizarres à
# supprimer ; « corrige ce faux bâche » ; couleurs pas uniformes sur les côtés ; immeuble trop avancé sur le trottoir ;
# « essaye de gérer les coins, tu peux générer des immeubles qui ont la même forme du coin ») :
# modules v7 (côtés du modèle de base uniformes, bâche modélisée du rose n°2, tache floue du rose n°6 repeinte) ->
# assets/zone24/modules, implantation (rues droites en v7, façades calées sur le vrai trottoir, coins réservés), immeubles
# d'angle sur mesure (coins.py), manifeste, réimport par lots de 15, réglages des tuiles, instances (anciens bâtiments
# instanciés de la zone retirés), construction, captures (jeu7)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$b = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
Copy-Item assets\zone24\modules_v7\* assets\zone24\modules\ -Force
python tools/zone24/implanter.py
& $b -b --python tools/zone24/coins.py *> tools\zone24\coins7.log
(Get-Content tools\zone24\coins7.log | Select-String 'COINS|Traceback|Error') -join ' | '
python tools/zone24/manifeste.py
Add-Content comparaisons\zone24_20261125\tour.csv "enceinte;-54000;35600;2500;-59000;38000;0`nstation_rue;-55600;33600;180;-58000;35600;350"
python tools/zone24/supprimer_liste.py
$urls = (Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(',')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\zone24\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone24g_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'supprim' | Measure-Object).Count) + ' supprimés ; ' + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_SUPPRIMER = ''
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres7.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire7.log
Get-Content tools\zone24\construire7.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu7
"FINI"
