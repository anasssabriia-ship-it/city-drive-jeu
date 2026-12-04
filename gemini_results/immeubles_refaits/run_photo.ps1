param([string[]]$Keys = @('moderniste_bas','mixte_bleu','blanc_courbe','boulevard_jaune','ocre_paraboles','oriels','beige_climatiseurs','quatre_couleurs','rangee_pastel','barre_blanche','blanc_palmiers','pluriel','residence_beige_angle','saham'))
$ErrorActionPreference = 'Stop'
$Keys = @($Keys | ForEach-Object { $_ -split ',' })
$BL = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$D = 'C:\dev\game\gemini_results\immeubles_refaits'
$hero = @{moderniste_bas='d'; mixte_bleu='d'; blanc_courbe='g'; boulevard_jaune='d'; ocre_paraboles='g'; oriels='g'; beige_climatiseurs='g'; quatre_couleurs='d'; rangee_pastel='d'; barre_blanche='d'; blanc_palmiers='d'; pluriel='d'; residence_beige_angle='g'; saham='d'}
$env:RENDER_SUFFIX = '_photo'
python "$D\prep_photo_data.py"
& $BL -b --python "$D\build_photo.py" -- @Keys | Select-String 'BUILT|PHOTO|ECHEC|Error|Traceback'
foreach ($cle in $Keys) {
    & $BL -b --python "$D\render_compare.py" -- $cle $hero[$cle] | Select-String 'RENDERED'
    $kb = [math]::Round((Get-Item "$D\glbs_photo\$cle.glb").Length / 1KB, 0)
    python "$D\stitch_compare.py" $cle "PHOTO HD ($kb Ko)"
}
python "$D\make_master_sheet.py"
