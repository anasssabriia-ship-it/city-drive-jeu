# Bourgogne 2 (2026-11-26) : chaîne Unreal des annotations #19..#35 de l'utilisateur (au nord de Bourgogne, le long du grand
# boulevard). Les fichiers sont déjà faits (tools/bourgogne2 : placer.py, mur_19.py, rangee_sans_chantier.py, miroir.py).
# Attend la fin de la chaîne Bourgogne (tools/bourgogne_retouches/run.log contient FINI ; journal en UTF-16 : motifs ASCII
# seulement) et qu'aucun Casa / UnrealEditor ne tourne, puis : retrait des bâtiments (toutes zones, dont 'couper'), manifeste
# (zones zone24, zone29, bourgogne, bourgogne2 : tools/zone24/zones.json), import par lots des blocs vidés et des repères de
# bourgogne2, réglages des tuiles, instances, construction, captures (comparaisons/bourgogne2_20261126/jeu1).
#   powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\bourgogne2\run.ps1 *> C:\dev\game\tools\bourgogne2\run.log
Set-Location C:\dev\game
while (-not (Test-Path tools\bourgogne_retouches\run.log) -or -not (Select-String -Path tools\bourgogne_retouches\run.log -Pattern 'FINI' -SimpleMatch -Quiet)) { Start-Sleep -Seconds 60 }
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null
python tools/zone24/retirer.py
$env:CASA_QUARTIERS = 'bourgogne2'; python tools/zone24/manifeste.py
$env:CASA_QUARTIERS = $null
# à importer : blocs / tuiles changés par le retrait + repères de bourgogne2 (les modules et repères des autres zones sont
# déjà dans Unreal : chaîne Bourgogne)
$rep = @(python -c "import json; print(','.join(sorted({r['url'] for r in json.load(open('assets/bourgogne2/reperes.json'))['reperes']})))")
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @(($rep -join ',').Split(',') | Where-Object { $_ })
$urls = @($urls | Select-Object -Unique)
"URLS : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_SUPPRIMER = 'SM_zerktouni_barre_creme'
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=bourgogne2_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__1__2'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\bourgogne2\apres.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\bourgogne2\construire.log
Get-Content tools\bourgogne2\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bourgogne2_20261126 jeu1
"FINI " + (Get-Date)
