Set-Location C:\dev\game
"DEBUT " + (Get-Date)
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/trottoir_jaune/unreal_bordure_relief.py -unattended -nosplash *> tools\trottoir_jaune\relief.log
Get-Content tools\trottoir_jaune\unreal_bordure_relief.txt
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\trottoir_jaune\construire5.log
Get-Content tools\trottoir_jaune\construire5.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bordures_jaunes_20261127 jeu4
"FINI " + (Get-Date)
