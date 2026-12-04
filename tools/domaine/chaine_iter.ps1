# Chaine complete d'une iteration : import de la LUT cuite dans le projet, reconstruction du
# paquet, nouvelle campagne de captures avec LUT, mesure de la distance de domaine.
param(
    [string[]]$Heures = @('11.5', '14.0', '16.5'),
    [int]$Vues = 4,
    [switch]$SansBuild,
    [switch]$Bilan
)
$ErrorActionPreference = 'Continue'
$Editeur = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$Projet = 'C:\dev\Casa\Casa.uproject'
$Build = 'C:\dev\game\tools\unreal\construire_windows.ps1'

Get-Process UnrealEditor, Casa -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

Write-Host '--- 1. import de la LUT dans T_Casa_Lut (installateur + diagnostic vehicules) ---'
$env:SANS_QUIT = '1'
# Appel DIRECT (et non Start-Process) : avec Start-Process, l'argument -ExecCmds contenant un
# espace (« py C:\…\script.py ») arrive coupe a Unreal et le script ne s'execute jamais —
# 11 minutes d'editeur lance pour rien, constatees dans le journal.
& $Editeur $Projet "-ExecCmds=py C:/dev/game/tools/unreal/installer_et_diag.py" `
    -nosplash -nop4 -unattended -abslog='C:\dev\game\tools\unreal\chaine_iter.log'
Start-Sleep -Seconds 10

Write-Host '--- 2. reconstruction ---'
if (-not $SansBuild) {
    & $Build -Sortie 'C:\dev\Casa-builds' -Projet $Projet |
        Select-String -Pattern 'BUILD SUCCESSFUL|BUILD FAILED'
}

Write-Host '--- 3. campagne de captures + mesure ---'
Set-Location 'C:\dev\game\tools\domaine'
python corpus_sans_lut.py --avec-lut $Vues ($Heures -join ',')
$env:DOMAINE_NOTRE = 'C:\dev\game\resultats_opencode\domaine_nu_avec_lut'
python comparer_domaine.py
python comparer_par_heure.py
if ($Bilan) {
    python rapport_domaine.py --force 0.7 0.55 0.8
    python espace_domaine.py --points 90 --force 0.7 0.55 0.8
    python multispectre.py 'C:\dev\game\resultats_opencode\domaine_nu_avec_lut' `
        'C:\dev\game\comparaisons\domaine_gta6' 6
}
