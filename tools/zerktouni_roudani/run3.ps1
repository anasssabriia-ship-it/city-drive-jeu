# Reprise (2026-12-04 midi) : les lots d'import de run.ps1 avaient manqué de mémoire (Brave ouvert) après l'import des maillages,
# avant de reposer les acteurs -> repères absents dans le jeu. Mêmes URLs (déjà filtrées dans run.log), lots de 7, puis
# réglages d'après import, build, captures.
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$urls = @((Get-Content tools\zerktouni_roudani\urls_a_importer.txt -Raw).Trim().Split(' ') | Where-Object { $_ })
"URLS : " + $urls.Count
$env:CASA_SUPPRIMER = ''
for ($i = 0; $i -lt $urls.Count; $i += 7) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 6, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zerktouni_roudani_r3_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'reposé|RAT|Traceback|supprim|sauvé') -join ' | ')
  "  memoire : " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\zerktouni_roudani_r3_$i.log" -Pattern 'Ran out of memory' | Select-Object -First 1) -join '')
}
$env:CASA_IMPORT_URLS = ''
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__1__2'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zerktouni_roudani\apres3.log
$env:CASA_TUILES = ''
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zerktouni_roudani\construire3.log
"BUILD " + ((Get-Content tools\zerktouni_roudani\construire3.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/zerktouni_roudani_20261204 jeu2
"CAPTURES jeu2"
"FINI " + (Get-Date)
