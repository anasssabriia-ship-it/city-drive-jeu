# Terrasse Aria, correctif (2026-12-01 soir) : drapeau d'usage « instances » sur les matériaux du mobilier (éditeur),
# construction portable, captures « après » 16h, essai d'entrée/sortie. Attend qu'aucune session Unreal / build / Casa ne tourne.
#   Invoke-CimMethod Win32_Process Create : powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\terrasse_aria\run2.ps1
$J = 'C:\dev\game\tools\terrasse_aria\journaux'; $L = "$J\run2.log"
Set-Location C:\dev\game
function Occupe {
    if (Get-Process | Where-Object { $_.Name -match '^(UnrealEditor.*|UnrealBuildTool|Casa)$' }) { return $true }
    if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'construire_windows|RunUAT|AutomationTool' -and $_.ProcessId -ne $PID }) { return $true }
    return $false
}
function Attendre($quoi) { do { while (Occupe) { "attente ($quoi) $(Get-Date)" | Out-File -Append $L; Start-Sleep -Seconds 60 }; Start-Sleep -Seconds 45 } while (Occupe) }
"DEBUT $(Get-Date)" | Out-File $L
Attendre 'materiaux'
"MATERIAUX $(Get-Date)" | Out-File -Append $L
$p = Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject', '-ExecCmds="py C:/dev/game/tools/terrasse_aria/materiaux_usage.py"', '-unattended', '-nosplash', '-log=terrasse_mat.log' -PassThru
$p.WaitForExit()
"materiaux : " + ((Get-Content C:\dev\game\tools\terrasse_aria\materiaux_usage.txt -ErrorAction SilentlyContinue) -join ' | ') | Out-File -Append $L
Attendre 'build'
"BUILD $(Get-Date)" | Out-File -Append $L
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 *> "$J\construire2.log"
"construire : code $LASTEXITCODE $(Get-Date)" | Out-File -Append $L
Get-Content "$J\construire2.log" -Tail 3 | Out-File -Append $L
Attendre 'captures'
"CAPTURES $(Get-Date)" | Out-File -Append $L
python -X utf8 C:\dev\game\tools\terrasse_aria\capturer.py apres 16 option *>> $L
Attendre 'casatest'
try { & powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie C:\dev\game\comparaisons\terrasse_aria_20261201\casatest *>> $L }
catch { "ECHEC casatest $_" | Out-File -Append $L }
"FINI $(Get-Date)" | Out-File -Append $L
