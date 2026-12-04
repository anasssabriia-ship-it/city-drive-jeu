$ErrorActionPreference = 'Stop'
$BL = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$D = 'C:\dev\game\gemini_results\immeubles_refaits'

& $BL -b --python "$D\build_hd_wave1.py" | Select-String 'HD BUILT'
& $BL -b --python "$D\build_hd_wave2.py" | Select-String 'HD BUILT'

$items = @(
    @('moderniste_bas', 'd'), @('mixte_bleu', 'd'), @('blanc_courbe', 'g'), @('boulevard_jaune', 'd'),
    @('ocre_paraboles', 'g'), @('oriels', 'g'), @('beige_climatiseurs', 'g')
)
foreach ($it in $items) {
    $cle = $it[0]; $hero = $it[1]
    & $BL -b --python "$D\render_compare.py" -- $cle $hero | Select-String 'RENDERED'
    $kb = [math]::Round((Get-Item "$D\glbs\$cle.glb").Length / 1KB, 1)
    python "$D\stitch_compare.py" $cle "HD ($kb Ko)"
}
