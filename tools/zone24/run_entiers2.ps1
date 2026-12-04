# (2026-11-27) Retrait par bâtiments entiers (tools/zone24/batiments_entiers.py) : plus de toits / étages qui flottent.
# Attend la fin de la chaîne Bourgogne 3, puis : réimport des fichiers changés par retirer.py (filtrés par empreintes),
# réglages de la tuile, construction, captures des vues de Bourgogne 2 (comparaisons/bourgogne2_20261126/jeu2).
Set-Location C:\dev\game
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
# (relance 02h45 : retirer.py déjà fait, il réécrivait une liste vide)
$f = 'tuiles/tile_-1_-1.glb,assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb,assets/zerktouni_buildings_parts/zerktouni_buildings_1.glb,assets/cafes_parts/cafes_0.glb,assets/cafes_parts/cafes_1.glb'
$urls = @((python tools/mur_foret/empreintes.py $f).Trim().Split(',') | Where-Object { $_ })
"URLS a importer : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_SUPPRIMER = ''
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=entiers_$i.log" -PassThru; $p.WaitForExit()
  "lot $i " + (Get-Date) + " : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''
if ($urls -match '^tuiles/') {
  $env:CASA_TUILES = 'SM_tile__1__1,SM_tile__1__2'
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\entiers_apres.log
  $env:CASA_TUILES = ''
}
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\entiers_construire.log
Get-Content tools\zone24\entiers_construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bourgogne2_20261126 jeu2
"FINI " + (Get-Date)

