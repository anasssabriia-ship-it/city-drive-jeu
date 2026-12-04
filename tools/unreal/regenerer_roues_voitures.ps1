$ErrorActionPreference = 'Stop'
$Blender = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$Script = Join-Path $PSScriptRoot 'voiture_squelette.py'
$Jeu = 'C:\dev\game'
$Sortie = Join-Path $Jeu 'export_unreal\voitures'
$Modeles = [ordered]@{
    s600 = 'assets\cars\mercedes_s600_lite.glb'
    aventador = 'assets\traffic\aventador_lite.glb'
    ferrari_ff = 'assets\cars\ferrari_ff_lite.glb'
    lamborghini_gallardo = 'assets\cars\lamborghini_gallardo_lite.glb'
    petit_taxi = 'assets\traffic\petit_taxi_lite.glb'
    grand_taxi = 'assets\traffic\grand_taxi_lite.glb'
    tesla_model_s = 'assets\cars\tesla_model_s_lite.glb'
}
foreach ($Modele in $Modeles.Keys) {
    $Source = Join-Path $Jeu $Modeles[$Modele]
    $Destination = Join-Path $Sortie ($Modele + '.glb')
    if (!(Test-Path -LiteralPath $Source)) { throw "Source manquante : $Source" }
    Write-Host "Regeneration roues : $Modele"
    & $Blender -b -P $Script -- $Source $Destination --porte
    if ($LASTEXITCODE -ne 0) { throw "Blender a echoue pour $Modele ($LASTEXITCODE)" }
}
Write-Host 'Les sept voitures ont ete reexportees.'
