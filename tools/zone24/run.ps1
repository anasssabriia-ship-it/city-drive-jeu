# Zone #24 (2026-11-25) : réimport des tuiles / blocs sans les bâtiments, import des modules (posés aux matrices du
# manifeste), réglages des tuiles, instances (rien sous les nouveaux immeubles), construction, captures.
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = ((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim() + ',' + (Get-Content tools\zone24\urls_modules.txt -Raw).Trim()).Split(',')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 20) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 19, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone24_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|reposé') -join ' | ')
}
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres.log
$env:CASA_TUILES = ''
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire.log
Get-Content tools\zone24\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu
python tools/grand_chantier/planche.py comparaisons/zone24_20261125/planche_jeu.jpg (Get-ChildItem comparaisons/zone24_20261125/jeu/*.jpg).FullName
"FINI"
