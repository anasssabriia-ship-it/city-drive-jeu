$ErrorActionPreference = 'Stop'
$UE = 'C:\Program Files\Epic Games\UE_5.8'
$PROJ = 'C:\dev\Casa\Casa.uproject'
$DIR = 'C:\dev\game\gemini_results\niagara_vfx'

Write-Output ("=== 1. BUILD CasaEditor ===" + (Get-Date))
& "$UE\Engine\Build\BatchFiles\Build.bat" CasaEditor Win64 Development -Project="$PROJ" -WaitMutex -FromMsBuild *> "$DIR\build_editor.log"
Write-Output ("BuildEditor exit=" + $LASTEXITCODE)
if ($LASTEXITCODE -ne 0) {
    Get-Content "$DIR\build_editor.log" -Tail 40
    throw "Build CasaEditor echoue !"
}

Write-Output ("=== 2. GENERER MATERIAUX + 6 SYSTEMES NIAGARA ===" + (Get-Date))
if (Test-Path "$DIR\niagara_build.txt") { Remove-Item "$DIR\niagara_build.txt" -Force }
$p = Start-Process "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -WindowStyle Hidden -ArgumentList $PROJ, '-ExecCmds="py C:/dev/game/gemini_results/niagara_vfx/creer_effets_niagara.py"', '-unattended', '-nosplash', '-nullrhi', '-log=gemini_niagara_gen.log' -PassThru
$p.WaitForExit()
Write-Output ("GenNiagara exit=" + $p.ExitCode)
$txt = Get-Content "$DIR\niagara_build.txt" -Raw -ErrorAction SilentlyContinue
Write-Output $txt
if ($p.ExitCode -ne 0 -or ($txt -notmatch 'CREER_NIAGARA_OK')) {
    throw "Generation Niagara echouee ! Voir niagara_build.txt"
}
Get-ChildItem C:\dev\Casa\Content\Casa\Effets -File | Select-Object Name, @{N='KB';E={[math]::Round($_.Length/1KB,1)}}, LastWriteTime | Format-Table -AutoSize
