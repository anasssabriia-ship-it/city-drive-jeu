$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$E = 'C:\dev\game\tools\entree_combat_tissu\essai.ps1'
& powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\entree_combat_tissu\reimport_portes.ps1
Add-Content "$J\suite2.log" "$(Get-Date -Format HH:mm:ss) reimport fini"
& powershell -ExecutionPolicy Bypass -File $E -Nom apres_bmw3 -Opts "-CasaTest -CasaVoiture=bmw_m5_f90 -CasaTestVueVitre"
foreach ($m in @('petit_taxi', 's600', 'bmw_m8', 'casabus', 'cs_vehCar_vehicle03')) {
  Add-Content "$J\suite2.log" "$(Get-Date -Format HH:mm:ss) essai $m"
  & powershell -ExecutionPolicy Bypass -File $E -Nom "apres_$m" -Opts "-CasaTest -CasaTestTrafic -CasaTestModele=$m -CasaTestVueVitre"
}
Add-Content "$J\suite2.log" "$(Get-Date -Format HH:mm:ss) FINI"
