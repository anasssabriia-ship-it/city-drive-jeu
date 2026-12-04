# (2026-12-01) captures avant / après de l'étape personnage (même version, -CasaPersoAvant = rendu d'avant)
param([string]$Prefixe = '', [switch]$Portable, [string[]]$Versions = @('avant', 'apres'))
$e = 'C:\dev\game\tools\personnage\essai.ps1'
$cas = @(
  @('16h_soleil', '-CasaHeure=16 -CasaTestPersoSoleil'),
  @('16h_ombre',  '-CasaHeure=16 -CasaTestPersoOmbre'),
  @('nuit',       '-CasaHeure=21.5')
)
foreach ($c in $cas) {
  foreach ($v in $Versions) {
    $o = $c[1]; if ($v -eq 'avant') { $o += ' -CasaPersoAvant' }
    $n = "$Prefixe$v" + "_" + $c[0]
    if ($Portable) { & powershell -ExecutionPolicy Bypass -File $e -Nom $n -Opts $o -Portable } else { & powershell -ExecutionPolicy Bypass -File $e -Nom $n -Opts $o }
    "$n fini $(Get-Date -Format HH:mm:ss)"
  }
}
"FINI"
