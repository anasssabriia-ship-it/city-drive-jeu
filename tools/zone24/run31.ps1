# 2026-11-26 : modules recalés (tools/zone24/recaler_modules.py : les modules « base » avançaient de 4,5 m sur le trottoir,
# l'appartement urbain était 6 m en retrait) + îlots étroits en rangées v7 dos à dos (implanter.py, déjà relancé pour #24 et
# #29/#30) -> immeubles d'angle refaits, manifeste, réimport, instances, construction, captures (zone29 jeu3, zone24 jeu11).
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$b = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$env:CASA_ZONE = $null
$env:CASA_COINS_GROUPES = '3'; $env:CASA_COINS = ''; $env:CASA_COINS_OUT = ''
& $b -b --python tools/zone24/coins.py *> tools\zone24\coins24.log
(Get-Content tools\zone24\coins24.log | Select-String 'COINS|Traceback|Error:') -join ' | '
$env:CASA_COINS = 'C:/dev/game/assets/zone29/coins.json'; $env:CASA_COINS_OUT = 'C:/dev/game/assets/zone29/coins/'
& $b -b --python tools/zone24/coins.py *> tools\zone24\coins29.log
(Get-Content tools\zone24\coins29.log | Select-String 'COINS|Traceback|Error:') -join ' | '
$env:CASA_COINS = ''; $env:CASA_COINS_OUT = ''
$env:CASA_QUARTIERS = 'zone24'; python tools/zone24/manifeste.py
Add-Content comparaisons\zone24_20261125\tour.csv "enceinte;-54000;35600;2500;-59000;38000;0`nstation_rue;-55600;33600;180;-58000;35600;350"
$env:CASA_QUARTIERS = 'zone24,zone29'; python tools/zone24/manifeste.py
Add-Content comparaisons\zone29_20261125\tour.csv "ruelle;67890;19997;190;66769;23837;320`nruelle_b;67890;19997;190;69011;16157;320`nruelles_haut;68000;31800;6000;68000;22800;0"
$env:CASA_QUARTIERS = $null
python tools/zone24/supprimer_liste.py
$urls = @((Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(','))
"URLS : " + $urls.Count + ' : ' + ($urls -join ' ')
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\zone24\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone31_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'supprim' | Measure-Object).Count) + ' supprimés ; ' + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_SUPPRIMER = ''; $env:CASA_IMPORT_URLS = ''
$env:CASA_TUILES = 'SM_tile_0__1,SM_tile_1__1,SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres31.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire31.log
Get-Content tools\zone24\construire31.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone29_20261125 jeu3
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu11
"FINI"
