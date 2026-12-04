# Jardinière v2 (2026-12-04) : réimport du repère terre_pleins_zerktouni (bordure + paillis + gazon #2 / #3), instances déjà
# écrites (instances_v2.py), build, captures comparaisons/jardiniere_zerktouni_20261204/jeu1.
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\zerktouni_roudani\jardiniere_v2\run.ps1 *> C:\dev\game\tools\zerktouni_roudani\jardiniere_v2\run.log"'}
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
$e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_SUPPRIMER = ''; $env:CASA_IMPORT_URLS = 'assets/zerktouni_roudani/jardins/terre_pleins_zerktouni.glb'
$p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash','-log=jardiniere_v2.log' -PassThru; $p.WaitForExit()
$env:CASA_IMPORT_URLS = ''
"import : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'importé|reposé|RAT|Traceback|sauvé' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(160, $_.Line.Length)) }) -join ' | ')
"  memoire : " + ((Select-String -Path C:\dev\Casa\Saved\Logs\jardiniere_v2.log -Pattern 'Ran out of memory' | Select-Object -First 1) -join '')
& C:\dev\game\tools\unreal\construire_windows.ps1 -SansCompilation *> tools\zerktouni_roudani\jardiniere_v2\construire.log
"BUILD " + ((Get-Content tools\zerktouni_roudani\jardiniere_v2\construire.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/jardiniere_zerktouni_20261204 jeu1
"FINI " + (Get-Date)
