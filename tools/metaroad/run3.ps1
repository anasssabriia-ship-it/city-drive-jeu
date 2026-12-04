# MetaRoad 2e réglage + bordures granit + caniveaux + dessus de bordure des îlots retirés (2026-11-24)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not $env:CASA_DEBUT) {
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/asphalte.py -unattended -nosplash -nullrhi *> tools\metaroad\asphalte.log
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/metaroad/appliquer2.py -unattended -nosplash -nullrhi *> tools\metaroad\appliquer2.log
  Get-Content tools\metaroad\appliquer2.txt
}
$urls = ((Get-Content tools\ilots_ville\urls_3.txt -Raw).Trim() + ',' + (Get-Content assets\bordures_mr\urls.txt -Raw).Trim()).Split(',')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 20) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 19, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=metaroad3_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' ')
}
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/metaroad/apres3.py -unattended -nosplash -nullrhi *> tools\metaroad\apres3.log
(Get-Content tools\metaroad\apres3.txt | Select-String 'Traceback|trottoirs').Line
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\metaroad\construire3.log
Get-Content tools\metaroad\construire3.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/metaroad_20261124 jeu2
python tools/grand_chantier/planche.py comparaisons/metaroad_20261124/planche2.jpg (Get-ChildItem comparaisons/metaroad_20261124/jeu2/*.jpg).FullName
"FINI"
