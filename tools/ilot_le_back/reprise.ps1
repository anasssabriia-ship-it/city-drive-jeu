# (2026-12-04 nuit, Claude) Reprise de run.ps1 après les manques de mémoire (C: plein) : lots 0, 3, 9 + indépendants
# tile_-1_-2, puis build AVEC compilation (MetaHumanCoreTech / SDK / Character activés dans Casa.uproject à 19 h 42,
# l'utilisateur les garde ; le build -SansCompilation de 20 h avait l'ancien Casa.exe -> le jeu ne démarrait pas).
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\ilot_le_back\reprise.ps1 *>&1 | Out-File -Encoding utf8 C:\dev\game\tools\ilot_le_back\reprise.log"'}
Set-Location C:\dev\game
# le rangement (tools/rangement/vers_cle_20261204.ps1) déplace Casa\Saved\* en premier : attendre qu'il en soit sorti
while (-not (Select-String -Path tools\rangement\vers_cle_20261204.log -Pattern 'comparaisons\\|LFS|FINI' -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep 20 }
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep 20 }
"DEBUT " + (Get-Date) + " ; libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go"
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$lots = @(
  'assets/zerktouni_buildings_parts/zerktouni_buildings_1.glb,assets/cafes_parts/cafes_1.glb,assets/zone24/modules/v7_14f6.glb',
  'assets/zone24/modules/v7_14f6_clair.glb,assets/zone24/modules/v7_14f6_ocre.glb,assets/zone24/modules/v7_6e85.glb',
  'assets/zone24/modules/v7_bbc_clair.glb,assets/zone24/modules/v7_bbc_ocre.glb,assets/ilot_le_back/ilot_le_back_avant.glb')
$env:CASA_SUPPRIMER = ''
$n = 0
foreach ($lot in $lots) {
  foreach ($essai in 1, 2) {
    $env:CASA_IMPORT_URLS = $lot; $log = "reprise_${n}_$essai.log"
    $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=$log" -PassThru; $p.WaitForExit()
    $ok = [bool](Select-String -Path "C:\dev\Casa\Saved\Logs\$log" -Pattern '\[mur_foret\] sauv' -Quiet)
    "lot $n essai $essai : sauve=$ok ; " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\$log" -Pattern 'Ran out of memory|OUTOFMEMORY' | Select-Object -First 1) -join '')
    if ($ok) { break }
  }
  $n++
}
$env:CASA_IMPORT_URLS = ''
$env:CASA_INDEP_TUILES = 'tile_-1_-2'
$p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/independants/poser_batiments.py"','-unattended','-nosplash',"-log=reprise_indep.log" -PassThru; $p.WaitForExit()
"independants tile_-1_-2 : " + ((Select-String -Path "C:\dev\Casa\Saved\Logs\reprise_indep.log" -Pattern 'vidés par une zone|Ran out of memory|Traceback' | Select-Object -Last 2 | ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.Length - 170)) }) -join ' | ')
$env:CASA_INDEP_TUILES = ''
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\ilot_le_back\reprise_apres.log
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\ilot_le_back\reprise_construire.log
"BUILD " + ((Get-Content tools\ilot_le_back\reprise_construire.log -Tail 3) -join ' | ')
python tools/villas_reference/capturer.py comparaisons/ilot_le_back_place_20261204 jeu1
"FINI " + (Get-Date) + " ; libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go"
