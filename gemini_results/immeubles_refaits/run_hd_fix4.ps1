$ErrorActionPreference = 'Stop'
$BL = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$D = 'C:\dev\game\gemini_results\immeubles_refaits'

& $BL -b --python "$D\build_hd_wave1.py" | Select-String 'HD BUILT'
& $BL -b --python "$D\build_hd_wave2.py" | Select-String 'HD BUILT'
& $BL -b --python "$D\build_hd_wave3.py" | Select-String 'HD BUILT'

foreach ($it in @(@('blanc_courbe','g'), @('boulevard_jaune','d'), @('oriels','g'), @('blanc_palmiers','d'))) {
    $cle = $it[0]; $hero = $it[1]
    & $BL -b --python "$D\render_compare.py" -- $cle $hero | Select-String 'RENDERED'
    $kb = [math]::Round((Get-Item "$D\glbs\$cle.glb").Length / 1KB, 1)
    python "$D\stitch_compare.py" $cle "HD ($kb Ko)"
}
python "$D\make_master_sheet.py"
