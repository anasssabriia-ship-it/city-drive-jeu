$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
Add-Content "$J\construire.log" "$(Get-Date -Format HH:mm:ss) build"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> "$J\build.log"
Add-Content "$J\construire.log" "$(Get-Date -Format HH:mm:ss) build fini ($LASTEXITCODE)"
$d = 'C:\dev\game\comparaisons\entree_combat_tissu_20261130\portable_casatest'; New-Item -ItemType Directory -Force $d | Out-Null
$p = Start-Process 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe' -ArgumentList @('-CasaTest', '-windowed', '-ResX=1280', '-ResY=720', "-abslog=$J\portable_casatest.log", "-CasaValidationSortie=$d") -PassThru
if (!$p.WaitForExit(600000)) { $p | Stop-Process -Force; Add-Content "$J\construire.log" "casatest trop long" }
Add-Content "$J\construire.log" "$(Get-Date -Format HH:mm:ss) casatest fini ($($p.ExitCode))"
Add-Content "$J\construire.log" "FINI"
