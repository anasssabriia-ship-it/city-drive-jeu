# Branche le code C++ du projet Casa (voiture ACasaVoiture, contrôleur F pour monter/descendre, mode de jeu)
# une fois Visual Studio 2022 Build Tools installé (outil C++ + SDK Windows 10.0.22621).
#   powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\brancher_cpp.ps1
# Les sources sont dans tools/unreal/cpp/Source (copie de travail : C:\dev\Casa_src\Source).
$ErrorActionPreference = 'Stop'
$UE = 'C:\Program Files\Epic Games\UE_5.8'
$Projet = 'C:\dev\Casa'
$Sources = Join-Path $PSScriptRoot 'cpp\Source'

New-Item -ItemType Directory -Force (Join-Path $Projet 'Source') | Out-Null
Copy-Item -Recurse -Force (Join-Path $Sources '*') (Join-Path $Projet 'Source')

# module « Casa » déclaré dans le .uproject
$up = Join-Path $Projet 'Casa.uproject'
$j = Get-Content $up -Raw | ConvertFrom-Json
if (-not $j.Modules) {
  $j | Add-Member -NotePropertyName Modules -NotePropertyValue @(@{ Name = 'Casa'; Type = 'Runtime'; LoadingPhase = 'Default' })
  $j | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 $up
}

# compilation de l'éditeur du projet
& "$UE\Engine\Build\BatchFiles\Build.bat" CasaEditor Win64 Development "-Project=$up" -WaitMutex
if ($LASTEXITCODE -ne 0) { throw "compilation ratée ($LASTEXITCODE)" }

# mode de jeu par défaut : ACasaModeJeu (pion morocco, S600 au départ, F pour monter dans la voiture)
$ini = Join-Path $Projet 'Config\DefaultEngine.ini'
(Get-Content $ini) -replace '^GlobalDefaultGameMode=.*', 'GlobalDefaultGameMode=/Script/Casa.CasaModeJeu' | Set-Content -Encoding utf8 $ini
(Get-Content $ini) -replace '^GameDefaultMap=.*', 'GameDefaultMap=/Game/Maps/Casa.Casa' -replace '^EditorStartupMap=.*', 'EditorStartupMap=/Game/Maps/Casa.Casa' | Set-Content -Encoding utf8 $ini
Write-Host 'C++ branché : ouvrir C:\dev\Casa\Casa.uproject, Jouer (Alt+P) ; F pour monter dans la S600.'
