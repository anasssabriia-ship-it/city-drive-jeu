# (2026-11-30, Claude) fin du travail d'Antigravity sur l'asphalte et les marquages v2 : attend la fin du cook / packaging
# lancé à 14h46 (construire_windows.ps1 -EditeurCompile), puis 10 captures APRÈS v2 (mêmes vues que avant/ et apres/,
# points_routes.txt) dans v2/jeu, puis validation -CasaTest (valider_casa.ps1, scénario entrée, Casa.exe construit).
Set-Location C:\dev\game
"DEBUT " + (Get-Date)
while (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'dotnet.exe' -and $_.CommandLine -like '*BuildCookRun*' }) { Start-Sleep 20 }
"BUILD FINI " + (Get-Date)
$exe = 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe'
"exe " + (Get-Item $exe).LastWriteTime
python tools/villas_reference/capturer.py gemini_results/asphalte_lignes/v2 jeu
"CAPTURES " + (Get-Date)
& C:\dev\game\tools\unreal\valider_casa.ps1 -Scenario entree -Duree 90 -Executable $exe -Sortie C:\dev\game\gemini_results\asphalte_lignes\v2\casatest
"CASATEST " + (Get-Date)
"FINI " + (Get-Date)
