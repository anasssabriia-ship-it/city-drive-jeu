# (2026-11-27 matin) vraies bordures jaunes (tools/trottoir_jaune/bordures_jaunes.py) ; anciens dessus de bordure mal placés
# (bordures_larges) et caniveaux (bordures_mr) supprimés ; matériaux ; construction. Sans captures.
Set-Location C:\dev\game
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = @((Get-Content assets\bordures_jaunes\urls.txt -Raw).Trim().Split(',') | Where-Object { $_ })
"URLS " + $urls.Count
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  if ($i -eq 0) { $env:CASA_SUPPRIMER = (Get-Content tools\trottoir_jaune\supprimer.txt -Raw).Trim() } else { $env:CASA_SUPPRIMER = '' }
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=jaunes_$i.log" -PassThru; $p.WaitForExit()
  $j = Get-Content tools\mur_foret\import_unreal.txt
  "lot $i " + (Get-Date) + " : importés " + ($j | Select-String 'importé' ).Count + ", supprimés " + ($j | Select-String '^supprimé').Count + " " + (($j | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''; $env:CASA_SUPPRIMER = ''
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/trottoir_jaune/apres.py -unattended -nosplash *> tools\trottoir_jaune\apres.log
Get-Content tools\trottoir_jaune\apres.txt -Tail 1
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\trottoir_jaune\construire2.log
Get-Content tools\trottoir_jaune\construire2.log -Tail 2
"FINI " + (Get-Date)
