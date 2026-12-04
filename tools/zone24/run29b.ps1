# Reprise de run29.ps1 à l'import (2026-11-25 : la 1re passe a échoué à l'import, la variable CASA_ZONE de la chaîne
# était prise par tools/unreal/import_ville.py ; génération, manifeste et listes déjà faits et bons)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null; $env:CASA_QUARTIERS = $null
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
