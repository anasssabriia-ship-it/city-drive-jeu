# (2026-12-02) mesures de fluidité : à pied et en voiture, jour (16h) et nuit (21h30), version portable
#   powershell -File mesures.ps1 -Nom avant [-Heures 16,21.5] [-Opts "..."]
param([string]$Nom = 'avant', [string[]]$Heures = @('16', '21.5'), [string]$Opts = '', [int]$Duree = 120)
$R = "C:\dev\game\comparaisons\nuit_lag_20261202\$Nom"
New-Item -ItemType Directory -Force $R | Out-Null
$exe = 'C:\dev\Casa-builds\Windows\Casa.exe'
foreach ($h in $Heures) {
  foreach ($mode in @('marche', 'voiture')) {
    while (Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
    $tag = "$mode" + "_" + ($h -replace '\.', '')
    $a = @('Casa', '-unattended', '-NoSound', '-windowed', '-ResX=1920', '-ResY=1080', '-CasaQualite', "-CasaHeure=$h", "-CasaMesure=$R\$tag.txt", "-CasaMesureDuree=$Duree", "-abslog=$R\$tag.log", '-ExecCmds=r.SetRes 1920x1080w,DisableAllScreenMessages')
    if ($mode -eq 'marche') { $a += '-CasaMesureMarche=C:\dev\game\tools\nuit\marche.txt' } else { $a += @('-CasaConduite=C:\dev\game\export_unreal\conduite_aria.txt', "-CasaConduiteSortie=$R\conduite_$tag") }
    if ($Opts) { $a += ($Opts -split ' ') }
    $p = Start-Process $exe -ArgumentList $a -PassThru
    if (!$p.WaitForExit(($Duree + 120) * 1000)) { taskkill /T /F /PID $p.Id | Out-Null; "$tag trop long" }
    Start-Sleep -Seconds 3
    Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force
    "$tag fini $(Get-Date -Format HH:mm:ss)"
  }
}
"FINI"
