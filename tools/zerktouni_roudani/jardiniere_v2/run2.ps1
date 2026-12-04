# Jardinière v2, reprise (2026-12-04 soir) : matériaux du repère rebranchés par commandlet (sans charger la ville : Brave peut
# rester ouvert), build sans compilation C++, captures jeu2. Les instances (instances_v2.py) sont déjà dans Donnees.
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/zerktouni_roudani/jardiniere_v2/reimport_commandlet.py -unattended -nosplash -nullrhi *> tools\zerktouni_roudani\jardiniere_v2\reimport.log
"reimport : " + ((Get-Content tools\zerktouni_roudani\jardiniere_v2\reimport.txt -ErrorAction SilentlyContinue) -join ' | ')
& C:\dev\game\tools\unreal\construire_windows.ps1 -SansCompilation *> tools\zerktouni_roudani\jardiniere_v2\construire2.log
"BUILD " + ((Get-Content tools\zerktouni_roudani\jardiniere_v2\construire2.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/jardiniere_zerktouni_20261204 jeu2
"FINI " + (Get-Date)
