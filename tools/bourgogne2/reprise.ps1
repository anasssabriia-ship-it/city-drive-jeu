# Reprise (2026-11-26 23h20) : la fin de session précédente a tué les captures Bourgogne (5/10) et la chaîne Bourgogne 2 en attente.
# Refait les captures Bourgogne, marque FINI dans son journal, puis lance la chaîne Bourgogne 2.
Set-Location C:\dev\game
"REPRISE " + (Get-Date)
python tools/villas_reference/capturer.py comparaisons/bourgogne_20261126 jeu1
"FINI (reprise) " + (Get-Date) | Out-File -Append -Encoding Unicode tools\bourgogne_retouches\run.log
& C:\dev\game\tools\bourgogne2\run.ps1 *> C:\dev\game\tools\bourgogne2\run.log
