# Essai d'entrée/sortie de voiture (comme tools/unreal/valider_casa.ps1) avec et sans la terrasse (-CasaSansTerrasse).
param([string]$Nom = 'casatest', [string]$Opts = '')
$S = "C:\dev\game\comparaisons\terrasse_aria_20261201\$Nom"; New-Item -ItemType Directory -Force $S | Out-Null
$A = @('-windowed', '-ResX=1280', '-ResY=720', '-unattended', '-NoLiveCoding', "-abslog=$S\jeu.log", '-CasaValidation=90', "-CasaValidationSortie=$S", '-dpcvars=r.Shadow.Virtual.Enable=0,sg.ShadowQuality=2,sg.GlobalIlluminationQuality=1,sg.ReflectionQuality=1,r.DistanceFieldShadowing=0', '-CasaTest')
if ($Opts) { $A += $Opts.Split(' ') }
$p = Start-Process C:\dev\Casa-builds\Windows\Casa.exe -ArgumentList $A -PassThru; $p.WaitForExit()
$T = Get-Content "$S\jeu.log" -Raw
[ordered]@{ nom = $Nom; code = $p.ExitCode; critiques = ([regex]::Matches($T, 'Fatal error:|Assertion failed:|DXGI_ERROR_DEVICE_(?:HUNG|REMOVED)')).Count; entree = $T.Contains('au volant'); sortie = $T.Contains('descendu') } | ConvertTo-Json | Set-Content "$S\resultat.json" -Encoding UTF8
Get-Content "$S\resultat.json"
