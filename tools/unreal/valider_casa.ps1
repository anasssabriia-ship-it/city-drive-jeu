param(
    [ValidateSet('entree', 'stationnaire', 'conduite', 'circulation')][string]$Scenario = 'entree',
    [int]$Duree = 90,
    [string]$Executable = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe',
    [string]$Sortie = '',
    [string]$Projet = 'C:\dev\Casa\Casa.uproject'
)
$ErrorActionPreference = 'Stop'
if (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'Casa.exe' -or ($_.Name -eq 'UnrealEditor.exe' -and $_.CommandLine -like "*$Projet*") }) { throw 'Une session du jeu est active ; aucun processus ne sera arrêté par ce script.' }
if (!$Sortie) { $Sortie = "C:\dev\game\comparaisons\unreal_stabilisation_20261112\$Scenario-" + (Get-Date -Format HHmmss) }
New-Item -ItemType Directory -Path $Sortie -Force | Out-Null
$Arguments = @('-windowed', '-ResX=1280', '-ResY=720', '-unattended', '-NoLiveCoding', "-abslog=$Sortie\jeu.log", "-CasaValidation=$Duree", "-CasaValidationSortie=$Sortie", '-dpcvars=r.Shadow.Virtual.Enable=0,sg.ShadowQuality=2,sg.GlobalIlluminationQuality=1,sg.ReflectionQuality=1,r.DistanceFieldShadowing=0')
if ($Executable -like '*UnrealEditor.exe') { $Arguments = @($Projet, '-game') + $Arguments }
if ($Scenario -eq 'entree') { $Arguments += '-CasaTest' }
if ($Scenario -eq 'conduite') { $Arguments += @('-CasaSansVie', '-CasaConduite=C:\dev\game\comparaisons\unreal_stabilisation_20261112\parcours.txt', "-CasaConduiteSortie=$Sortie") }
$p = Start-Process -FilePath $Executable -ArgumentList $Arguments -PassThru
$p.WaitForExit()
$Code = $p.ExitCode
$Texte = Get-Content "$Sortie\jeu.log" -Raw
$Resultat = [ordered]@{
    scenario = $Scenario; code_sortie = $Code
    erreurs_critiques = ([regex]::Matches($Texte, 'Fatal error:|Assertion failed:|DXGI_ERROR_DEVICE_(?:HUNG|REMOVED)')).Count
    alertes_pietons = ([regex]::Matches($Texte, 'stuck and failed to move')).Count
    reprises_pietons = ([regex]::Matches($Texte, '\[pietons\] reprise')).Count
    entree_terminee = $Texte.Contains('au volant')
    sortie_terminee = $Texte.Contains('descendu')
}
if ($Scenario -eq 'conduite') {
    $Bilan = [regex]::Match($Texte, '\[conduite\] fin : (\d+) incidents \(trous (\d+), chutes (\d+), blocages (\d+)\)')
    $Resultat.parcours_termines = ([regex]::Matches($Texte, '\[conduite\] parcours .+ fini')).Count
    $Resultat.conduite_terminee = $Bilan.Success
    if ($Bilan.Success) {
        $Resultat.trous = [int]$Bilan.Groups[2].Value
        $Resultat.chutes = [int]$Bilan.Groups[3].Value
        $Resultat.blocages = [int]$Bilan.Groups[4].Value
    }
    $Resultat.supports_simples = ([regex]::Matches($Texte, '\[conduite\] support simple')).Count
}
if ($Scenario -eq 'circulation') {
    $Trafic = Get-Content "$Sortie\circulation.json" -Raw | ConvertFrom-Json
    $Pietons = Get-Content "$Sortie\pietons.json" -Raw | ConvertFrom-Json
    $Passages = @(Import-Csv "$Sortie\franchissements.csv")
    $Resultat.circulation = $Trafic
    $Resultat.pietons = $Pietons
    $Resultat.feux_franchis_interdits = @($Passages | Where-Object { [int]$_.feu_0_vert_1_orange_2_rouge -gt 0 }).Count
    $Resultat.carrefours_sans_reservation = @($Passages | Where-Object { $_.voiture -ne $_.reservation_voiture }).Count
    $Resultat.passages_a_feux = @($Passages | Where-Object { [int]$_.feu_0_vert_1_orange_2_rouge -ge 0 }).Count
}
$Resultat | ConvertTo-Json -Depth 5 | Set-Content "$Sortie\resultat.json" -Encoding UTF8
$Resultat | ConvertTo-Json -Depth 5
if ($Code -ne 0 -or $Resultat.erreurs_critiques -gt 0) { throw "Échec du test : $Sortie" }
if ($Scenario -eq 'entree' -and (!$Resultat.entree_terminee -or !$Resultat.sortie_terminee)) { throw "Entrée/sortie incomplète : $Sortie" }
if ($Scenario -eq 'conduite' -and (!$Resultat.conduite_terminee -or $Resultat.trous -gt 0 -or $Resultat.chutes -gt 0 -or $Resultat.blocages -gt 0)) { throw "Conduite non validée : $Sortie" }
if ($Scenario -eq 'circulation' -and ($Trafic.vehicules -lt 40 -or $Pietons.pietons -lt 60 -or $Trafic.carrefours_franchis -lt 5 -or $Resultat.passages_a_feux -lt 3 -or $Trafic.distance_roulee_m -lt 1000 -or $Pietons.distance_marchee_m -lt 1000 -or $Trafic.attentes_feu -lt 1 -or $Resultat.feux_franchis_interdits -gt 0 -or $Resultat.carrefours_sans_reservation -gt 0)) { throw "Circulation non validee : $Sortie" }
Write-Host "Résultats conservés : $Sortie"
