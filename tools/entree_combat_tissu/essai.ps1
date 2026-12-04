# (2026-11-30) essai en jeu (éditeur -game) : captures -> comparaisons/entree_combat_tissu_20261130/<Nom>
#   powershell -File essai.ps1 -Nom avant_bmw -Opts "-CasaTest -CasaVoiture=bmw_m5_f90"
param([string]$Nom, [string]$Opts = "-CasaTest", [int]$Max = 600)
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine'
$J = 'C:\dev\game\tools\entree_combat_tissu\journaux'
$d = Join-Path 'C:\dev\game\comparaisons\entree_combat_tissu_20261130' $Nom
New-Item -ItemType Directory -Force $d | Out-Null
Get-ChildItem $d -Filter *.png -ErrorAction SilentlyContinue | Remove-Item -Force
$a = @('C:\dev\Casa\Casa.uproject', '-game', '-windowed', '-ResX=1280', '-ResY=720', "-abslog=$J\essai_$Nom.log", "-CasaValidationSortie=$d") + ($Opts -split " ")
$p = Start-Process "$UE\Binaries\Win64\UnrealEditor.exe" -ArgumentList $a -PassThru
if (!$p.WaitForExit($Max * 1000)) { $p | Stop-Process -Force; "trop long" }
"captures : $(@(Get-ChildItem $d -Filter *.png).Count)"
