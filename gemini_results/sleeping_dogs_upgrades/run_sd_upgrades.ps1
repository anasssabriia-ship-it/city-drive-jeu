$ErrorActionPreference = 'Stop'
$UE = 'C:\Program Files\Epic Games\UE_5.8'
$PROJ = 'C:\dev\Casa\Casa.uproject'
$DIR = 'C:\dev\game\gemini_results\sleeping_dogs_upgrades'
New-Item -ItemType Directory -Force -Path $DIR | Out-Null

Write-Output ("=== 1. BUILD CasaEditor (incremental) === " + (Get-Date))
& "$UE\Engine\Build\BatchFiles\Build.bat" CasaEditor Win64 Development -Project="$PROJ" -WaitMutex -FromMsBuild *> "$DIR\build_editor.log"
Write-Output ("BuildEditor exit=" + $LASTEXITCODE)
if ($LASTEXITCODE -ne 0) {
    Get-Content "$DIR\build_editor.log" -Tail 40
    throw "Build CasaEditor echoue !"
}

Write-Output ("=== 2. GENERER ASSETS NUIT + SPRAY PLUIE === " + (Get-Date))
if (Test-Path "$DIR\assets_nuit_pluie.txt") { Remove-Item "$DIR\assets_nuit_pluie.txt" -Force }
$p = Start-Process "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -WindowStyle Hidden -ArgumentList $PROJ, '-ExecCmds="py C:/dev/game/gemini_results/sleeping_dogs_upgrades/creer_nuit_pluie_assets.py"', '-unattended', '-nosplash', '-nullrhi', '-log=gemini_sd_assets.log' -PassThru
$p.WaitForExit()
Write-Output ("Assets exit=" + $p.ExitCode)
$txt = Get-Content "$DIR\assets_nuit_pluie.txt" -Raw -ErrorAction SilentlyContinue
Write-Output $txt
if ($p.ExitCode -ne 0 -or ($txt -notmatch 'NUIT_PLUIE_OK')) {
    throw "Generation assets echouee !"
}

Write-Output ("=== 3. BUILD & PACKAGE Casa.exe === " + (Get-Date))
& C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *> "$DIR\construire_v6.log"
Write-Output ("BuildV6 exit=" + $LASTEXITCODE)
Get-Content "$DIR\construire_v6.log" -Tail 15
if ($LASTEXITCODE -ne 0) {
    throw "Build Windows echoue !"
}

Write-Output ("=== 4. VERIFICATION LANCEMENT Casa.exe === " + (Get-Date))
$g = Start-Process 'C:\dev\Casa-builds\Windows\Casa\Binaries\Win64\Casa.exe' -ArgumentList '-windowed','-ResX=1280','-ResY=720','-dpcvars=r.Shadow.Virtual.Enable=0,sg.ShadowQuality=2,sg.GlobalIlluminationQuality=1,sg.ReflectionQuality=2,r.DistanceFieldShadowing=0' -PassThru
Start-Sleep -Seconds 28
if (-not $g.HasExited) { $g.CloseMainWindow() | Out-Null; Start-Sleep -Seconds 3 }
if (-not $g.HasExited) { Stop-Process -Id $g.Id -Force }
python -c "
lines = open(r'C:\dev\Casa-builds\Windows\Casa\Saved\Logs\Casa.log', encoding='utf8', errors='replace').read().splitlines()
print('Ensures:', sum(1 for l in lines if 'Ensure' in l))
flushes = [l for l in lines if 'FlushAsyncLoading' in l]
print('FlushAsyncLoading total:', len(flushes))
for l in lines:
    if any(k in l for k in ['[optimisation]', '[casa] lumiere', '[casa] pi', '[circulation] roulantes=']):
        print(' ', l[:190])
"
Write-Output ("=== FIN PIPELINE === " + (Get-Date))
