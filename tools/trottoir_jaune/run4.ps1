# (2026-11-27 11h) bandes rouges / blanches régulières (u = longueur propre), trottoir avec imperfections + relief ; captures jeu3.
Set-Location C:\dev\game
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = @((Get-Content assets\bordures_jaunes\urls.txt -Raw).Trim().Split(',') | Where-Object { $_ })
$env:CASA_SUPPRIMER = ''
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=jaunes4_$i.log" -PassThru; $p.WaitForExit()
  $j = Get-Content tools\mur_foret\import_unreal.txt
  "lot $i " + (Get-Date) + " : importés " + ($j | Select-String 'importé').Count + " " + (($j | Select-String 'RAT|Traceback') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/trottoir_jaune/apres.py -unattended -nosplash *> tools\trottoir_jaune\apres4.log
Get-Content tools\trottoir_jaune\apres.txt -Tail 1
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/trottoir_jaune/reimport_trottoir.py -unattended -nosplash *> tools\trottoir_jaune\reimport4.log
Get-Content tools\trottoir_jaune\reimport_trottoir.txt
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\trottoir_jaune\construire4.log
Get-Content tools\trottoir_jaune\construire4.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bordures_jaunes_20261127 jeu3
"FINI " + (Get-Date)
