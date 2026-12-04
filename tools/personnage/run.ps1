# (2026-12-01) étape personnage : construction portable + Casa.exe -CasaTest + captures perso dans la portable.
# Lancer détaché (Win32_Process Create) : powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\personnage\run.ps1
$J = 'C:\dev\game\tools\personnage\journaux'
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT $(Get-Date)" | Out-File "$J\run.log"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> "$J\construire.log"
"construire : code $LASTEXITCODE $(Get-Date)" | Out-File -Append "$J\run.log"
$d = 'C:\dev\game\comparaisons\personnage_20261201\portable_casatest'; New-Item -ItemType Directory -Force $d | Out-Null
$p = Start-Process 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe' -ArgumentList @('-CasaTest', '-windowed', '-ResX=1280', '-ResY=720', "-abslog=$J\portable_casatest.log", "-CasaValidationSortie=$d") -PassThru
if (!$p.WaitForExit(600000)) { taskkill /T /F /PID $p.Id; "casatest trop long" | Out-File -Append "$J\run.log" }
"casatest code $($p.ExitCode) $(Get-Date)" | Out-File -Append "$J\run.log"
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\personnage\essai.ps1 -Nom portable_apres_16h_soleil -Opts "-CasaHeure=16 -CasaTestPersoSoleil" -Portable *>> "$J\run.log"
"FINI $(Get-Date)" | Out-File -Append "$J\run.log"
