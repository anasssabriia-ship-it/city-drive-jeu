# Exporte les textures actuelles des routes / trottoirs et la normale des dalles du pack (comparaison de luminosité)
import unreal, os
D = os.environ['CASA_TEX_OUT']
for p, n in (('/Game/Casa/Textures/T_assets_textures_road_asphalt', 'ancien_asphalte'), ('/Game/Casa/Textures/T_assets_textures_sidewalk_paving_grey', 'ancien_trottoir'),
             ('/Game/UnrealDrive_CitySample/Textures/Sidewalks/2K_Normal', 'Sidewalks__2K_Normal')):
    t = unreal.load_asset(p); task = unreal.AssetExportTask(); task.object = t; task.filename = D + '/' + n + '.png'
    task.automated = True; task.prompt = False; task.exporter = unreal.TextureExporterPNG(); unreal.Exporter.run_asset_export_task(task)
