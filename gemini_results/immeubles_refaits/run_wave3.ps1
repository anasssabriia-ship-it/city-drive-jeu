$ErrorActionPreference = 'Stop'
$BL = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$DIR = 'C:\dev\game\gemini_results\immeubles_refaits'

& $BL -b --python "$DIR\build_wave3.py"

$items = @(
    @('quatre_couleurs', 'd'),
    @('rangee_pastel', 'd'),
    @('barre_blanche', 'd'),
    @('blanc_palmiers', 'd')
)
foreach ($it in $items) {
    $cle = $it[0]; $hero = $it[1]
    & $BL -b --python "$DIR\render_compare.py" -- $cle $hero | Select-String 'RENDERED'
    $kb = [math]::Round((Get-Item "$DIR\glbs\$cle.glb").Length / 1KB, 1)
    python "$DIR\stitch_compare.py" $cle "($kb Ko)"
}
