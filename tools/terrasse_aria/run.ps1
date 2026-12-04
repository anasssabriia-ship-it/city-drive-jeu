# Terrasse du café Aria (2026-12-01) : chaîne Unreal. Lancer détaché (Win32_Process Create) :
#   powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\terrasse_aria\run.ps1
# 1) attend qu'aucun UnrealEditor / UnrealBuildTool / construire_windows / Casa ne tourne (autre agent : une session à la fois)
# 2) éditeur : import du mobilier + réimport du café sans terrasse (unreal_import.py)
# 3) C++ : CasaTerrasse.h/.cpp copiés dans Source/Casa, une ligne dans CasaModeJeu.cpp (StartPlay)
# 4) construction portable (compile éditeur + jeu), 5) captures « après » 16h, 6) Casa.exe -CasaTest
param([switch]$SansImport, [switch]$SansBuild)
$J = 'C:\dev\game\tools\terrasse_aria\journaux'; New-Item -ItemType Directory -Force $J | Out-Null
$L = "$J\run.log"
Set-Location C:\dev\game
function Occupe {
    if (Get-Process | Where-Object { $_.Name -match '^(UnrealEditor.*|UnrealBuildTool|Casa)$' }) { return $true }
    if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'construire_windows|RunUAT|AutomationTool' -and $_.ProcessId -ne $PID }) { return $true }
    return $false
}
function Attendre($quoi) { while (Occupe) { "attente ($quoi) $(Get-Date)" | Out-File -Append $L; Start-Sleep -Seconds 120 } }
"DEBUT $(Get-Date)" | Out-File $L
$E = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
if (!$SansImport) {
    Attendre 'import'
    "IMPORT $(Get-Date)" | Out-File -Append $L
    $p = Start-Process $E -WindowStyle Hidden -ArgumentList 'C:\dev\Casa\Casa.uproject', '-ExecCmds="py C:/dev/game/tools/terrasse_aria/unreal_import.py"', '-unattended', '-nosplash', '-log=terrasse_import.log' -PassThru
    if (!$p.WaitForExit(5400000)) { "import trop long (90 min), arrêté" | Out-File -Append $L; taskkill /T /F /PID $p.Id }
    "import fini $(Get-Date) : " + ((Get-Content C:\dev\game\tools\terrasse_aria\unreal_import.txt -ErrorAction SilentlyContinue) -join ' | ') | Out-File -Append $L
    "café : " + ((Get-Content C:\dev\game\tools\mur_foret\import_unreal.txt -ErrorAction SilentlyContinue) -join ' | ') | Out-File -Append $L
}
# C++ (au dernier moment : l'autre agent modifie aussi Source/Casa)
$S = 'C:\dev\Casa\Source\Casa'
Copy-Item C:\dev\game\tools\terrasse_aria\cpp\CasaTerrasse.h, C:\dev\game\tools\terrasse_aria\cpp\CasaTerrasse.cpp $S -Force
$py = @'
p = r'C:\dev\Casa\Source\Casa\CasaModeJeu.cpp'
s = open(p, encoding='utf-8-sig').read()
if 'ACasaTerrasse' not in s:
    import shutil, os
    if not os.path.exists(p + '.avant_terrasse'): shutil.copy2(p, p + '.avant_terrasse')
    s = s.replace('#include "CasaRue.h"\n', '#include "CasaRue.h"\n#include "CasaTerrasse.h"\n', 1)
    a = '\tGetWorld()->SpawnActor<ACasaRue>();\n'
    assert a in s, 'ligne ACasaRue introuvable'
    s = s.replace(a, a + '\t// (2026-12-01) terrasse du café Aria : mobilier en instances + clients assis (CasaTerrasse.cpp)\n\tGetWorld()->SpawnActor<ACasaTerrasse>();\n', 1)
    open(p, 'w', encoding='utf-8-sig').write(s)
    print('CasaModeJeu.cpp : ACasaTerrasse ajouté')
else: print('CasaModeJeu.cpp : déjà là')
'@
$py | python -X utf8 - *>> $L
python -X utf8 C:\dev\game\tools\terrasse_aria\donnees_unreal.py *>> $L
if (!$SansBuild) {
    Attendre 'build'
    "BUILD $(Get-Date)" | Out-File -Append $L
    & powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\construire_windows.ps1 *> "$J\construire.log"
    "construire : code $LASTEXITCODE $(Get-Date)" | Out-File -Append $L
    Get-Content "$J\construire.log" -Tail 4 | Out-File -Append $L
}
Attendre 'captures'
"CAPTURES $(Get-Date)" | Out-File -Append $L
python -X utf8 C:\dev\game\tools\terrasse_aria\capturer.py apres 16 option *>> $L
# essai d'entrée / sortie de voiture (tools/unreal/valider_casa.ps1 : -CasaTest -CasaValidation=90 -> resultat.json)
try { & powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\unreal\valider_casa.ps1 -Scenario entree -Executable C:\dev\Casa-builds\Windows\Casa.exe -Sortie C:\dev\game\comparaisons\terrasse_aria_20261201\casatest *>> $L }
catch { "ECHEC casatest $_" | Out-File -Append $L }
"casatest fini $(Get-Date)" | Out-File -Append $L
"FINI $(Get-Date)" | Out-File -Append $L
