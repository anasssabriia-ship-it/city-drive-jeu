# (2026-11-27) l'utilisateur : pas de captures. Arrête run_entiers2 dès la fin de la construction.
while (-not (Select-String -Path C:\dev\game\tools\zone24\run_entiers2.log -Pattern 'Donn' -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep 10 }
Stop-Process -Id 1408 -Force -ErrorAction SilentlyContinue
Start-Sleep 3
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'capturer.py' -or $_.Name -eq 'Casa.exe' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Add-Content C:\dev\game\tools\zone24\run_entiers2.log ("FINI sans captures " + (Get-Date))
