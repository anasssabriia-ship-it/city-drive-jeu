# Rues et façades v2 (2026-12-01) : vitrines retirées du maître (terre-plein blanc / CasaTest), limitées à la rangée des
# devantures des zb_* ; recalcul des façades ; construction ; essais. Lancer détaché (Win32_Process Create).
$j = 'C:\dev\game\tools\rues_facades\chaine_v2.log'
"DEBUT " + (Get-Date) | Out-File $j -Encoding utf8
function Occupe { (Get-Process | Where-Object { $_.Name -match '^(UnrealEditor.*|UnrealBuildTool|Casa)$' }) -or (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'construire_windows|RunUAT|AutomationTool|capturer.py' -and $_.ProcessId -ne $PID }) }
while (Occupe) { Start-Sleep -Seconds 30 }
Set-Location C:\dev\game
"RESTAURATION " + (Get-Date) | Out-File $j -Append -Encoding utf8
python -X utf8 tools\rues_facades\restaurer.py vitrines *>> $j
$env:CASA_RUE_ETAPES = 'vitrines'
$p = Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' -ArgumentList 'C:\dev\Casa\Casa.uproject','-run=pythonscript','-script=C:/dev/game/tools/rues_facades/unreal_rue.py','-unattended','-nosplash','-log=rue_vitrines_v2.log' -PassThru -WindowStyle Hidden
$p.WaitForExit()
"vitrines : " + ((Select-String -Path C:\dev\Casa\Saved\Logs\rue_vitrines_v2.log -Pattern '\[rue\]' | ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf('[rue]'))) }) -join ' | ') | Out-File $j -Append -Encoding utf8
"FACADES " + (Get-Date) | Out-File $j -Append -Encoding utf8
python -X utf8 tools\rues_facades\facades.py test *>> $j
while (Occupe) { Start-Sleep -Seconds 30 }
"CONSTRUCTION " + (Get-Date) | Out-File $j -Append -Encoding utf8
& C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> C:\dev\game\tools\rues_facades\construire.log
"construire : code $LASTEXITCODE " + (Get-Date) | Out-File $j -Append -Encoding utf8
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\rues_facades\essais.ps1 -Apres apres5 -Sans sansrue5 -Test casatest5
"FIN " + (Get-Date) | Out-File $j -Append -Encoding utf8
