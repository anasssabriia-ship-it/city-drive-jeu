# Rues et façades (2026-12-01) : construction de la version portable, détachée (Win32_Process Create) :
#   powershell -ExecutionPolicy Bypass -File C:\dev\game\tools\rues_facades\construire.ps1
$j = 'C:\dev\game\tools\rues_facades\construire.log'
"DEBUT " + (Get-Date) | Out-File $j -Encoding utf8
while (Get-Process Casa, UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 15 }
& C:\dev\game\tools\unreal\construire_windows.ps1 -EditeurCompile *>> $j
"FIN code $LASTEXITCODE " + (Get-Date) | Out-File $j -Append -Encoding utf8
