# Réimport des 242 tuiles + 79 asphaltes (îlots retirés), réglages, reconstruction (2026-11-24) — ~3 h.
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = (Get-Content tools\ilots_ville\urls.txt -Raw).Trim().Split(',')
$n = 0
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 20) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 19, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=ilots_$i.log" -PassThru; $p.WaitForExit()
  $ok = (Select-String -Path tools\mur_foret\import_unreal.txt -Pattern 'import|réimport').Count
  "lot $i : $ok lignes ; " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' ')
}
$env:CASA_TUILES = (Get-Content tools\ilots_ville\tuiles_sm.txt -Raw).Trim()
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\ilots_ville\apres.log
Get-Content tools\grand_chantier\unreal_apres.txt | Select-String 'ok|Traceback|absent'
$env:CASA_TUILES = ''
$p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/unreal/dedoublonner.py"','-unattended','-nosplash','-log=dedoublonner.log' -PassThru; $p.WaitForExit()
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\ilots_ville\construire.log
Get-Content tools\ilots_ville\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/ilots_ville_20261124 jeu
python tools/grand_chantier/planche.py comparaisons/ilots_ville_20261124/planche.jpg (Get-ChildItem comparaisons/ilots_ville_20261124/jeu/*.jpg).FullName
"FINI"
