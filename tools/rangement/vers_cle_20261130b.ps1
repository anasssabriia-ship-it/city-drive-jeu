# (2026-11-30, Claude) 2e lot, l'utilisateur : « ok déplace tout ça » : D:\Casa_optim_20261121\Zen (ancienne copie, aucun
# réglage ne la référence), C:\dev\mygame (ancien projet Godot), Téléchargements, anciennes images de contrôle
# (sous-dossiers de game\comparaisons modifiés avant le 25/11 et non cités par tools/zone24/zones.json), puis
# Casa\Saved\StagedBuilds une fois la construction finie. Attend la fin du 1er lot.
$Dst = 'E:\archives_casa_20261130'
while (-not (Select-String -Path C:\dev\game\tools\rangement\vers_cle_20261130.log -Pattern 'FINI' -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep 30 }
"DEBUT " + (Get-Date) + " ; libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go, D " + [math]::Round((Get-PSDrive D).Free/1GB,1) + " Go"
function Deplacer($s) {
  if (-not (Test-Path $s)) { "absent : $s"; return }
  $d = Join-Path $Dst ($s.Substring(0,1) + '_' + $s.Substring(3))
  robocopy $s $d /MOVE /E /R:1 /W:1 /NFL /NDL /NJH /NP /XJ | Select-Object -Last 4
  "$s -> $d : code $LASTEXITCODE"
}
$liste = @('D:\Casa_optim_20261121\Zen', 'C:\dev\mygame', 'C:\Users\anass\Downloads')
$cites = (Get-Content C:\dev\game\tools\zone24\zones.json -Raw)
foreach ($c in Get-ChildItem C:\dev\game\comparaisons -Directory) {
  $recent = Get-ChildItem $c.FullName -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge [datetime]'2026-11-25' } | Select-Object -First 1
  if (-not $recent -and -not $cites.Contains($c.Name)) { $liste += $c.FullName }
}
"$($liste.Count) dossiers"
foreach ($s in $liste) { Deplacer $s }
while (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'dotnet.exe' -and $_.CommandLine -like '*BuildCookRun*' }) { Start-Sleep 30 }
while (Get-Process Casa -ErrorAction SilentlyContinue) { Start-Sleep 30 }
Deplacer 'C:\dev\Casa\Saved\StagedBuilds'
"FINI " + (Get-Date) + " ; libre C " + [math]::Round((Get-PSDrive C).Free/1GB,1) + " Go, D " + [math]::Round((Get-PSDrive D).Free/1GB,1) + " Go"
