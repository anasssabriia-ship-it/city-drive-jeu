# Zerktouni ouest (2026-12-04 soir) : chaîne Unreal. Déjà faits : angle_bandeaux_modules.py, implanter (CASA_MODULES /
# CASA_PALETTES), coins.py, cimetiere.py, placer_zo.py + blender_zo.py, instances_zo.py, retirer.py, manifeste.py.
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\zerktouni_ouest\run.ps1 *> C:\dev\game\tools\zerktouni_ouest\run.log"'}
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
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zerktouni_ouest_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'reposé|RAT|Traceback|sauvé' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(120, $_.Line.Length)) }) -join ' | ')
  "  memoire : " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\zerktouni_ouest_$i.log" -Pattern 'Ran out of memory' | Select-Object -First 1) -join '')
}
$env:CASA_IMPORT_URLS = ''
foreach ($t in @('tile_-1_-1', 'tile_-1_-2')) {
  $env:CASA_INDEP_TUILES = $t
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/independants/poser_batiments.py"','-unattended','-nosplash',"-log=zerktouni_ouest_indep_$t.log" -PassThru; $p.WaitForExit()
  "independants $t : " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\zerktouni_ouest_indep_$t.log" -Pattern 'vidés par une zone|Ran out of memory|Traceback' | Select-Object -Last 2 | ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.Length - 170)) }) -join ' | ')
}
$env:CASA_INDEP_TUILES = ''
$env:CASA_TUILES = 'SM_tile_0__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zerktouni_ouest\apres.log
$env:CASA_TUILES = ''
& C:\dev\game\tools\unreal\construire_windows.ps1 -SansCompilation *> tools\zerktouni_ouest\construire.log
"BUILD " + ((Get-Content tools\zerktouni_ouest\construire.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/zerktouni_ouest_20261204 jeu1
"FINI " + (Get-Date)
