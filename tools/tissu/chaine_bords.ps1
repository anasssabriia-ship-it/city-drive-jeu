# (2026-12-02) bords du maillot : compilation (essai -CasaTestMaillot), captures AVANT, nouveau morocco_peau.glb
# (refaire_tshirt.py) réimporté (unreal_peau.py), captures APRES, version portable + Casa.exe -CasaTest.
# Attend qu'aucune autre session Unreal ne tourne avant chaque étape. Lancer détaché (Win32_Process Create).
$J = 'C:\dev\game\tools\tissu\journaux'; $UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
function Note($m) { Add-Content "$J\chaine_bords.log" "$(Get-Date -Format HH:mm:ss) $m" }
function Attendre { while (Get-Process UnrealEditor, UnrealEditor-Cmd, Casa, UnrealBuildTool -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 } }
$E = 'C:\dev\game\tools\tissu\essai_maillot.ps1'
$Opts = '-CasaHeure=16 -CasaTestPersoSoleil -CasaTestMaillot'
Note 'début'
Attendre; & "$UE\Build\BatchFiles\Build.bat" CasaEditor Win64 Development '-Project=C:\dev\Casa\Casa.uproject' -WaitMutex *> "$J\compilation.log"; Note "compilation $LASTEXITCODE"
if ($LASTEXITCODE -ne 0) { Note 'ARRET'; exit 1 }
if (!(Test-Path 'C:\dev\game\comparaisons\maillot_bords_20261202\avant\*.png')) { Attendre; & powershell -ExecutionPolicy Bypass -File $E -Nom avant -Opts $Opts *>> "$J\chaine_bords.log"; Note 'avant fini' }
Copy-Item 'C:\dev\game\tools\tissu\morocco_peau_bords.glb' 'C:\dev\game\assets\characters\morocco\morocco_peau.glb' -Force
Attendre; & "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/personnage/unreal_peau.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\unreal_peau.log" | Out-Null; Note 'unreal_peau fini'
Attendre; & powershell -ExecutionPolicy Bypass -File $E -Nom apres -Opts $Opts *>> "$J\chaine_bords.log"; Note 'apres fini'
Attendre; & powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> "$J\construire.log"; Note "construire $LASTEXITCODE"
$d = 'C:\dev\game\comparaisons\maillot_bords_20261202\portable_casatest'; New-Item -ItemType Directory -Force $d | Out-Null
$p = Start-Process 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe' -ArgumentList @('-CasaTest', '-windowed', '-ResX=1280', '-ResY=720', "-abslog=$J\portable_casatest.log", "-CasaValidationSortie=$d") -PassThru
if (!$p.WaitForExit(600000)) { taskkill /T /F /PID $p.Id; Note 'casatest trop long' }
Note "casatest $($p.ExitCode)"
& powershell -ExecutionPolicy Bypass -File $E -Nom portable_apres -Opts $Opts -Portable *>> "$J\chaine_bords.log"
Note 'FINI'
