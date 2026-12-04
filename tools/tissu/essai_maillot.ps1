# (2026-12-02, copie de tools/personnage/essai.ps1 pour les bords du maillot) essai du personnage (éditeur -game ou version portable) : captures -CasaTestPerso dans
# comparaisons/personnage_20261201/<Nom>
#   powershell -File essai.ps1 -Nom apres_16h_soleil -Opts "-CasaHeure=16" [-Portable]
param([string]$Nom, [string]$Opts = "", [int]$Max = 240, [switch]$Portable)
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
$J = 'C:\dev\game\tools\tissu\journaux'
$d = Join-Path 'C:\dev\game\comparaisons\maillot_bords_20261202' $Nom
New-Item -ItemType Directory -Force $d | Out-Null
Get-ChildItem $d -Filter *.png -ErrorAction SilentlyContinue | Remove-Item -Force
$commun = @('-windowed', '-ResX=1600', '-ResY=900', '-NoSound', '-CasaSansVie', "-abslog=$J\essai_$Nom.log", "-CasaTestPerso=$d", '-ExecCmds=DisableAllScreenMessages,r.MotionBlurQuality 0')
if ($Portable) { $exe = 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe'; $a = $commun }
else { $exe = "$UE\Binaries\Win64\UnrealEditor.exe"; $a = @('C:\dev\Casa\Casa.uproject', '-game') + $commun }
if ($Opts) { $a += ($Opts -split " ") }
$p = Start-Process $exe -ArgumentList $a -PassThru
if (!$p.WaitForExit($Max * 1000)) { taskkill /T /F /PID $p.Id | Out-Null; "trop long" }
"captures : $(@(Get-ChildItem $d -Filter *.png).Count)"
