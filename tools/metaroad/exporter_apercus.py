# Exporte quelques textures du pack MetaRoad (PNG) pour choisir celles des routes / trottoirs -> scratchpad/tex
import unreal, os
D = os.environ.get('CASA_TEX_OUT', 'C:/tmp/tex'); os.makedirs(D, exist_ok=True)
L = ['Asphalt_Road/8K_Albedo', 'Asphalt_Road/4K_Normal', 'Sidewalks/T_sidewalk_largeSquareTile_pebble_Color', 'Sidewalks/T_sidewalk_concreteNoLines_Color',
     'Sidewalks/8K_Albedo', 'Tile_Sidewalk/8K_Albedo', 'Plaza/Street_Sidewalk/8K_Albedo', 'Dirty_Sidewalk/4K_Albedo', 'Curb/T_Curb', 'SurfaceFeature/T_CrackTileLarge_C']
out = []
for n in L:
    t = unreal.load_asset('/Game/UnrealDrive_CitySample/Textures/' + n)
    out.append('%s VT=%s srgb=%s comp=%s' % (n, t.get_editor_property('virtual_texture_streaming'), t.get_editor_property('srgb'), t.get_editor_property('compression_settings')))
    task = unreal.AssetExportTask(); task.object = t; task.filename = D + '/' + n.replace('/', '__') + '.png'; task.automated = True; task.prompt = False; task.replace_identical = True
    task.exporter = unreal.TextureExporterPNG()
    out.append('  export %s' % unreal.Exporter.run_asset_export_task(task))
open(D + '/info.txt', 'w').write('\n'.join(out))
