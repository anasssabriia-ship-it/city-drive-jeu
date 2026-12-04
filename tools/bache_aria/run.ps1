# Bâche du café Aria (2026-12-02) : captures « avant » (16h, 21h30) avec la version actuelle, import (bâche + café sans
# l'ancien auvent), construction portable, captures « après », essai d'entrée/sortie. Une session Unreal à la fois.
#   Invoke-CimMethod Win32_Process Create : powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\bache_aria\run.ps1
param([switch]$SansAvant)
$J = 'C:\dev\game\tools\bache_aria\journaux'; New-Item -ItemType Directory -Force $J | Out-Null; $L = "$J\run.log"
Set-Location C:\dev\game
function Occupe {
    if (Get-Process | Where-Object { $_.Name -match '^(UnrealEditor.*|UnrealBuildTool|Casa)$' }) { return $true }
    if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'construire_windows|RunUAT|AutomationTool' -and $_.ProcessId -ne $PID }) { return $true }
    return $false
}
function Attendre($quoi) { do { while (Occupe) { "attente ($quoi) $(Get-Date)" | Out-File -Append $L; Start-Sleep -Seconds 60 }; Start-Sleep -Seconds 45 } while (Occupe) }
"DEBUT $(Get-Date)" | Out-File $L
if (!$SansAvant) {
    Attendre 'captures avant'
    "CAPTURES AVANT $(Get-Date)" | Out-File -Append $L
    python -X utf8 C:\dev\game\tools\bache_aria\capturer.py avant 16,21.5 option *>> $L
}
Attendre 'import'
"IMPORT $(Get-Date)" | Out-File -Append $L
$env:CASA_TERRASSE_SEULEMENT = 'bache_aria'
$p = Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject', '-ExecCmds="py C:/dev/game/tools/terrasse_aria/unreal_import.py"', '-unattended', '-nosplash', '-log=bache_import.log' -PassThru
$p.WaitForExit()
Remove-Item Env:\CASA_TERRASSE_SEULEMENT
"import : " + ((Get-Content C:\dev\game\tools\terrasse_aria\unreal_import.txt -ErrorAction SilentlyContinue) -join ' | ') | Out-File -Append $L
"café : " + ((Get-Content C:\dev\game\tools\mur_foret\import_unreal.txt -ErrorAction SilentlyContinue) -join ' | ') | Out-File -Append $L
python -X utf8 C:\dev\game\tools\terrasse_aria\donnees_unreal.py *>> $L
Attendre 'build'
"BUILD $(Get-Date)" | Out-File -Append $L
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 *> "$J\construire.log"
"construire : code $LASTEXITCODE $(Get-Date)" | Out-File -Append $L
Get-Content "$J\construire.log" -Tail 3 | Out-File -Append $L
Attendre 'captures apres'
"CAPTURES APRES $(Get-Date)" | Out-File -Append $L
python -X utf8 C:\dev\game\tools\bache_aria\capturer.py apres 16,21.5 option *>> $L
Attendre 'casatest'
try { & powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie C:\dev\game\comparaisons\bache_aria_20261202\casatest *>> $L }
catch { "ECHEC casatest $_" | Out-File -Append $L }
"FINI $(Get-Date)" | Out-File -Append $L
