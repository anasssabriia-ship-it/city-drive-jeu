param([string]$Sortie = 'C:\dev\Casa-builds', [string]$Projet = 'C:\dev\Casa\Casa.uproject', [switch]$SansCompilation, [switch]$EditeurCompile, [switch]$ReutiliserCuisson)
$ErrorActionPreference = 'Stop'
$UE = 'C:\Program Files\Epic Games\UE_5.8'
# (2026-11-16) un Casa.exe ouvert bloque l'archivage : le .ucas n'était pas recopié et le jeu mélangeait ancien et nouveau contenu
$Ouverts = Get-Process Casa -ErrorAction SilentlyContinue
if ($Ouverts) { Write-Host 'Casa.exe ouvert : fermé avant la build'; $Ouverts | Stop-Process -Force; Start-Sleep -Seconds 2 }
$ArgsUAT = @('BuildCookRun', "-project=$Projet", '-noP4', '-platform=Win64', '-clientconfig=Development', '-cook', '-stage', '-pak', '-archive', "-archivedirectory=$Sortie", '-utf8output', '-unattended', '-CrashReporter',
    # (2026-11-13) SandboxCharacter_CMC/Mover_ABP (exemples GASP, inutilisés) exigent MovieSceneAnimMixer, désactivé
    # exprès (plantage à l'apparition des piétons) : leurs 2 erreurs de chargement ne doivent pas bloquer la cuisson
    '-IgnoreCookErrors')
# Seulement pour des changements C++ sans modification des assets ni de leurs references.
if ($ReutiliserCuisson) { $ArgsUAT = @($ArgsUAT | Where-Object { $_ -ne '-cook' }); $ArgsUAT += '-skipcook' }
if (!$SansCompilation) { $ArgsUAT += '-build' }
if ($EditeurCompile) { $ArgsUAT += '-nocompileeditor' }
& "$UE\Engine\Build\BatchFiles\RunUAT.bat" @ArgsUAT
if ($LASTEXITCODE -ne 0) { throw "Build Windows échouée ($LASTEXITCODE)" }
# (2026-11-13) données lues à l'exécution (routes, sol, fiches des voitures, roues de la circulation…) : hors des .pak,
# à côté du jeu (FPaths::ProjectDir()/Donnees) ; sans cette copie la version autonome gardait d'anciennes données
$Donnees = Join-Path (Split-Path $Projet) 'Donnees'
$Cible = Join-Path $Sortie 'Windows\Casa\Donnees'
# (2026-12-04) sans les sauvegardes (*.bak-*, *.avant*) : jamais lues par le jeu, 3,7 Go de copies d'instances.bin
robocopy $Donnees $Cible /E /XF *.bak* *.avant* /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "copie des données ratée ($LASTEXITCODE)" }
Get-ChildItem $Cible -Recurse -File | Where-Object { $_.Name -match '\.bak|\.avant' } | Remove-Item -Force
Write-Host "Données copiées dans $Cible"
# (2026-12-04) StagedBuilds = copie intermédiaire identique à l'archive ($Sortie), refaite à chaque build : 11,5 Go sur C:
Remove-Item (Join-Path (Split-Path $Projet) 'Saved\StagedBuilds') -Recurse -Force -ErrorAction SilentlyContinue
# (2026-11-21) robocopy rend 1 quand la copie réussit : sans ceci le script finissait en « échec » (code 1)
exit 0
