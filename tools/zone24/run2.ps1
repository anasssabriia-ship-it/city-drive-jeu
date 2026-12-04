# Zone #24 (tracé exact de la carte, angles fermés) + enceinte #25..#28 : imports, repose des 741 immeubles, réglages,
# instances, construction, captures (2026-11-25)
Set-Location C:\dev\game
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not $env:CASA_ETAPE -or $env:CASA_ETAPE -eq '1') {
  $env:CASA_IMPORT_URLS = (Get-Content tools\zone24\urls_retrait.txt -Raw).Trim() + ',' + (Get-Content tools\enceinte_25_28\urls.txt -Raw).Trim()
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash','-log=zone24b_import.log' -PassThru; $p.WaitForExit()
  "import : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|reposé') -join ' | ')
  $env:CASA_IMPORT_URLS = ''
}
if (-not $env:CASA_ETAPE -or [int]$env:CASA_ETAPE -le 2) {
  $env:CASA_REPOSER = (Get-Content tools\zone24\urls_modules.txt -Raw).Trim()
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/grand_chantier/reposer_reperes.py"','-unattended','-nosplash','-log=zone24b_repose.log' -PassThru; $p.WaitForExit()
  $env:CASA_REPOSER = ''
  "repose : fini"
}
if (-not $env:CASA_ETAPE -or [int]$env:CASA_ETAPE -le 3) {
  $env:CASA_TUILES = 'SM_tile__1__1,SM_tile__2__1'
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zone24\apres2.log
  $env:CASA_TUILES = ''
  Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
  python tools/grand_chantier/instances_gc.py
}
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zone24\construire2.log
Get-Content tools\zone24\construire2.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zone24_20261125 jeu2
python tools/grand_chantier/planche.py comparaisons/zone24_20261125/planche_jeu2.jpg (Get-ChildItem comparaisons/zone24_20261125/jeu2/*.jpg).FullName
"FINI"
