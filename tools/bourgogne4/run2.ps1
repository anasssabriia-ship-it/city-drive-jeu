# Bourgogne 4, tracé 8 (2026-11-27 soir, l'utilisateur : « 8 doit être une petite villa comme la villa qu'on a faite hier à
# Zerktouni ») : 2 villa_opera (variantes c1 / c2) ajoutées par tools/bourgogne4/placer.py dans le vide entre codex_rangee_12
# (Bourgogne 3) et la rangée Z13 (Bourgogne 2 #21) ; aucun repère voisin retiré (=> rien à supprimer, CASA_SUPPRIMER vide).
# Attend FINI de run.ps1 (déjà fini à 20h23) et qu'aucun Casa / UnrealEditor ne tourne ; retrait (retirer.py déjà passé :
# zerktouni_buildings_0 changé, listé en dur), manifeste, import des URLs changées (empreintes), unreal_apres si tuiles,
# instances, construction, 2 captures du tracé 8 -> comparaisons/bourgogne4_20261127/trace8/jeu2.
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\bourgogne4\run2.ps1 *> C:\dev\game\tools\bourgogne4\run2.log"'}
Set-Location C:\dev\game
while (-not (Select-String -Path tools\bourgogne4\run.log -Pattern 'F.?I.?N.?I' -Quiet)) { Start-Sleep -Seconds 30 }
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null
python tools/zone24/retirer.py
$env:CASA_QUARTIERS = 'bourgogne4'; python tools/zone24/manifeste.py
$env:CASA_QUARTIERS = $null
$retrait = @('assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb', 'tuiles/tile_-1_-1.glb', 'assets/cafes_parts/cafes_0.glb', 'assets/cafes_parts/cafes_1.glb')
$rep = @(python -c "import json; print(','.join(sorted({r['url'] for r in json.load(open('assets/bourgogne4/reperes.json'))['reperes']})))")
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + $retrait + @(($rep -join ',').Split(',') | Where-Object { $_ })
$urls = @($urls | Select-Object -Unique)
$filtre = @(python tools/mur_foret/empreintes.py ($urls -join ','))
$urls = @(($filtre -join ',').Split(',') | Where-Object { $_ })
"URLS a importer : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_SUPPRIMER = ''
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=bourgogne4_8_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprim') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''
$tu = @()
foreach ($t in @(@('tuiles/tile_-2_-1.glb', 'SM_tile__2__1'), @('tuiles/tile_-1_-1.glb', 'SM_tile__1__1'), @('tuiles/tile_0_-1.glb', 'SM_tile_0__1'))) {
  if ($urls -contains $t[0]) { $tu += $t[1] }
}
if ($tu.Count -gt 0) {
  $env:CASA_TUILES = ($tu -join ',')
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\bourgogne4\apres2.log
  $env:CASA_TUILES = ''
}
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\bourgogne4\construire2.log
Get-Content tools\bourgogne4\construire2.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bourgogne4_20261127/trace8 jeu2
"FINI " + (Get-Date)
