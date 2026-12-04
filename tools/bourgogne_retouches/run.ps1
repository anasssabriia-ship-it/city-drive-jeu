# Bourgogne (2026-11-26) : chaîne Unreal des retouches de l'utilisateur (annotations #1..#18), après la capture HD de la ville.
# Attend que la capture HD (tools/carte_hd/ville.py) soit finie, puis : manifeste, liste des acteurs à supprimer, import par lots,
# réglages des tuiles, instances, construction, captures (comparaisons/bourgogne_20261126/jeu1).
Set-Location C:\dev\game
while (-not (Select-String -Path tools\carte_hd\ville.log -Pattern 'PUBLI|ARR' -Quiet)) { Start-Sleep -Seconds 60 }
while (Get-Process Casa -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null
$env:CASA_QUARTIERS = 'zone24'; python tools/zone24/manifeste.py
Add-Content comparaisons\zone24_20261125\tour.csv "enceinte;-54000;35600;2500;-59000;38000;0`nstation_rue;-55600;33600;180;-58000;35600;350"
$env:CASA_QUARTIERS = $null
python tools/zone24/supprimer_liste.py
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @((Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @('assets/enceinte_25_28/enceinte.glb')
$urls = $urls | Select-Object -Unique
"URLS : " + $urls.Count + ' : ' + ($urls -join ' ')
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\zone24\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=bourgogne_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'supprim' | Measure-Object).Count) + ' supprimés ; ' + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_SUPPRIMER = ''; $env:CASA_IMPORT_URLS = ''
$env:CASA_TUILES = 'SM_tile_0__1,SM_tile_1__1,SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\bourgogne_retouches\apres.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\bourgogne_retouches\construire.log
Get-Content tools\bourgogne_retouches\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bourgogne_20261126 jeu1
"FINI"
