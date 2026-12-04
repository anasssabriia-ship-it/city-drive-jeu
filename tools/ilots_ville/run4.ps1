# Bouche-trous v2 (recouvrement 12 cm, plus de jour clair) : imports, matériau, construction, captures (2026-11-24)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = (Get-Content tools\ilots_ville\urls_4.txt -Raw).Trim().Split(',')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 20) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 19, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=ilots4_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' ')
}
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/ilots_ville/unreal_materiaux_asphalte.py -unattended -nosplash -nullrhi *> tools\ilots_ville\materiaux4.log
"materiau : " + (Get-Content tools\ilots_ville\unreal_materiaux_asphalte.txt | Select-String '^ok').Count
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\ilots_ville\construire4.log
Get-Content tools\ilots_ville\construire4.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/metaroad_20261124 jeu3
python tools/grand_chantier/planche.py comparaisons/metaroad_20261124/planche3.jpg (Get-ChildItem comparaisons/metaroad_20261124/jeu3/*.jpg).FullName
"FINI"
