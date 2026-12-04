param([string]$Destination = ('D:\Casa-backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss')))
$ErrorActionPreference = 'Stop'
$Projet = 'C:\dev\Casa'
New-Item -ItemType Directory -Path $Destination -Force | Out-Null
# Copie indépendante, sans suppression ni miroitage : les versions précédentes restent intactes.
& robocopy $Projet $Destination /E /XD Binaries Intermediate Saved DerivedDataCache .git /R:1 /W:1 /NFL /NDL /NP
if ($LASTEXITCODE -ge 8) { throw "Sauvegarde incomplète : robocopy $LASTEXITCODE" }
Get-ChildItem $Destination -File -Recurse | ForEach-Object {
    [pscustomobject]@{ Chemin = $_.FullName.Substring($Destination.Length + 1); Taille = $_.Length }
} | Export-Csv (Join-Path $Destination 'inventaire.csv') -NoTypeInformation -Encoding UTF8
Write-Host "Sauvegarde : $Destination"
exit 0
