# Étape nuit (2026-12-01) : captures « après » (version portable reconstruite), même version -CasaNuitAvant, joueur, CasaTest
Set-Location C:\dev\game
$env:PYTHONUTF8 = '1'
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
python -X utf8 tools\nuit\capturer.py apres bugs 12.5,16,19,21.5,23,21.5p
python -X utf8 tools\nuit\capturer.py apres rues 16,21.5,23,21.5p
python -X utf8 tools\nuit\capturer.py meme_version_avant rues 21.5,21.5p -CasaNuitAvant
python -X utf8 tools\nuit\capturer.py meme_version_avant bugs 21.5 -CasaNuitAvant
& powershell -ExecutionPolicy Bypass -File tools\personnage\essai.ps1 -Nom ..\nuit_20261201\joueur_apres -Opts "-CasaHeure=21.5" -Portable
& powershell -ExecutionPolicy Bypass -File tools\personnage\essai.ps1 -Nom ..\nuit_20261201\joueur_avant -Opts "-CasaHeure=21.5 -CasaNuitAvant" -Portable
"CASATEST " + (Get-Date)
& powershell -ExecutionPolicy Bypass -File tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie C:\dev\game\comparaisons\nuit_20261201\casatest
Get-Content C:\dev\game\comparaisons\nuit_20261201\casatest\resultat.json -ErrorAction SilentlyContinue
"FINI " + (Get-Date)
