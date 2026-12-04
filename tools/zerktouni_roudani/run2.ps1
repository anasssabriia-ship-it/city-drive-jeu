# Reprise de run.ps1 (2026-12-04) : l'étape « bâtiments indépendants » a manqué de mémoire (fichier d'échange) avec les deux
# tuiles en une fois -> une tuile par ouverture de l'éditeur ; puis instances, construction, captures.
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\zerktouni_roudani\run2.ps1 *> C:\dev\game\tools\zerktouni_roudani\run2.log"'}
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
$e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
foreach ($t in @('tile_-1_-1', 'tile_-1_-2')) {
  $env:CASA_INDEP_TUILES = $t
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/independants/poser_batiments.py"','-unattended','-nosplash',"-log=zerktouni_roudani_indep_$t.log" -PassThru; $p.WaitForExit()
  "independants $t : " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\zerktouni_roudani_indep_$t.log" -Pattern 'vidés par une zone|Ran out of memory|Traceback' | Select-Object -Last 2 | ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.Length - 170)) }) -join ' | ')
}
$env:CASA_INDEP_TUILES = ''
if (-not (Test-Path C:\dev\Casa\Donnees\instances.bin.bak-20261204-zerktouni)) { Copy-Item C:\dev\Casa\Donnees\instances.bin C:\dev\Casa\Donnees\instances.bin.bak-20261204-zerktouni }
"instances : " + (python tools/zerktouni_roudani/instances_zr.py)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zerktouni_roudani\construire.log
"BUILD " + ((Get-Content tools\zerktouni_roudani\construire.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/zerktouni_roudani_20261204 jeu1
"FINI " + (Get-Date)
