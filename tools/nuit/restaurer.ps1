# Étape nuit (2026-12-01) : retour complet à l'état d'avant (sans recompiler, -CasaNuitAvant suffit pour la nuit d'avant).
# Ce script remet aussi les fichiers : sources C++ .avant_nuit, matériau M_MR_Caniveau, rue.ini.
# Ensuite : recompiler (tools/unreal/construire_windows.ps1). Les nouveaux fichiers (CasaNuit.*, nuit.ini, assets
# /Game/Casa/Lumiere/*Nuit*, M_Casa_HaloLampe, SM_Casa_HaloSphere, M_Casa_Caniveau) peuvent rester : plus utilisés.
$S = 'C:\dev\Casa\Source\Casa'
Get-ChildItem $S -Filter *.avant_nuit | ForEach-Object { Copy-Item $_.FullName ($_.FullName -replace '\.avant_nuit$', '') -Force; "remis $($_.Name)" }
Remove-Item "$S\CasaNuit.cpp", "$S\CasaNuit.h" -ErrorAction SilentlyContinue
# (les zb_*1 ne sont pas remis : leur version d'avant ne compilait pas, voir HISTORIQUE)
Get-ChildItem C:\dev\Casa\Content\Casa\Materiaux -Filter M_MR_Caniveau.uasset.avant_nuit | ForEach-Object { Copy-Item $_.FullName ($_.FullName -replace '\.avant_nuit$', '') -Force; "remis $($_.Name)" }
# rue.ini : VitrineLumNuit 2.5 avant
(Get-Content C:\dev\Casa\Donnees\rue.ini) -replace '^VitrineLumNuit = .*', 'VitrineLumNuit = 2.5' | Set-Content -Encoding utf8 C:\dev\Casa\Donnees\rue.ini
"FINI"
