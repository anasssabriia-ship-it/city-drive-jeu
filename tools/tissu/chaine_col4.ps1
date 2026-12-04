# (2026-12-02) liserés : encoche de la manche, trait du col, doublure des manches -> réimport + texture du t-shirt +
# captures APRES4 + portable + Casa.exe -CasaTest. Lancer détaché.
$J = 'C:\dev\game\tools\tissu\journaux'; $UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
function Note($m) { Add-Content "$J\chaine_col4.log" "$(Get-Date -Format HH:mm:ss) $m" }
function Attendre { while (Get-Process UnrealEditor, UnrealEditor-Cmd, Casa, UnrealBuildTool -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 } }
$E = 'C:\dev\game\tools\tissu\essai_maillot.ps1'; $Opts = '-CasaHeure=16 -CasaTestPersoSoleil -CasaTestMaillot'
while (!(Select-String -Path "$J\chaine_col3.log" -Pattern 'TERMINE' -CaseSensitive -Quiet)) { Start-Sleep -Seconds 30 }
Note 'debut'
Copy-Item 'C:\dev\game\tools\tissu\morocco_peau_bords.glb' 'C:\dev\game\assets\characters\morocco\morocco_peau.glb' -Force
Attendre; & "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/personnage/unreal_peau.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\unreal_peau_col4.log" | Out-Null; Note 'unreal_peau'
Attendre; & "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/tissu/unreal_tshirt_texture.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\tshirt_texture.log" | Out-Null; Note 'texture'
Attendre; & powershell -ExecutionPolicy Bypass -File $E -Nom apres7 -Opts $Opts *>> "$J\chaine_col4.log"; Note 'apres7'
Attendre; & powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> "$J\construire_col4.log"; Note "construire $LASTEXITCODE"
$d = 'C:\dev\game\comparaisons\maillot_bords_20261202\portable_casatest7'; New-Item -ItemType Directory -Force $d | Out-Null
Attendre; $p = Start-Process 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe' -ArgumentList @('-CasaTest', '-windowed', '-ResX=1280', '-ResY=720', "-abslog=$J\portable_casatest7.log", "-CasaValidationSortie=$d") -PassThru
if (!$p.WaitForExit(600000)) { taskkill /T /F /PID $p.Id; Note 'casatest trop long' }
Note "casatest $($p.ExitCode)"
& powershell -ExecutionPolicy Bypass -File $E -Nom portable_apres7 -Opts $Opts -Portable *>> "$J\chaine_col4.log"
Note 'TERMINE'
