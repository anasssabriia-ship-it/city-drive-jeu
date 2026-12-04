# Bugs nuit (2026-12-01) : chaîne après les captures « avant » : texture du feuillage (éditeur), construction portable,
# test -CasaTest. Lancer détaché (Win32_Process Create) :
#   powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\bugs_nuit\run.ps1 *> C:\dev\game\tools\bugs_nuit\run.log
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
$e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$tex = 'C:\dev\Casa\Content\Casa\Reperes\_import\SM_godot_vetuste_light\c_net.uasset'
if (!(Test-Path "$tex.avant_bugs")) { Copy-Item $tex "$tex.avant_bugs" }
$p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/bugs_nuit/importer_feuillage.py"','-unattended','-nosplash','-log=bugs_nuit_feuillage.log' -PassThru
$p.WaitForExit()
"feuillage : " + ((Select-String -Path C:\dev\Casa\Saved\Logs\bugs_nuit_feuillage.log -Pattern '\[feuillage\]' | ForEach-Object { $_.Line }) -join ' | ')
"CONSTRUCTION " + (Get-Date)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> C:\dev\game\tools\bugs_nuit\construire.log
"construire : code $LASTEXITCODE"
Get-Content C:\dev\game\tools\bugs_nuit\construire.log -Tail 3
"FINI " + (Get-Date)
