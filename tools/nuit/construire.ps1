# Étape nuit (2026-12-01) : version portable (détaché : Win32_Process Create)
Set-Location C:\dev\game
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 20 }
"DEBUT " + (Get-Date)
& C:\dev\game\tools\unreal\construire_windows.ps1 *> C:\dev\game\tools\nuit\construire.log
"construire : code $LASTEXITCODE"
Get-Content C:\dev\game\tools\nuit\construire.log -Tail 3
"FINI " + (Get-Date)
