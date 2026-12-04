# Attend la fin de toute session Unreal puis pose le drapeau d'instances sur les matériaux du kit (commandlet).
$j = 'C:\dev\game\tools\rues_facades\drapeaux.log'
"DEBUT " + (Get-Date) | Out-File $j -Encoding utf8
function Occupe { (Get-Process | Where-Object { $_.Name -match '^(UnrealEditor.*|UnrealBuildTool|Casa)$' }) -or (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'construire_windows|RunUAT|AutomationTool' -and $_.ProcessId -ne $PID }) }
while (Occupe) { Start-Sleep -Seconds 5 }
"LANCE " + (Get-Date) | Out-File $j -Append -Encoding utf8
$p = Start-Process 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' -ArgumentList 'C:\dev\Casa\Casa.uproject','-run=pythonscript','-script=C:/dev/game/tools/rues_facades/drapeaux_instances.py','-unattended','-nosplash','-log=rue_drapeaux.log' -PassThru -WindowStyle Hidden
$p.WaitForExit()
"FIN " + (Get-Date) + " " + ((Select-String -Path C:\dev\Casa\Saved\Logs\rue_drapeaux.log -Pattern '\[rue\]' | ForEach-Object { $_.Line }) -join ' | ') | Out-File $j -Append -Encoding utf8
