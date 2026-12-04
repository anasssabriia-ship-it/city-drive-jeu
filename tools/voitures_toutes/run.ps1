# (2026-11-30) Chaîne « Casabus dans la circulation + toutes les voitures conduisibles ».
# Attend que l'éditeur / les compilations des autres chaînes soient finis (vérification toutes les 2 min), puis :
#   1. chaine.py dans l'éditeur (commandlet) ; 2. finir.py (fiches + sons) ; 3. compilation CasaEditor (C++) ;
#   4. essais -CasaTest -CasaTestTrafic -CasaTestModele=<x> (UnrealEditor -game), captures -> comparaisons/voitures_bus_20261130 ;
#   5. (option -Build) construire_windows.ps1 pour la version portable.
# Lancer détaché (survit à la fin de la session Claude) :
#   Invoke-CimMethod Win32_Process Create @{CommandLine='powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\voitures_toutes\run.ps1'}
param([string]$Etapes = '1234', [string[]]$Modeles = @('casabus', 'bmw_m8', 'cs_vehCar_vehicle02', 'cs_vehBus_vehicle10', 'lada_jigouli', ''), [switch]$Build, [string]$EtapesChaine = '')
$ErrorActionPreference = 'Continue'
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
$Ici = 'C:\dev\game\tools\voitures_toutes'
$J = Join-Path $Ici 'journaux'; New-Item -ItemType Directory -Force $J | Out-Null
$Captures = 'C:\dev\game\comparaisons\voitures_bus_20261130'; New-Item -ItemType Directory -Force $Captures | Out-Null
$Moi = $PID
function Note($m) { $l = "$(Get-Date -Format 'HH:mm:ss') $m"; Add-Content -Path (Join-Path $J 'run.log') -Value $l -Encoding utf8; Write-Host $l }
function Occupe {
    $p = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^(UnrealEditor|UnrealBuildTool|dotnet|ShaderCompileWorker|Casa$)' })
    $c = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessId -ne $Moi -and $_.CommandLine -match 'independants\\run\.ps1|construire_windows|RunUAT|AutomationTool' -and $_.CommandLine -notmatch 'voitures_toutes' })
    return @($p | ForEach-Object { $_.Name }) + @($c | ForEach-Object { 'cmd:' + $_.ProcessId })
}
function Attendre {
    while ($true) {
        $o = Occupe
        if ($o.Count -eq 0) { return }
        Note "attente (occupé : $($o -join ', '))"
        Start-Sleep -Seconds 120
    }
}
Note "=== début, étapes $Etapes"
if ($Etapes -match '1') {
    Attendre
    Note 'éditeur : chaine.py'
    if ($EtapesChaine) { $env:CASA_ETAPES = $EtapesChaine }
    & "$UE\Binaries\Win64\UnrealEditor-Cmd.exe" 'C:\dev\Casa\Casa.uproject' '-run=pythonscript' '-script=C:/dev/game/tools/voitures_toutes/chaine.py' '-unattended' '-nop4' '-nosplash' "-abslog=$J\chaine_editeur.log" | Out-Null
    Note "chaine.py fini ($LASTEXITCODE)"
}
if ($Etapes -match '2') {
    & python -X utf8 (Join-Path $Ici 'finir.py') *>> (Join-Path $J 'finir.log')
    Note "finir.py ($LASTEXITCODE)"
}
if ($Etapes -match '3') {
    Attendre
    Note 'compilation CasaEditor'
    & "$UE\Build\BatchFiles\Build.bat" CasaEditor Win64 Development '-Project=C:\dev\Casa\Casa.uproject' -WaitMutex *> (Join-Path $J 'compilation.log')
    Note "compilation ($LASTEXITCODE)"
    if ($LASTEXITCODE -ne 0) { Note 'compilation ratée : arrêt'; exit 1 }
}
if ($Etapes -match '4') {
    $Shots = 'C:\dev\Casa\Saved\Screenshots\WindowsEditor'
    foreach ($m in $Modeles) {
        Attendre
        $nom = if ($m) { $m } else { 'plus_proche' }
        $d = Join-Path $Captures $nom; New-Item -ItemType Directory -Force $d | Out-Null
        $avant = @(Get-ChildItem $Shots -Filter *.png -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
        $a = @('C:\dev\Casa\Casa.uproject', '-game', '-windowed', '-ResX=1280', '-ResY=720', '-CasaTest', '-CasaTestTrafic', "-abslog=$J\essai_$nom.log", "-CasaValidationSortie=$d")
        if ($m -eq 'parking') { $a += '-CasaDepart=-329000,80500' }   # parking Megarama : la voiture garée la plus proche
        elseif ($m) { $a += "-CasaTestModele=$m" }
        Note "essai $nom"
        $p = Start-Process "$UE\Binaries\Win64\UnrealEditor.exe" -ArgumentList $a -PassThru
        if (!$p.WaitForExit(600000)) { Note "essai $nom : trop long, arrêté"; $p | Stop-Process -Force }
        Get-ChildItem $Shots -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $avant -notcontains $_.FullName } | Move-Item -Destination $d -Force   # (si -CasaValidationSortie n'a pas suffi)
        Select-String -Path "$J\essai_$nom.log" -Pattern '\[voitures\]|\[voiture\]|\[essai\] t=|Fatal|Error: ' -ErrorAction SilentlyContinue |
            ForEach-Object { $_.Line } | Set-Content -Encoding utf8 (Join-Path $d 'journal.txt')
        Note "essai $nom fini : $(@(Get-ChildItem $d -Filter *.png).Count) captures"
    }
}
if ($Build) {
    Attendre
    Note 'construire_windows.ps1'
    & powershell -ExecutionPolicy Bypass -File 'C:\dev\game\tools\unreal\construire_windows.ps1' *> (Join-Path $J 'build.log')
    Note "build ($LASTEXITCODE)"
}
Note '=== FINI'
