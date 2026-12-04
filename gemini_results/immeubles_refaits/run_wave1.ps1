$ErrorActionPreference = 'Stop'
$BL = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$DIR = 'C:\dev\game\gemini_results\immeubles_refaits'

# Build all 4 Wave 1 GLBs in one Blender invocation
& $BL -b --python "$DIR\build_wave1.py"

# Render & stitch comparison plates for all 4
$items = @(
    @('moderniste_bas', 'd'),
    @('mixte_bleu', 'd'),
    @('blanc_courbe', 'g'),
    @('boulevard_jaune', 'd')
)
foreach ($it in $items) {
    $cle = $it[0]; $hero = $it[1]
    & $BL -b --python "$DIR\render_compare.py" -- $cle $hero | Select-String 'RENDERED'
    $kb = [math]::Round((Get-Item "$DIR\glbs\$cle.glb").Length / 1KB, 1)
    python "$DIR\stitch_compare.py" $cle "($kb Ko)"
}
