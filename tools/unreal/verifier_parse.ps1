$chemins = @(
    'C:\dev\game\tools\unreal\capture_serie.ps1'
)
foreach ($c in $chemins) {
    $erreurs = $null
    $jetons = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($c, [ref]$jetons, [ref]$erreurs)
    if ($erreurs -and $erreurs.Count -gt 0) {
        Write-Output ("--- " + $c + " : " + $erreurs.Count + " erreur(s) de syntaxe")
        foreach ($e in $erreurs) {
            Write-Output ('  ligne ' + $e.Extent.StartLineNumber + ' : ' + $e.Message)
        }
    } else {
        Write-Output ("--- " + $c + ' : aucune erreur de syntaxe au parse')
    }
}
