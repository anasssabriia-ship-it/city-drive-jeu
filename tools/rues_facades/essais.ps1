# Rues et façades (2026-12-01) : captures après / sans (même version, -CasaSansRue) à 16 h, puis Casa.exe -CasaTest.
# Attend qu'aucun éditeur Unreal ni Casa.exe ne tourne et que la construction soit finie. Lancer détaché (Win32_Process Create).
param([string]$Apres = 'apres', [string]$Sans = 'sansrue', [string]$Test = 'casatest')
$j = 'C:\dev\game\tools\rues_facades\essais.log'
$c = 'C:\dev\game\tools\rues_facades\construire.log'
"DEBUT " + (Get-Date) | Out-File $j -Encoding utf8
function Occupe { (Get-Process | Where-Object { $_.Name -match '^(UnrealEditor.*|UnrealBuildTool|Casa)$' }) -or (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'construire_windows|RunUAT|AutomationTool' -and $_.ProcessId -ne $PID }) }
Start-Sleep -Seconds 120
while (Occupe) { Start-Sleep -Seconds 30 }
Set-Location C:\dev\game
python -X utf8 tools\rues_facades\capturer.py $Apres 16 *>> $j
python -X utf8 tools\rues_facades\capturer.py $Sans 16 option -CasaSansRue *>> $j
"CASATEST " + (Get-Date) | Out-File $j -Append -Encoding utf8
try { & C:\dev\game\tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie "C:\dev\game\comparaisons\rues_facades_20261201\$Test" *>> $j } catch { "ECHEC CASATEST $_" | Out-File $j -Append -Encoding utf8 }
"FIN " + (Get-Date) | Out-File $j -Append -Encoding utf8
