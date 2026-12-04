# Îlot « le Back » au repère #16 (2026-12-04 soir) : chaîne Unreal. Déjà faits : construire.py (Blender), plan16.py,
# placer16.py, zones.json (+ ilot_le_back), retirer.py, manifeste.py. Reprend aussi les 3 lots perdus (mémoire) et la tuile
# -1_-2 des indépendants de tools/zerktouni_ouest/run.ps1.
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\ilot_le_back\run.ps1 *> C:\dev\game\tools\ilot_le_back\run.log"'}
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @((Get-Content tools\zone24\urls_modules.txt -Raw).Trim().Split(',') | Where-Object { $_ })
$urls = @($urls | Select-Object -Unique)
$filtre = @(python tools/mur_foret/empreintes.py ($urls -join ','))
$urls = @(($filtre -join ',').Split(',') | Where-Object { $_ })
"URLS a importer : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_SUPPRIMER = ''
for ($i = 0; $i -lt $urls.Count; $i += 3) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 2, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=le_back_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : sauve=" + [bool](Select-String -Path "C:\dev\Casa\Saved\Logs\le_back_$i.log" -Pattern '\[mur_foret\] sauv' -Quiet) + ' ; memoire : ' + ((Select-String -Path "C:\dev\Casa\Saved\Logs\le_back_$i.log" -Pattern 'Ran out of memory|OUTOFMEMORY' | Select-Object -First 1) -join '')
}
$env:CASA_IMPORT_URLS = ''
$env:CASA_INDEP_TUILES = 'tile_-1_-2'
$p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/independants/poser_batiments.py"','-unattended','-nosplash',"-log=le_back_indep.log" -PassThru; $p.WaitForExit()
"independants tile_-1_-2 : " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\le_back_indep.log" -Pattern 'vidés par une zone|Ran out of memory|Traceback' | Select-Object -Last 2 | ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.Length - 170)) }) -join ' | ')
$env:CASA_INDEP_TUILES = ''
$env:CASA_TUILES = ''
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\ilot_le_back\apres.log
& C:\dev\game\tools\unreal\construire_windows.ps1 -SansCompilation *> tools\ilot_le_back\construire.log
"BUILD " + ((Get-Content tools\ilot_le_back\construire.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/ilot_le_back_place_20261204 jeu1
"FINI " + (Get-Date)
