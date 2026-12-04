# Étape nuit v2 (2026-12-01) : motif de fenêtre ; construction portable + captures + CasaTest
Set-Location C:\dev\game
$env:PYTHONUTF8 = '1'
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> C:\dev\game\tools\nuit\construire_v2.log
"construire : code $LASTEXITCODE"
python -X utf8 tools\nuit\capturer.py apres2 bugs 12.5,16,21.5
python -X utf8 tools\nuit\capturer.py apres2 rues 21.5
& powershell -ExecutionPolicy Bypass -File tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie C:\dev\game\comparaisons\nuit_20261201\casatest2
"FINI " + (Get-Date)
