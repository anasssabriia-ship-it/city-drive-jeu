# Bourgogne 4 (2026-11-27) : chaîne Unreal des tracés 1..10 de l'utilisateur (comparaisons/annotations_carte_20261127b.json).
# PAS LANCÉE : l'utilisateur la lance après avoir vu le placement (comparaisons/bourgogne4_20261127/placement.jpg).
# Les fichiers sont déjà faits (tools/bourgogne4 : ilots.py, villa_module.py, beige_court.py, placer.py, couleurs.py,
# partages.py ; blanc_vitre_miroir par tools/bourgogne2/miroir.py). Même chaîne que tools/bourgogne3/run.ps1 :
# attend seulement qu'aucun Casa / UnrealEditor / UnrealEditor-Cmd ne tourne ; retrait (toutes zones, tools/zone24/retirer.py),
# manifeste (CASA_QUARTIERS=bourgogne4), liste filtrée par tools/mur_foret/empreintes.py (fichier + positions inchangés depuis
# le dernier import réussi => rien à faire), import par lots de 15, suppression de beige_court_c1 remplacé, unreal_apres
# pour les tuiles changées, instances, construction, captures (comparaisons/bourgogne4_20261127/tour.csv, 8 vues -> jeu1).
# NB : retirer.py relancé écrit une liste vide s'il a déjà été passé (fichiers déjà à jour) : les blocs / tuiles touchés
# par le retrait de bourgogne4 sont donc listés ici en dur (empreintes.py ne garde que ceux qui ont changé depuis l'import).
#   lancement détaché (survit à la fin de la session Claude) :
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\bourgogne4\run.ps1 *> C:\dev\game\tools\bourgogne4\run.log"'}
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null
python tools/zone24/retirer.py
$env:CASA_QUARTIERS = 'bourgogne4'; python tools/zone24/manifeste.py
$env:CASA_QUARTIERS = $null
# à importer : blocs / tuiles changés par le retrait + repères de bourgogne4, filtrés par les empreintes
$retrait = @('tuiles/tile_-2_-1.glb', 'tuiles/tile_-1_-1.glb', 'tuiles/tile_0_-1.glb', 'assets/centre_buildings_parts/centre_buildings_3.glb',
  'assets/centre_buildings_parts/centre_buildings_0.glb', 'assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb', 'assets/cafes_parts/cafes_0.glb',
  'assets/zerktouni_buildings_parts/zerktouni_buildings_1.glb', 'assets/centre_buildings_parts/centre_buildings_4.glb', 'assets/cafes_parts/cafes_1.glb')
$rep = @(python -c "import json; print(','.join(sorted({r['url'] for r in json.load(open('assets/bourgogne4/reperes.json'))['reperes']})))")
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + $retrait + @(($rep -join ',').Split(',') | Where-Object { $_ })
$urls = @($urls | Select-Object -Unique)
"URLS (avant filtre) : " + $urls.Count + ' : ' + ($urls -join ' ')
$filtre = @()
if ($urls.Count -gt 0) { $filtre = @(python tools/mur_foret/empreintes.py ($urls -join ',')) }
$urls = @(($filtre -join ',').Split(',') | Where-Object { $_ })
"URLS a importer : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_SUPPRIMER = 'SM_bourgogne4_beige_court_c1'
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=bourgogne4_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprim') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''
# tuiles changées par le retrait : réglages d'après import (unreal_apres)
$tu = @()
foreach ($t in @(@('tuiles/tile_-2_-1.glb', 'SM_tile__2__1'), @('tuiles/tile_-1_-1.glb', 'SM_tile__1__1'), @('tuiles/tile_0_-1.glb', 'SM_tile_0__1'))) {
  if ($urls -contains $t[0]) { $tu += $t[1] }
}
if ($tu.Count -gt 0) {
  $env:CASA_TUILES = ($tu -join ',')
  "unreal_apres : " + $env:CASA_TUILES
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\bourgogne4\apres.log
  $env:CASA_TUILES = ''
}
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\bourgogne4\construire.log
Get-Content tools\bourgogne4\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bourgogne4_20261127 jeu1
"FINI " + (Get-Date)
