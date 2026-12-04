# Bourgogne 3 (2026-11-27) : chaîne Unreal des annotations 1..10 de l'utilisateur (comparaisons/annotations_carte_20261127.json).
# Les fichiers sont déjà faits (tools/bourgogne3 : decouper_alr.py, rangee_codex.py, abtal_rouge.py, textures.py, ecole.py,
# palissade.py, placer.py, partages.py). Contrairement à Bourgogne 2 : n'attend AUCUNE autre chaîne, seulement qu'aucun
# Casa / UnrealEditor / UnrealEditor-Cmd ne tourne ; la liste des modèles à importer est filtrée par
# tools/mur_foret/empreintes.py (fichier + positions inchangés depuis le dernier import réussi => rien à faire).
# Étapes : retrait des bâtiments / de l'impasse #4 (toutes zones, tools/zone24/retirer.py), fermeture du tronçon 26053 à la
# circulation (routes.bin), manifeste (zones de tools/zone24/zones.json), import par lots des blocs / tuiles vidés et des
# repères de bourgogne3 + suppression des acteurs remplacés (abtal, cloture_metal, mur_19 : tools/bourgogne3/supprimer.txt),
# réglages de la tuile -1_-1, instances, construction, captures (comparaisons/bourgogne3_20261127/jeu1).
#   powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\bourgogne3\run.ps1 *> C:\dev\game\tools\bourgogne3\run.log
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$env:CASA_ZONE = $null
python tools/zone24/retirer.py
python tools/bourgogne3/fermer_route.py
$env:CASA_QUARTIERS = 'bourgogne3'; python tools/zone24/manifeste.py
$env:CASA_QUARTIERS = $null
# à importer : blocs / tuiles changés par le retrait + repères de bourgogne3, filtrés par les empreintes
$rep = @(python -c "import json; print(','.join(sorted({r['url'] for r in json.load(open('assets/bourgogne3/reperes.json'))['reperes']})))")
$urls = @((Get-Content tools\zone24\urls_retrait.txt -Raw).Trim().Split(',') | Where-Object { $_ }) + @(($rep -join ',').Split(',') | Where-Object { $_ })
$urls = @($urls | Select-Object -Unique)
"URLS (avant filtre) : " + $urls.Count + ' : ' + ($urls -join ' ')
$filtre = @()
if ($urls.Count -gt 0) { $filtre = @(python tools/mur_foret/empreintes.py ($urls -join ',')) }
$urls = @(($filtre -join ',').Split(',') | Where-Object { $_ })
"URLS a importer : " + $urls.Count + ' : ' + ($urls -join ' ')
$sup = (Get-Content tools\bourgogne3\supprimer.txt -Raw).Trim()
"A SUPPRIMER : " + $sup
$env:CASA_SUPPRIMER = $sup
$lots = 0
for ($i = 0; $i -lt $urls.Count; $i += 15) {
  $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash',"-log=bourgogne3_$i.log" -PassThru; $p.WaitForExit()
  "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprim') -join ' | ')
  $env:CASA_SUPPRIMER = ''; $lots++
}
if ($lots -eq 0 -and $sup) {
  # (rien à importer mais des acteurs à supprimer : un passage sur un repère déjà importé, laissé tel quel)
  $env:CASA_IMPORT_URLS = 'assets/bourgogne3/abtal_rouge.glb'
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject','-ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"','-unattended','-nosplash','-log=bourgogne3_sup.log' -PassThru; $p.WaitForExit()
  "suppression : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprim') -join ' | ')
}
$env:CASA_SUPPRIMER = ''; $env:CASA_IMPORT_URLS = ''
# (empreintes des modèles retirés oubliées : s'ils reviennent un jour, ils seront réimportés et reposés)
python -c "import json; f='tools/mur_foret/import_empreintes.json'; d=json.load(open(f, encoding='utf8')); [d.pop(u, None) for u in ('assets/bourgonne/abtal.glb', 'assets/bourgogne_retouches/cloture_metal.glb', 'assets/bourgogne2/mur_19.glb')]; json.dump(d, open(f, 'w', encoding='utf8'), indent=0, sort_keys=True)"
if ($urls -contains 'tuiles/tile_-1_-1.glb') {
  $env:CASA_TUILES = 'SM_tile__1__1'
  & $c C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> tools\bourgogne3\apres.log
  $env:CASA_TUILES = ''
}
Copy-Item C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier C:\dev\Casa\Donnees\instances.bin -Force
python tools/grand_chantier/instances_gc.py
& C:\dev\game\tools\unreal\construire_windows.ps1 *> tools\bourgogne3\construire.log
Get-Content tools\bourgogne3\construire.log -Tail 2
python tools/villas_reference/capturer.py comparaisons/bourgogne3_20261127 jeu1
"FINI " + (Get-Date)
