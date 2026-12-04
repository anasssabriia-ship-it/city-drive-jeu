$ErrorActionPreference = 'Stop'
$BL = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$DIR = 'C:\dev\game\gemini_results\immeubles_refaits'

# 1. Regenerate polished PBR textures (soft natural weathering + darker concrete roof)
python "$DIR\make_pbr_textures.py"

# 2. Rebuild ALL 14 GLBs with optimized window geometry & no bloated tangents
& $BL -b --python "$DIR\build_wave1.py" | Select-String 'BUILT'
& $BL -b --python "$DIR\build_wave2.py" | Select-String 'BUILT'
& $BL -b --python "$DIR\build_wave3.py" | Select-String 'BUILT'
& $BL -b --python "$DIR\build_wave4.py" | Select-String 'BUILT'

# 3. Re-render all 14 comparison plates (super fast Eevee)
$all = @(
    @('moderniste_bas', 'd'), @('mixte_bleu', 'd'), @('blanc_courbe', 'g'), @('boulevard_jaune', 'd'),
    @('ocre_paraboles', 'g'), @('oriels', 'g'), @('beige_climatiseurs', 'g'),
    @('quatre_couleurs', 'd'), @('rangee_pastel', 'd'), @('barre_blanche', 'd'), @('blanc_palmiers', 'd'),
    @('pluriel', 'd'), @('residence_beige_angle', 'g'), @('saham', 'd')
)
foreach ($it in $all) {
    $cle = $it[0]; $hero = $it[1]
    & $BL -b --python "$DIR\render_compare.py" -- $cle $hero | Select-String 'RENDERED'
    $kb = [math]::Round((Get-Item "$DIR\glbs\$cle.glb").Length / 1KB, 1)
    python "$DIR\stitch_compare.py" $cle "($kb Ko)"
}

# 4. Generate master 14-building Before/After/Ref contact sheet
python "$DIR\make_master_sheet.py"
