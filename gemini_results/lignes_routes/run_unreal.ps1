$ErrorActionPreference = 'Stop'
Set-Location C:\dev\game
if (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    throw "UnrealEditor ou Casa tourne deja : attendre ou fermer avant."
}
$UE = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64'
$PROJ = 'C:\dev\Casa\Casa.uproject'
$DIR = 'C:\dev\game\gemini_results\lignes_routes'
Write-Output ("DEBUT " + (Get-Date))

# 1. Import leger + pose World Partition ciblee (3 acteurs) + M_r8jhh8 + Nanite OFF + collision OFF
if (Test-Path "$DIR\import_poser.txt") { Remove-Item "$DIR\import_poser.txt" -Force }
$p = Start-Process "$UE\UnrealEditor.exe" -WindowStyle Hidden -ArgumentList $PROJ, '-ExecCmds="py C:/dev/game/gemini_results/lignes_routes/unreal_importer_et_poser.py"', '-unattended', '-nosplash', '-nullrhi', "-log=gemini_lignes_import2.log" -PassThru
$p.WaitForExit()
Write-Output ("ImportPoser exit=" + $p.ExitCode)
$logTxt = Get-Content "$DIR\import_poser.txt" -Raw -ErrorAction SilentlyContinue
Write-Output $logTxt
if ($p.ExitCode -ne 0 -or ($logTxt -notmatch 'SAUVE_OK')) {
    throw "Import/pose Unreal incomplet ! Voir import_poser.txt et gemini_lignes_import2.log"
}

# 2. Build Windows (Casa.exe)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> "$DIR\construire.log"
Write-Output ("Build exit=" + $LASTEXITCODE)
Get-Content "$DIR\construire.log" -Tail 5
if ($LASTEXITCODE -ne 0) {
    throw "Build Windows echoue !"
}

# 3. Captures de verification en jeu (5 vues)
python tools/villas_reference/capturer.py gemini_results/lignes_routes captures_jeu
Write-Output ("FINI " + (Get-Date))
