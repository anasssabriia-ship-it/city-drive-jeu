# Test de bout en bout (2026-11-30) des modifications faites à la main (tools/independants) ; appelé par ../run.ps1.
# 1) imite l'utilisateur (supprime A, déplace B et un repère R, glisse Z01 du catalogue) ; 2) relecture ; 3) réimports
# (bâtiments de la tuile + le modèle de R forcé) ; 4) vérification ; 5) remise en état (editions.json d'avant, ajout enlevé,
# réimports) ; 6) relecture (doit retrouver l'état d'avant) + vérification. Résultats : journaux/test_verifier_*.txt
Set-Location C:\dev\game
$e = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'; $U = 'C:\dev\Casa\Casa.uproject'
$Jn = 'C:\dev\game\tools\independants\journaux'; $Ed = 'C:\dev\game\assets\independants\editions.json'
function Editeur($script, $nom) {
  $p = Start-Process $e -WindowStyle Hidden -ArgumentList $U, "-ExecCmds=`"py $script`"", '-unattended', '-nosplash', "-log=independants_$nom.log" -PassThru; $p.WaitForExit()
  "  [$nom] fini " + (Get-Date)
}
"TEST DEBUT " + (Get-Date)
if (Test-Path $Ed) { Copy-Item $Ed "$Ed.avant_test" -Force } else { Remove-Item "$Ed.avant_test" -ErrorAction SilentlyContinue }
Editeur 'C:/dev/game/tools/independants/test/test_modifier.py' 'test_modifier'; Get-Content "$Jn\test_modifier.txt"
Editeur 'C:/dev/game/tools/independants/relire_editeur.py' 'test_relire'; Get-Content "$Jn\relire_editeur.txt"
$etat = Get-Content "$Jn\test_etat.json" -Raw | ConvertFrom-Json
function Reimports {
  $env:CASA_INDEP_TUILES = 'tile_-1_-1'; Editeur 'C:/dev/game/tools/independants/poser_batiments.py' 'test_poser'; $env:CASA_INDEP_TUILES = ''
  Get-Content "$Jn\poser_batiments.txt"
  $env:CASA_IMPORT_URLS = $etat.R_url; $env:CASA_IMPORT_FORCER = '1'
  Editeur 'C:/dev/game/tools/mur_foret/import_unreal.py' 'test_import'
  $env:CASA_IMPORT_URLS = ''; $env:CASA_IMPORT_FORCER = ''
  Get-Content tools\mur_foret\import_unreal.txt
}
Reimports
$env:CASA_TEST_PHASE = 'modifie'; Editeur 'C:/dev/game/tools/independants/test/test_verifier.py' 'test_verif1'; Get-Content "$Jn\test_verifier_modifie.txt"
# remise en état
Editeur 'C:/dev/game/tools/independants/test/test_retablir.py' 'test_retablir'; Get-Content "$Jn\test_retablir.txt"
Copy-Item $Ed "$Jn\editions_pendant_test.json" -Force
if (Test-Path "$Ed.avant_test") { Copy-Item "$Ed.avant_test" $Ed -Force } else { Remove-Item $Ed -Force }
Reimports
Editeur 'C:/dev/game/tools/independants/relire_editeur.py' 'test_relire2'; Get-Content "$Jn\relire_editeur.txt"
$env:CASA_TEST_PHASE = 'retabli'; Editeur 'C:/dev/game/tools/independants/test/test_verifier.py' 'test_verif2'; Get-Content "$Jn\test_verifier_retabli.txt"
$env:CASA_TEST_PHASE = ''
"TEST FINI " + (Get-Date)
