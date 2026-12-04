# Zone #24 v4 (2026-11-25, « dernier affinage ») : côtés / arrières en enduit usé tirés des planches, station affinée ;
# réimport des modules + station par lots de 15, réglages des tuiles, instances, construction, captures
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = ((Get-Content tools\zone24\urls_modules.txt -Raw).Trim() + ',assets/station_shell/station_shell.glb').Split(',')
for ($i = [int]("0" + $env:CASA_DEBUT); $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zone24d_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__2__1'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres4.log
$env:CASA_TUILES = ''
"apres : " + ((Get-Content tools\grand_chantier\unreal_apres.txt | Select-String 'Traceback') -join ' ')
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire4.log
Get-Content tools\zone24\construire4.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu4
"FINI"
