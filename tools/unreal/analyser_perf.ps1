# Resume les indicateurs de performance d'un log de jeu Casa.
param([string]$Log = 'C:\dev\Casa\Saved\Logs\Jeu.log', [string]$Scenario = 'sans_nom')
$ErrorActionPreference = 'Stop'
if (!(Test-Path $Log)) { throw "Log absent : $Log" }
$t = Get-Content $Log -Raw
function N($motif) { @([regex]::Matches($t, $motif, 'IgnoreCase')).Count }
$attentes = @([regex]::Matches($t, 'Waited for PSO creation for ([\d.]+)ms') | ForEach-Object { [double]$_.Groups[1].Value })
$psoLignes = @([regex]::Matches($t, 'Encountered (\d+) PSO creation hitches') | ForEach-Object { [int]$_.Groups[1].Value })
$resultat = [ordered]@{
    Scenario              = $Scenario
    Log                   = $Log
    TailleKo              = [int]((Get-Item $Log).Length / 1KB)
    PSO_hitches_max       = if ($psoLignes.Count) { ($psoLignes | Measure-Object -Maximum).Maximum } else { 0 }
    PSO_precaches         = N('of them were precached')
    PSO_attentes_lignes   = $attentes.Count
    PSO_attente_ms_total  = [int](($attentes | Measure-Object -Sum).Sum)
    PSO_attente_ms_max    = if ($attentes.Count) { [int](($attentes | Measure-Object -Maximum).Maximum) } else { 0 }
    DefaultMaterial       = N('Default Material will be used in game')
    MissingNaniteFlag     = N('missing usage flag Nanite')
    MissingISMFlag        = N('missing usage flag InstancedStaticMeshes')
    InvalidShaderMap      = N('invalid ShaderMap')
    UncookedShaderMap     = N('uncooked shader map')
    DXGI_HUNG             = N('DXGI_ERROR_DEVICE_HUNG')
    Fatal                 = N('Fatal error')
    AudioUnderrun         = N('Audio Buffer Underrun')
    FermeturePropre       = N('Game engine shut down')
}
[pscustomobject]$resultat | Format-List
