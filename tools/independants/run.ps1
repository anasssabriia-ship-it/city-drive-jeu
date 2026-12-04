# Bâtiments indépendants (2026-11-30) : chaîne Unreal du quartier test (Bourgogne tile_-1_-1 + Zerktouni nord tile_-1_-2).
# Fichiers déjà faits par : python tools/independants/decouper.py --ecrire  (glb par tuile, manifeste, tuiles / blocs allégés)
#   lancement détaché (survit à la fin de la session Claude) :
#   Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -ExecutionPolicy Bypass -Command "& C:\dev\game\tools\independants\run.ps1 *> C:\dev\game\tools\independants\journaux\run.log"'}
#   -SansTest : sans le test de bout en bout ; -SansConstruction : sans construction ni captures ;
#   -DepuisPoser : reprend à la pose des acteurs (assets et réimports déjà faits)
param([switch]$SansTest, [switch]$SansConstruction, [switch]$SansImport, [switch]$DepuisPoser)
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 30 }
"DEBUT " + (Get-Date)
$c = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'; $e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$U = 'C:\dev\Casa\Casa.uproject'; $Jn = 'C:\dev\game\tools\independants\journaux'
function Editeur($script, $nom) {
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList $U, "-ExecCmds=`"py $script`"", '-unattended', '-nosplash', "-log=independants_$nom.log" -PassThru; $p.WaitForExit()
  "  [$nom] fini " + (Get-Date)
}
if (-not $SansImport) {
  if (-not $DepuisPoser) {
  # 1) assets (commandlet) : matériaux des blocs, un StaticMesh par bâtiment, catalogue
  & $c $U -run=pythonscript -script=C:/dev/game/tools/independants/importer_assets.py -unattended -nosplash -nullrhi *> "$Jn\importer_assets.log"
  Get-Content "$Jn\importer_assets.txt"
  # 2) tuiles et blocs allégés : réimport (filtré par les empreintes) ; blocs vidés entièrement : acteurs supprimés (un glb
  #    sans aucun triangle ne s'importe pas)
  $m = Get-Content assets\independants\batiments.json -Raw | ConvertFrom-Json
  $vides = @(python -c "import sys; sys.path.insert(0,'tools/independants'); import vides; print(','.join(vides.vides()))")
  $vides = @(($vides -join ',').Split(',') | Where-Object { $_ })
  $ch = @(python -c "import sys; sys.path.insert(0,'tools/independants'); import vides; print(','.join(vides.changes()))")
  $urls = @(($ch -join ',').Split(',') | Where-Object { $_ -and ($vides -notcontains $_) })
  $urls = @((python tools/mur_foret/empreintes.py ($urls -join ',')).Split(',') | Where-Object { $_ })
  "URLS a importer : " + ($urls -join ' ') + " ; blocs vides : " + ($vides -join ' ')
  $env:CASA_SUPPRIMER = (@($vides | ForEach-Object { 'SM_' + ($_ -replace '^assets/', '' -replace '\.glb$', '' -replace '/', '_') }) -join ',')
  for ($i = 0; $i -lt [Math]::Max($urls.Count, 1); $i += 15) {
    $env:CASA_IMPORT_URLS = ($urls[$i..([Math]::Min($i + 14, $urls.Count - 1))] -join ',')
    if (-not $env:CASA_IMPORT_URLS) { $env:CASA_IMPORT_URLS = 'aucune' }
    Editeur 'C:/dev/game/tools/mur_foret/import_unreal.py' "import_$i"
    "lot $i : " + ((Get-Content tools\mur_foret\import_unreal.txt | Select-String 'RAT|Traceback|supprim|repos') -join ' | ')
    $env:CASA_SUPPRIMER = ''
  }
  $env:CASA_IMPORT_URLS = ''
  # blocs vides : empreinte notée (fichier vide, acteurs supprimés) pour que les chaînes suivantes ne tentent pas de les importer
  if ($vides.Count -gt 0) { python -c "import sys, json; sys.path.insert(0,'tools/mur_foret'); import empreintes as e; m = json.load(open('export_unreal/manifeste.json', encoding='utf8')); d = e.charger(); d.update({u: e.calculer(u, m) for u in sys.argv[1].split(',')}); json.dump(d, open(e.FICHIER, 'w', encoding='utf8'), indent=0, sort_keys=True)" ($vides -join ',') }
  $tu = @()
  foreach ($t in $m.quartier) { if ($urls -contains "tuiles/$t.glb") { $tu += 'SM_' + ($t -replace '-', '_') } }
  if ($tu.Count -gt 0) {
    $env:CASA_TUILES = ($tu -join ','); "unreal_apres : " + $env:CASA_TUILES
    & $c $U -run=pythonscript -script=C:/dev/game/tools/grand_chantier/unreal_apres.py -unattended -nosplash -nullrhi *> "$Jn\apres.log"
    $env:CASA_TUILES = ''
  }
  }
  # 3) un acteur par bâtiment + état de référence ; 4) relecture à vide (doit trouver 0 modification)
  Editeur 'C:/dev/game/tools/independants/poser_batiments.py' 'poser'
  Get-Content "$Jn\poser_batiments.txt"
  Editeur 'C:/dev/game/tools/independants/relire_editeur.py' 'relire0'
  Get-Content "$Jn\relire_editeur.txt"
  Copy-Item "$Jn\relire_editeur.txt" "$Jn\relire_editeur_a_vide.txt" -Force
}
if (-not $SansTest) { & C:\dev\game\tools\independants\test\run_test.ps1 }
if (-not $SansConstruction) {
  # (le rangement vers la clé USB déplace Saved\StagedBuilds : pas pendant qu'il le fait)
  while (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'Robocopy.exe' -and $_.CommandLine -like '*StagedBuilds*' }) { Start-Sleep 30 }
  & C:\dev\game\tools\unreal\construire_windows.ps1 *> "$Jn\construire.log"
  Get-Content "$Jn\construire.log" -Tail 2
  python tools/villas_reference/capturer.py comparaisons/independants_20261130 jeu1
}
"FINI " + (Get-Date)
