# (2026-12-02) lag de nuit + obscurité : version portable, mesures « après », captures, CasaTest
Set-Location C:\dev\game
$env:PYTHONUTF8 = '1'
# une seule session Unreal : attendre la fin des chaînes de l'autre agent (tools\tissu) et 60 s sans Casa / éditeur / UAT
function Occupe { (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) -or (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*AutomationTool*' -or $_.CommandLine -like '*tools\tissu\chaine*' }) }
$libre = 0
while ($libre -lt 3) { if (Occupe) { $libre = 0 } else { $libre++ }; Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> C:\dev\game\tools\nuit\construire_lag2.log
"construire : code $LASTEXITCODE"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\nuit\mesures.ps1 -Nom apres
python -X utf8 tools\nuit\capturer.py lag_apres bugs 12.5,16,19,21.5,23
python -X utf8 tools\nuit\capturer.py lag_apres rues 21.5
& powershell -ExecutionPolicy Bypass -File tools\personnage\essai.ps1 -Nom ..\nuit_20261201\joueur_lag_apres -Opts "-CasaHeure=21.5" -Portable
& powershell -ExecutionPolicy Bypass -File tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie C:\dev\game\comparaisons\nuit_lag_20261202\casatest
"FINI " + (Get-Date)
