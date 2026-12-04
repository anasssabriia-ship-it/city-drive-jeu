# Zerktouni -> Roudani (2026-12-04) : chaîne Unreal des tracés de l'utilisateur (tools/zerktouni_roudani/annotations.json).
# Fichiers déjà faits : placer_zr.py (assets/zerktouni_roudani/reperes.json + zone vidée), conflits.py --appliquer (9 repères
# de bourgogne2/3/4 retirés de leurs zones), murs_caches.py (commercial à murs), aizzaim_alwaha (tools/zerktouni/fiches),
# normaliser_facade.py, jardinières (geom_jardin.py + blender_jardin.py), croissants.py (SM_sys_median_corps), textures du
# trottoir gris (assets/trottoir_jaune/T_MR_Trottoir_C/_N.png). Même chaîne que tools/bourgogne4/run.ps1, plus :
# bâtiments indépendants reposés (zones vidées sautées), terre-pleins gazonnés réimportés, textures du trottoir réimportées,
# instances des jardinières retirées (sur l'instances.bin actuel, sauvegarde .bak-20261204-zerktouni).
#   lancement détaché (survit à la fin de la session Claude) :
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\zerktouni_roudani\run.ps1 *> C:\dev\game\tools\zerktouni_roudani\run.log"'}
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null
python tools/zone24/retirer.py
$env:CASA_QUARTIERS = 'zerktouni_roudani'; python tools/zone24/manifeste.py
$env:CASA_QUARTIERS = $null
# à importer : blocs / tuiles changés par le retrait + repères de la zone + repères des zones voisines dont des copies ont été
# retirées (conflits.json : leurs acteurs sont reposés sans les copies retirées), filtrés par les empreintes
$rep = @(python -c "import json; print(','.join(sorted({r['url'] for r in json.load(open('assets/zerktouni_roudani/reperes.json'))['reperes']} | {r['url'] for r in json.load(open('tools/zerktouni_roudani/conflits.json'))})))")
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @(($rep -join ',').Split(',') | Where-Object { $_ })
$urls = @($urls | Select-Object -Unique)
"URLS (avant filtre) : " + $urls.Count + ' : ' + ($urls -join ' ')
$filtre = @()
if ($urls.Count -gt 0) { $filtre = @(python tools/mur_foret/empreintes.py ($urls -join ',')) }
$urls = @(($filtre -join ',').Split(',') | Where-Object { $_ })
"URLS a importer : " + $urls.Count + ' : ' + ($urls -join ' ')
$env:CASA_SUPPRIMER = ''
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=zerktouni_roudani_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprim') -join ' | ')
}
$env:CASA_IMPORT_URLS = ''
# bâtiments indépendants de Bourgogne / Zerktouni nord : reposés, ceux des zones vidées (retires_par_zone.json) sautés
$env:CASA_INDEP_TUILES = 'tile_-1_-1,tile_-1_-2'
$p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/independants/poser_batiments.py"','-unattended','-nosplash','-log=zerktouni_roudani_indep.log' -PassThru; $p.WaitForExit()
$env:CASA_INDEP_TUILES = ''
"independants : " + ((Get-Content tools\independants\journaux\poser_batiments.txt -ErrorAction SilentlyContinue | Select-Object -Last 4) -join ' | ')
# terre-pleins gazonnés sans les croissants 6 / 7, puis textures du trottoir gris
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/terre_plein_import.py -unattended -nosplash -nullrhi *> tools\zerktouni_roudani\terre_plein.log
"terre-pleins : " + ((Get-Content export_unreal\terre_plein_import.txt -ErrorAction SilentlyContinue | Select-Object -First 2) -join ' | ')
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/zerktouni_roudani/unreal_trottoir_gris.py -unattended -nosplash -nullrhi *> tools\zerktouni_roudani\trottoir.log
"trottoir : " + ((Get-Content tools\zerktouni_roudani\unreal_trottoir_gris.txt -ErrorAction SilentlyContinue) -join ' | ')
# réglages d'après import (matériaux des tuiles, collisions, Nanite des transparents)
$env:CASA_TUILES = 'SM_tile__1__1,SM_tile__1__2'
& $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\zerktouni_roudani\apres.log
$env:CASA_TUILES = ''
# instances : plantations / mobilier retirés des jardinières (sur l'instances.bin actuel)
if (-not (Test-Path C:\dev\Casa\Donnees\instances.bin.bak-20261204-zerktouni)) { Copy-Item C:\dev\Casa\Donnees\instances.bin C:\dev\Casa\Donnees\instances.bin.bak-20261204-zerktouni }
python tools/zerktouni_roudani/instances_zr.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\zerktouni_roudani\construire.log
Get-Content tools\zerktouni_roudani\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/zerktouni_roudani_20261204 jeu1
"FINI " + (Get-Date)
