# (2026-11-27) bordures jaunes / noires (rouges / blanches aux ronds-points), trottoir du modèle, asphalte d'avant + défauts.
# Matériaux seulement (pas de réimport de maillage) -> construction. Sans captures (l'utilisateur).
Set-Location C:\dev\game
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/trottoir_jaune/unreal_trottoir.py -unattended -nosplash *> tools\trottoir_jaune\unreal.log
Get-Content tools\trottoir_jaune\unreal_trottoir.txt
"materiaux " + (Get-Date)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\trottoir_jaune\construire.log
Get-Content tools\trottoir_jaune\construire.log -Tail 2
"FINI " + (Get-Date)
