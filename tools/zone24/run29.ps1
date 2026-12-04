# Zones #29 et #30 (2026-11-25, l'utilisateur : « quand t'auras fini, je veux que tu fasses la même chose pour la zone 29 et
# 30 » ; « s'il n'y a plus d'espace supprime ce qui ne sert à rien et continue, je serai absent ») : même méthode que la
# zone #24 (tools/zone24, zones.json). Refait aussi la zone #24 (sol réel des façades 6e85, portes / rideaux des immeubles
# d'angle jusqu'au trottoir, îlots étroits en une rangée). Bâtiments OSM vidés (union des zones), rangées, immeubles d'angle
# en vraies façades v8, manifeste multi-zones, réimport par lots de 15, réglages des tuiles, instances, construction,
# captures (comparaisons/zone29_20261125/jeu1, comparaisons/zone24_20261125/jeu9)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$b = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
python tools/zone24/retirer.py
python tools/zone24/implanter.py
New-Item -ItemType Directory -Force assets\zone29 | Out-Null
python tools/zone24/implanter.py comparaisons/zone29_20261125/zone29.json assets/zone29
$env:CASA_COINS_GROUPES = '3'
& $b -b --python tools/zone24/coins.py *> tools\zone24\coins24.log
(Get-Content tools\zone24\coins24.log | Select-String 'COINS|Traceback|Error:') -join ' | '
$env:CASA_COINS = 'C:/dev/game/assets/zone29/coins.json'; $env:CASA_COINS_OUT = 'C:/dev/game/assets/zone29/coins/'
& $b -b --python tools/zone24/coins.py *> tools\zone24\coins29.log
(Get-Content tools\zone24\coins29.log | Select-String 'COINS|Traceback|Error:') -join ' | '
$env:CASA_COINS = ''; $env:CASA_COINS_OUT = ''
$env:CASA_QUARTIERS = 'zone24,zone29'
python tools/zone24/manifeste.py
$env:CASA_QUARTIERS = ''
python tools/zone24/supprimer_liste.py
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @((Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(','))
"URLS : " + $urls.Count + ' : ' + ($urls -join ' ')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\zone24\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone29_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'supprim' | Measure-Object).Count) + ' supprimés ; ' + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_SUPPRIMER = ''
$env:CASA_TUILES = 'SM_tile_0__1,SM_tile_1__1,SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres29.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire29.log
Get-Content tools\zone24\construire29.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone29_20261125 jeu1
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu9
"FINI"
